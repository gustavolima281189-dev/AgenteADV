from __future__ import annotations

import logging
import uuid
from typing import Optional

from fastapi import APIRouter, Depends, File, HTTPException, Query, Response, UploadFile, status

from app.auth import contexto_atual
from app.config import settings
from app.models.schemas import DadosExtraidos, Documento, DocumentoLista, DocumentoRevisao, Estatisticas, StatusLeitura, UrlResposta
from app.services import db_service, llm_service, ocr_service, storage_service
from app.services.tenancy import Contexto

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/documents", tags=["Documentos"])

_MAX_BYTES = settings.max_pdf_size_mb * 1024 * 1024


def _nao_encontrado() -> HTTPException:
    return HTTPException(status.HTTP_404_NOT_FOUND, "Documento não encontrado.")


@router.post("/upload", response_model=Documento, status_code=status.HTTP_201_CREATED,
             summary="Recebe um PDF jurídico e devolve os dados estruturados")
def upload_document(file: UploadFile = File(...), ctx: Contexto = Depends(contexto_atual)) -> Documento:
    # 1) cota do plano
    usadas = db_service.contar_pecas_mes(ctx.escritorio_id)
    if usadas >= ctx.plano.pecas_mes:
        raise HTTPException(
            status.HTTP_402_PAYMENT_REQUIRED,
            f"Limite de {ctx.plano.pecas_mes} peças/mês do plano {ctx.plano.nome} atingido. "
            "Faça upgrade em Conta → Plano.",
        )

    # 2) arquivo
    nome = (file.filename or "documento.pdf")[:255]
    pdf_bytes = file.file.read(_MAX_BYTES + 1)
    if len(pdf_bytes) > _MAX_BYTES:
        raise HTTPException(status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, f"Arquivo excede {settings.max_pdf_size_mb} MB.")
    if not pdf_bytes.startswith(b"%PDF"):
        raise HTTPException(422, "Apenas arquivos PDF são aceitos.")

    # 3) texto
    try:
        extracao = ocr_service.extrair_texto(pdf_bytes)
    except (ocr_service.PdfInvalido, ocr_service.PdfGrandeDemais) as exc:
        raise HTTPException(422, str(exc)) from exc
    except Exception as exc:  # noqa: BLE001
        logger.exception("Falha na extração de texto")
        raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, "Falha ao ler o PDF.") from exc

    doc_id = str(uuid.uuid4())

    # 4) IA — texto ilegível não gasta chamada, mas vira item na fila de revisão
    truncado = False
    if extracao.ilegivel:
        motivo = "Não foi possível extrair texto legível (digitalização ruim ou imagem sem texto)."
        if extracao.confianca_ocr is not None and len(extracao.texto.strip()) >= 30:
            motivo = (f"Digitalização de baixa qualidade: o OCR teve só {extracao.confianca_ocr:.0f}% de confiança. "
                      "Confira o PDF original ou envie um scan melhor.")
        dados = DadosExtraidos(status_leitura=StatusLeitura.FALHA, motivo_falha=motivo,
                               sintese="Documento sem texto legível.")
    else:
        try:
            dados, truncado = llm_service.extrair_dados(extracao.texto)
        except llm_service.LlmIndisponivel as exc:
            raise HTTPException(status.HTTP_502_BAD_GATEWAY,
                                "Serviço de IA indisponível no momento. Tente novamente em instantes.") from exc

    # 5) guarda o original e persiste
    path = storage_service.salvar(storage_service.caminho(ctx.escritorio_id, doc_id), pdf_bytes)
    try:
        return db_service.inserir(
            documento_id=doc_id, escritorio_id=ctx.escritorio_id, user_id=ctx.user_id, dados=dados,
            nome_arquivo=nome, paginas=extracao.paginas, metodo=extracao.metodo, truncado=truncado,
            arquivo_path=path,
        )
    except Exception as exc:  # noqa: BLE001
        logger.exception("Falha ao gravar documento")
        if path:
            storage_service.remover([path])
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Falha ao salvar a análise. Tente novamente.") from exc


@router.get("", response_model=DocumentoLista, summary="Lista paginada com busca e filtros")
def listar(
    ctx: Contexto = Depends(contexto_atual),
    pagina: int = Query(1, ge=1),
    por_pagina: int = Query(25, ge=1, le=100),
    q: str = "",
    area: str = "",
    status_leitura: Optional[StatusLeitura] = Query(None, alias="status"),
    revisao: bool = False,
) -> DocumentoLista:
    itens, total = db_service.listar(
        ctx.escritorio_id, ctx.plano, pagina=pagina, por_pagina=por_pagina, q=q, area=area,
        status=status_leitura.value if status_leitura else "", revisao=revisao,
    )
    return DocumentoLista(itens=itens, total=total, pagina=pagina, por_pagina=por_pagina)


@router.get("/stats", response_model=Estatisticas)
def stats(ctx: Contexto = Depends(contexto_atual)) -> Estatisticas:
    return Estatisticas(**db_service.estatisticas(ctx.escritorio_id, ctx.plano))


@router.get("/{documento_id}", response_model=Documento)
def obter(documento_id: uuid.UUID, ctx: Contexto = Depends(contexto_atual)) -> Documento:
    row = db_service.obter(ctx.escritorio_id, str(documento_id))
    if not row:
        raise _nao_encontrado()
    return db_service.para_documento(row)


@router.patch("/{documento_id}", response_model=Documento, summary="Correção humana / marcar como revisado")
def revisar(documento_id: uuid.UUID, body: DocumentoRevisao, ctx: Contexto = Depends(contexto_atual)) -> Documento:
    mudancas = body.model_dump(mode="json", exclude_unset=True)
    if not mudancas:
        raise HTTPException(422, "Nada para alterar.")
    doc = db_service.atualizar(ctx.escritorio_id, str(documento_id), mudancas)
    if not doc:
        raise _nao_encontrado()
    return doc


@router.get("/{documento_id}/arquivo", response_model=UrlResposta, summary="URL temporária do PDF original")
def baixar(documento_id: uuid.UUID, ctx: Contexto = Depends(contexto_atual)) -> UrlResposta:
    row = db_service.obter(ctx.escritorio_id, str(documento_id))
    if not row:
        raise _nao_encontrado()
    if not row.get("arquivo_path"):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "O PDF original deste documento não foi armazenado.")
    return UrlResposta(url=storage_service.url_assinada(row["arquivo_path"], row.get("nome_arquivo") or "peca.pdf"))


@router.delete("/{documento_id}", status_code=status.HTTP_204_NO_CONTENT)
def excluir(documento_id: uuid.UUID, ctx: Contexto = Depends(contexto_atual)) -> Response:
    row = db_service.obter(ctx.escritorio_id, str(documento_id))
    if not row:
        raise _nao_encontrado()
    if not ctx.dono and row.get("user_id") != ctx.user_id:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Só quem enviou a peça ou o responsável pode excluí-la.")
    db_service.excluir(ctx.escritorio_id, str(documento_id))
    if row.get("arquivo_path"):
        storage_service.remover([row["arquivo_path"]])
    return Response(status_code=status.HTTP_204_NO_CONTENT)
