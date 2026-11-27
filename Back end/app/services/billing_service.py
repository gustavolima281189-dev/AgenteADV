"""Assinaturas via Stripe Checkout + Portal do Cliente.

Fluxo: dono clica "Assinar" → /billing/checkout cria sessão → Stripe cobra →
webhook `checkout.session.completed` promove o plano. Cancelamento/inadimplência
chegam por webhook e rebaixam para o gratuito.
"""
from __future__ import annotations

import logging
from typing import Any, Optional

import stripe

from app.config import settings
from app.plans import PLANOS_PAGOS
from app.services import tenancy

logger = logging.getLogger(__name__)


class StripeDesativado(RuntimeError):
    pass


def _stripe():
    if not settings.stripe_ativo:
        raise StripeDesativado()
    stripe.api_key = settings.stripe_secret_key
    return stripe


def _price(plano: str) -> Optional[str]:
    return {
        "profissional": settings.stripe_price_profissional,
        "escritorio": settings.stripe_price_escritorio,
    }.get(plano)


def criar_checkout(ctx: tenancy.Contexto, plano: str) -> str:
    if plano not in PLANOS_PAGOS:
        raise ValueError("Plano inválido.")
    price = _price(plano)
    s = _stripe()
    if not price:
        raise StripeDesativado()
    params: dict[str, Any] = dict(
        mode="subscription",
        line_items=[{"price": price, "quantity": 1}],
        client_reference_id=ctx.escritorio_id,
        metadata={"escritorio_id": ctx.escritorio_id, "plano": plano},
        subscription_data={"metadata": {"escritorio_id": ctx.escritorio_id, "plano": plano}},
        success_url=f"{settings.frontend_url}/app/conta?assinatura=ok",
        cancel_url=f"{settings.frontend_url}/app/conta?assinatura=cancelada",
        allow_promotion_codes=True,
        locale="pt-BR",
    )
    if ctx.stripe_customer_id:
        params["customer"] = ctx.stripe_customer_id
    else:
        params["customer_email"] = ctx.email
    return s.checkout.Session.create(**params).url


def criar_portal(ctx: tenancy.Contexto) -> str:
    s = _stripe()
    if not ctx.stripe_customer_id:
        raise ValueError("Este escritório ainda não tem assinatura.")
    return s.billing_portal.Session.create(
        customer=ctx.stripe_customer_id, return_url=f"{settings.frontend_url}/app/conta"
    ).url


def processar_webhook(payload: bytes, assinatura: str) -> str:
    s = _stripe()
    if not settings.stripe_webhook_secret:
        raise StripeDesativado()
    evento = s.Webhook.construct_event(payload, assinatura, settings.stripe_webhook_secret)
    tipo = evento["type"]
    obj = evento["data"]["object"]

    if tipo == "checkout.session.completed":
        meta = obj.get("metadata") or {}
        esc = meta.get("escritorio_id") or obj.get("client_reference_id")
        plano = meta.get("plano")
        if esc and plano in PLANOS_PAGOS:
            tenancy.atualizar_plano(esc, plano, obj.get("customer"), obj.get("subscription"))
            logger.info("Escritório %s assinou %s", esc, plano)

    elif tipo == "customer.subscription.updated":
        status = obj.get("status")
        meta = obj.get("metadata") or {}
        if status in ("canceled", "unpaid", "incomplete_expired"):
            tenancy.rebaixar_por_assinatura(obj["id"])
        elif status in ("active", "trialing") and meta.get("plano") in PLANOS_PAGOS:
            esc = meta.get("escritorio_id") or tenancy.escritorio_por_customer(obj.get("customer", ""))
            if esc:
                tenancy.atualizar_plano(esc, meta["plano"], obj.get("customer"), obj["id"])

    elif tipo == "customer.subscription.deleted":
        tenancy.rebaixar_por_assinatura(obj["id"])

    return tipo
