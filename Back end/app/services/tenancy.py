"""Escritórios (tenants) e membros.

Regra de ouro: todo documento pertence a um escritório; o usuário só enxerga
documentos do escritório em que é membro ativo.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any, Optional

from app.plans import Plano, get_plano
from app.services.supabase_client import get_client

logger = logging.getLogger(__name__)

_SELECT_MEMBRO = "id,escritorio_id,papel,escritorios(id,nome,plano,stripe_customer_id,stripe_subscription_id)"


@dataclass
class Contexto:
    user_id: str
    email: str
    membro_id: str
    escritorio_id: str
    escritorio_nome: str
    papel: str
    plano: Plano
    stripe_customer_id: Optional[str]
    stripe_subscription_id: Optional[str]

    @property
    def dono(self) -> bool:
        return self.papel == "dono"


def _montar(user_id: str, email: str, row: dict[str, Any]) -> Contexto:
    esc = row.get("escritorios") or {}
    return Contexto(
        user_id=user_id,
        email=email,
        membro_id=row["id"],
        escritorio_id=row["escritorio_id"],
        escritorio_nome=esc.get("nome") or "Meu escritório",
        papel=row["papel"],
        plano=get_plano(esc.get("plano")),
        stripe_customer_id=esc.get("stripe_customer_id"),
        stripe_subscription_id=esc.get("stripe_subscription_id"),
    )


def _membro_ativo(user_id: str) -> Optional[dict[str, Any]]:
    r = (
        get_client()
        .table("membros")
        .select(_SELECT_MEMBRO)
        .eq("user_id", user_id)
        .eq("status", "ativo")
        .limit(1)
        .execute()
    )
    return r.data[0] if r.data else None


def obter_contexto(user_id: str, email: str) -> Contexto:
    email = email.lower().strip()
    row = _membro_ativo(user_id)
    if row:
        return _montar(user_id, email, row)

    c = get_client()

    # 1) Convite pendente para este e-mail → entra no escritório que convidou
    convite = (
        c.table("membros").select("id").eq("email", email).eq("status", "convidado")
        .order("criado_em").limit(1).execute()
    )
    if convite.data:
        c.table("membros").update({"user_id": user_id, "status": "ativo"}).eq("id", convite.data[0]["id"]).execute()
        row = _membro_ativo(user_id)
        if row:
            return _montar(user_id, email, row)

    # 2) Primeiro acesso → cria escritório próprio no plano gratuito
    nome = f"Escritório de {email.split('@')[0]}"
    esc = c.table("escritorios").insert({"nome": nome, "plano": "gratuito"}).execute().data[0]
    try:
        c.table("membros").insert(
            {"escritorio_id": esc["id"], "user_id": user_id, "email": email, "papel": "dono", "status": "ativo"}
        ).execute()
    except Exception:  # noqa: BLE001 — corrida: outra requisição já criou
        logger.info("Membro já criado em paralelo; descartando escritório órfão %s", esc["id"])
        c.table("escritorios").delete().eq("id", esc["id"]).execute()
    else:
        # documentos antigos (antes do multiempresa) passam para o novo escritório
        c.table("documentos_juridicos").update({"escritorio_id": esc["id"]}).eq("user_id", user_id).is_(
            "escritorio_id", "null"
        ).execute()

    row = _membro_ativo(user_id)
    if not row:
        raise RuntimeError("Não foi possível inicializar a conta.")
    return _montar(user_id, email, row)


def convites_pendentes(email: str, escritorio_atual: str) -> list[dict[str, Any]]:
    r = (
        get_client().table("membros").select("id,escritorio_id,escritorios(nome)")
        .eq("email", email.lower()).eq("status", "convidado").execute()
    )
    return [
        {"id": m["id"], "escritorio_id": m["escritorio_id"], "escritorio_nome": (m.get("escritorios") or {}).get("nome", "")}
        for m in (r.data or []) if m["escritorio_id"] != escritorio_atual
    ]


def contar_operadores(escritorio_id: str) -> int:
    r = get_client().table("membros").select("id", count="exact").eq("escritorio_id", escritorio_id).execute()
    return r.count or 0


def listar_membros(escritorio_id: str) -> list[dict[str, Any]]:
    r = (
        get_client().table("membros").select("id,email,papel,status,user_id")
        .eq("escritorio_id", escritorio_id).order("criado_em").execute()
    )
    return r.data or []


def convidar(ctx: Contexto, email: str) -> dict[str, Any]:
    r = (
        get_client().table("membros")
        .insert({"escritorio_id": ctx.escritorio_id, "email": email.lower().strip(), "papel": "operador", "status": "convidado"})
        .execute()
    )
    return r.data[0]


def remover_membro(ctx: Contexto, membro_id: str) -> bool:
    r = (
        get_client().table("membros").delete()
        .eq("id", membro_id).eq("escritorio_id", ctx.escritorio_id).neq("papel", "dono").execute()
    )
    return bool(r.data)


def aceitar_convite(ctx: Contexto, convite_id: str) -> bool:
    c = get_client()
    conv = (
        c.table("membros").select("id,escritorio_id").eq("id", convite_id)
        .eq("email", ctx.email).eq("status", "convidado").limit(1).execute()
    )
    if not conv.data:
        return False
    # sai do escritório atual (os documentos ficam com o escritório de origem)
    c.table("membros").delete().eq("id", ctx.membro_id).execute()
    c.table("membros").update({"user_id": ctx.user_id, "status": "ativo"}).eq("id", convite_id).execute()
    return True


def renomear(ctx: Contexto, nome: str) -> None:
    get_client().table("escritorios").update({"nome": nome.strip()}).eq("id", ctx.escritorio_id).execute()


def atualizar_plano(
    escritorio_id: str,
    plano: str,
    customer_id: Optional[str] = None,
    subscription_id: Optional[str] = None,
) -> None:
    dados: dict[str, Any] = {"plano": plano, "stripe_subscription_id": subscription_id}
    if customer_id:
        dados["stripe_customer_id"] = customer_id
    get_client().table("escritorios").update(dados).eq("id", escritorio_id).execute()


def rebaixar_por_assinatura(subscription_id: str) -> None:
    get_client().table("escritorios").update({"plano": "gratuito", "stripe_subscription_id": None}).eq(
        "stripe_subscription_id", subscription_id
    ).execute()


def escritorio_por_customer(customer_id: str) -> Optional[str]:
    r = get_client().table("escritorios").select("id").eq("stripe_customer_id", customer_id).limit(1).execute()
    return r.data[0]["id"] if r.data else None
