from __future__ import annotations

import json
import logging
from functools import lru_cache
from typing import Any

from openai import OpenAI
from pydantic import ValidationError

from app.config import settings
from app.models.schemas import DadosExtraidos, StatusLeitura

logger = logging.getLogger(__name__)

_SYSTEM_PROMPT = """Você é um sistema de triagem jurídica brasileiro. Analise o texto de uma peça ou documento jurídico e responda APENAS com um objeto JSON válido, sem comentários, com exatamente estas chaves:

- "tipo": string. Ex.: "Petição Inicial", "Contestação", "Sentença", "Contrato de Prestação de Serviços", "Notificação Extrajudicial".
- "categoria_area": uma destas: "Cível", "Trabalhista", "Tributário", "Criminal", "Contratual", "Administrativo", "Previdenciário", "Família", "Consumidor", "Outros".
- "numero_processo_ou_id": string ou null. Prefira o número CNJ (NNNNNNN-DD.AAAA.J.TR.OOOO) quando existir.
- "data_identificada": data principal do documento em "YYYY-MM-DD", ou null. Nunca invente.
- "polo_ativo_ou_contratante": array de strings (nomes de autores, requerentes, reclamantes ou contratantes).
- "polo_passivo_ou_contratado": array de strings (réus, requeridos, reclamados ou contratados).
- "pedidos": array de strings curtas com os pedidos, obrigações ou determinações principais (máx. 10). Array vazio se não houver.
- "sintese": resumo técnico objetivo de até 3 linhas.
- "status_leitura": "Sucesso" se o texto é legível e é um documento jurídico; "Falha" caso contrário.
- "motivo_falha": string explicando o problema quando status_leitura for "Falha"; senão null.

Regras: não invente dados ausentes no texto; use null ou array vazio."""


class LlmIndisponivel(RuntimeError):
    pass


@lru_cache(maxsize=1)
def _client() -> OpenAI:
    return OpenAI(api_key=settings.llm_api_key, base_url=settings.llm_base_url, timeout=90, max_retries=2)


def preparar_texto(texto: str, limite: int | None = None) -> tuple[str, bool]:
    """Peças longas: mantém início (qualificação, fatos) e fim (pedidos, assinatura).
    Retorna (texto, foi_truncado)."""
    limite = limite or settings.llm_max_chars
    texto = texto.strip()
    if len(texto) <= limite:
        return texto, False
    cabeca = int(limite * 0.7)
    cauda = limite - cabeca
    return f"{texto[:cabeca]}\n\n[... trecho intermediário omitido ...]\n\n{texto[-cauda:]}", True


def extrair_dados(texto: str) -> tuple[DadosExtraidos, bool]:
    conteudo, truncado = preparar_texto(texto)
    try:
        resp = _client().chat.completions.create(
            model=settings.llm_model,
            messages=[
                {"role": "system", "content": _SYSTEM_PROMPT},
                {"role": "user", "content": f"Texto extraído do documento:\n\n{conteudo}"},
            ],
            response_format={"type": "json_object"},
            temperature=0,
            max_tokens=1500,
        )
    except Exception as exc:  # noqa: BLE001
        logger.exception("Chamada ao LLM falhou")
        raise LlmIndisponivel(str(exc)) from exc

    raw = resp.choices[0].message.content or "{}"
    return interpretar_resposta(raw), truncado


def interpretar_resposta(raw: str) -> DadosExtraidos:
    try:
        data: Any = json.loads(raw)
        if not isinstance(data, dict):
            raise ValueError("resposta não é um objeto JSON")
        dados = DadosExtraidos.model_validate(data)
    except (json.JSONDecodeError, ValidationError, ValueError) as exc:
        logger.warning("Saída do LLM inválida: %s | raw=%s", exc, raw[:500])
        return DadosExtraidos(
            status_leitura=StatusLeitura.FALHA,
            motivo_falha="A IA devolveu uma resposta fora do formato. Revise manualmente.",
            sintese="Extração automática não concluída.",
        )

    if dados.status_leitura == StatusLeitura.FALHA and not dados.motivo_falha:
        dados.motivo_falha = "A IA não reconheceu o conteúdo como documento jurídico legível."
    if dados.status_leitura == StatusLeitura.SUCESSO:
        dados.motivo_falha = None
    return dados
