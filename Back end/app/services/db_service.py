"""Documentos. Toda função recebe escritorio_id e filtra por ele (o cliente usa service_role)."""
from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
from typing import Any, Optional

from app.config import settings
from app.models.schemas import DadosExtraidos, Documento
from app.plans import Plano
from app.services.supabase_client import get_client

logger = logging.getLogger(__name__)

_COLUNAS = (
    "id,escritorio_id,user_id,tipo,categoria_area,numero_processo_ou_id,data_identificada,"
    "polo_ativo_ou_contratante,polo_passivo_ou_contratado,pedidos,sintese,status_leitura,"
    "motivo_falha,nome_arquivo,paginas,metodo_extracao,texto_truncado,arquivo_path,"
    "revisado,revisado_em,criado_em"
)


def _t():
    return get_client().table(settings.supabase_table)


def _agora() -> datetime:
    return datetime.now(timezone.utc)


def inicio_do_mes() -> str:
    a = _agora()
    return a.replace(day=1, hour=0, minute=0, second=0, microsecond=0).isoformat()


def texto_busca(d: DadosExtraidos, nome_arquivo: Optional[str] = None) -> str:
    partes = [
        d.tipo, d.categoria_area.value if hasattr(d.categoria_area, "value") else str(d.categoria_area),
        d.numero_processo_ou_id or "", d.sintese, nome_arquivo or "",
        *d.polo_ativo_ou_contratante, *d.polo_passivo_ou_contratado, *d.pedidos,
    ]
    return " ".join(p for p in partes if p).lower()[:8000]


def para_documento(row: dict[str, Any]) -> Documento:
    row = dict(row)
    row["tem_arquivo"] = bool(row.pop("arquivo_path", None))
    for k in ("polo_ativo_ou_contratante", "polo_passivo_ou_contratado", "pedidos"):
        row[k] = row.get(k) or []
    return Documento.model_validate(row)


def contar_pecas_mes(escritorio_id: str) -> int:
    r = _t().select("id", count="exact").eq("escritorio_id", escritorio_id).gte("criado_em", inicio_do_mes()).limit(1).execute()
    return r.count or 0


def inserir(
    *,
    documento_id: str,
    escritorio_id: str,
    user_id: str,
    dados: DadosExtraidos,
    nome_arquivo: str,
    paginas: int,
    metodo: str,
    truncado: bool,
    arquivo_path: Optional[str],
) -> Documento:
    payload = dados.model_dump(mode="json")
    payload.update(
        id=documento_id,
        escritorio_id=escritorio_id,
        user_id=user_id,
        nome_arquivo=nome_arquivo[:255],
        paginas=paginas,
        metodo_extracao=metodo,
        texto_truncado=truncado,
        arquivo_path=arquivo_path,
        busca_texto=texto_busca(dados, nome_arquivo),
    )
    r = _t().insert(payload).execute()
    if not r.data:
        raise RuntimeError("Insert não retornou dados")
    return para_documento({k: v for k, v in r.data[0].items() if k != "busca_texto"})


def _corte_historico(plano: Plano) -> Optional[str]:
    if plano.historico_dias is None:
        return None
    return (_agora() - timedelta(days=plano.historico_dias)).isoformat()


def _sanitizar_busca(q: str) -> str:
    # caracteres com significado na sintaxe do PostgREST
    return "".join(ch for ch in q.lower() if ch not in ",()*%\\:\"'").strip()[:100]


def listar(
    escritorio_id: str,
    plano: Plano,
    *,
    pagina: int = 1,
    por_pagina: int = 25,
    q: str = "",
    area: str = "",
    status: str = "",
    revisao: bool = False,
) -> tuple[list[Documento], int]:
    query = _t().select(_COLUNAS, count="exact").eq("escritorio_id", escritorio_id)
    corte = _corte_historico(plano)
    if corte:
        query = query.gte("criado_em", corte)
    termo = _sanitizar_busca(q)
    if termo:
        query = query.ilike("busca_texto", f"%{termo}%")
    if area:
        query = query.eq("categoria_area", area)
    if status:
        query = query.eq("status_leitura", status)
    if revisao:
        query = query.eq("status_leitura", "Falha").eq("revisado", False)
    inicio = (pagina - 1) * por_pagina
    r = query.order("criado_em", desc=True).range(inicio, inicio + por_pagina - 1).execute()
    return [para_documento(x) for x in (r.data or [])], r.count or 0


def obter(escritorio_id: str, documento_id: str) -> Optional[dict[str, Any]]:
    r = _t().select(_COLUNAS).eq("escritorio_id", escritorio_id).eq("id", documento_id).limit(1).execute()
    return r.data[0] if r.data else None


def atualizar(escritorio_id: str, documento_id: str, mudancas: dict[str, Any]) -> Optional[Documento]:
    atual = obter(escritorio_id, documento_id)
    if not atual:
        return None
    if mudancas.get("revisado") is True:
        mudancas["revisado_em"] = _agora().isoformat()
    elif mudancas.get("revisado") is False:
        mudancas["revisado_em"] = None
    mesclado = {**atual, **mudancas}
    dados = DadosExtraidos.model_validate(
        {k: mesclado.get(k) for k in DadosExtraidos.model_fields if k in mesclado}
    )
    mudancas["busca_texto"] = texto_busca(dados, mesclado.get("nome_arquivo"))
    r = _t().update(mudancas).eq("escritorio_id", escritorio_id).eq("id", documento_id).execute()
    if not r.data:
        return None
    return para_documento({k: v for k, v in r.data[0].items() if k != "busca_texto"})


def excluir(escritorio_id: str, documento_id: str) -> Optional[dict[str, Any]]:
    atual = obter(escritorio_id, documento_id)
    if not atual:
        return None
    _t().delete().eq("escritorio_id", escritorio_id).eq("id", documento_id).execute()
    return atual


def caminhos_de_arquivo(escritorio_id: str) -> list[str]:
    r = _t().select("arquivo_path").eq("escritorio_id", escritorio_id).not_.is_("arquivo_path", "null").execute()
    return [x["arquivo_path"] for x in (r.data or [])]


def estatisticas(escritorio_id: str, plano: Plano) -> dict[str, Any]:
    query = _t().select("categoria_area,status_leitura,revisado,criado_em").eq("escritorio_id", escritorio_id)
    corte = _corte_historico(plano)
    if corte:
        query = query.gte("criado_em", corte)
    linhas: list[dict[str, Any]] = []
    passo, inicio = 1000, 0
    while True:  # pagina para não depender do limite padrão do PostgREST
        r = query.range(inicio, inicio + passo - 1).execute()
        lote = r.data or []
        linhas.extend(lote)
        if len(lote) < passo or inicio > 50_000:
            break
        inicio += passo

    sete = _agora() - timedelta(days=7)
    por_area: dict[str, int] = {}
    sucesso = falha = pendente = ultimos7 = 0
    for d in linhas:
        por_area[d["categoria_area"]] = por_area.get(d["categoria_area"], 0) + 1
        if d["status_leitura"] == "Sucesso":
            sucesso += 1
        else:
            falha += 1
            if not d.get("revisado"):
                pendente += 1
        try:
            if datetime.fromisoformat(str(d["criado_em"]).replace("Z", "+00:00")) >= sete:
                ultimos7 += 1
        except ValueError:
            pass
    total = len(linhas)
    return {
        "total": total,
        "sucesso": sucesso,
        "falha": falha,
        "revisao_pendente": pendente,
        "ultimos_7_dias": ultimos7,
        "por_area": dict(sorted(por_area.items(), key=lambda kv: -kv[1])),
        "taxa_leitura": round(sucesso * 100 / total) if total else 0,
    }
