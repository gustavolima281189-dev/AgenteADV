from __future__ import annotations

import logging
from typing import Optional

from fastapi import Depends, Header, HTTPException, status

from app.services import tenancy
from app.services.supabase_client import get_client

logger = logging.getLogger(__name__)


def _token(authorization: Optional[str]) -> str:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Faça login para continuar.")
    return authorization.split(" ", 1)[1].strip()


def contexto_atual(authorization: Optional[str] = Header(None)) -> tenancy.Contexto:
    token = _token(authorization)
    try:
        user = get_client().auth.get_user(token).user
    except Exception:  # noqa: BLE001
        user = None
    if not user:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Sessão expirada. Entre novamente.")
    try:
        return tenancy.obter_contexto(str(user.id), user.email or "")
    except Exception as exc:  # noqa: BLE001
        logger.exception("Falha ao carregar conta")
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Não foi possível carregar sua conta.") from exc


def somente_dono(ctx: tenancy.Contexto = Depends(contexto_atual)) -> tenancy.Contexto:
    if not ctx.dono:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Apenas o responsável pelo escritório pode fazer isso.")
    return ctx
