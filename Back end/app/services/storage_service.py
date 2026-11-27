"""PDF original em bucket PRIVADO do Supabase Storage. Acesso só por URL assinada temporária."""
from __future__ import annotations

import logging
from typing import Optional

from app.config import settings
from app.services.supabase_client import get_client

logger = logging.getLogger(__name__)


def _bucket():
    return get_client().storage.from_(settings.storage_bucket)


def caminho(escritorio_id: str, documento_id: str) -> str:
    return f"{escritorio_id}/{documento_id}.pdf"


def salvar(path: str, pdf_bytes: bytes) -> Optional[str]:
    try:
        _bucket().upload(path, pdf_bytes, {"content-type": "application/pdf", "upsert": "true"})
        return path
    except Exception:  # noqa: BLE001 — a análise não deve se perder por falha no storage
        logger.exception("Falha ao salvar PDF no storage (%s)", path)
        return None


def url_assinada(path: str, nome: str, segundos: int = 120) -> str:
    r = _bucket().create_signed_url(path, segundos, {"download": nome or True})
    url = r.get("signedURL") or r.get("signedUrl") or r.get("signed_url")
    if not url:
        raise RuntimeError("Storage não retornou URL assinada")
    return url


def remover(paths: list[str]) -> None:
    if not paths:
        return
    try:
        for i in range(0, len(paths), 100):
            _bucket().remove(paths[i : i + 100])
    except Exception:  # noqa: BLE001
        logger.exception("Falha ao remover %d arquivo(s) do storage", len(paths))
