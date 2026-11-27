from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, Header, HTTPException, Request, Response, status

from app.auth import contexto_atual, somente_dono
from app.config import settings
from app.models.schemas import (
    CheckoutNovo, Conta, Convite, ConviteNovo, Equipe, Membro, PlanoInfo, RenomearEscritorio, UrlResposta, Uso,
)
from app.plans import PLANOS, Plano
from app.services import billing_service, db_service, storage_service, tenancy
from app.services.supabase_client import get_client
from app.services.tenancy import Contexto

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Conta, equipe e assinatura"])


def _plano_info(p: Plano) -> PlanoInfo:
    return PlanoInfo(id=p.id, nome=p.nome, preco_mensal_centavos=p.preco_mensal_centavos,
                     pecas_mes=p.pecas_mes, operadores=p.operadores, historico_dias=p.historico_dias)


@router.get("/plans", response_model=list[PlanoInfo], summary="Planos públicos")
def planos() -> list[PlanoInfo]:
    return [_plano_info(p) for p in PLANOS.values()]


# ── Conta ────────────────────────────────────────────────────────────────
@router.get("/me", response_model=Conta)
def minha_conta(ctx: Contexto = Depends(contexto_atual)) -> Conta:
    return Conta(
        user_id=ctx.user_id,
        email=ctx.email,
        escritorio_id=ctx.escritorio_id,
        escritorio_nome=ctx.escritorio_nome,
        papel=ctx.papel,
        plano=_plano_info(ctx.plano),
        uso=Uso(
            pecas_mes=db_service.contar_pecas_mes(ctx.escritorio_id),
            limite_pecas_mes=ctx.plano.pecas_mes,
            operadores=tenancy.contar_operadores(ctx.escritorio_id),
            limite_operadores=ctx.plano.operadores,
        ),
        assinatura_ativa=bool(ctx.stripe_subscription_id),
        stripe_disponivel=settings.stripe_ativo,
        contato_comercial_url=settings.contato_comercial_url,
        convites=[Convite(**c) for c in tenancy.convites_pendentes(ctx.email, ctx.escritorio_id)],
    )


@router.patch("/me/escritorio", status_code=status.HTTP_204_NO_CONTENT)
def renomear(body: RenomearEscritorio, ctx: Contexto = Depends(somente_dono)) -> Response:
    tenancy.renomear(ctx, body.nome)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.delete("/me", status_code=status.HTTP_204_NO_CONTENT, summary="Exclui a conta (LGPD)")
def excluir_conta(ctx: Contexto = Depends(contexto_atual)) -> Response:
    c = get_client()
    if ctx.dono:
        outros = [m for m in tenancy.listar_membros(ctx.escritorio_id) if m["id"] != ctx.membro_id]
        if outros:
            raise HTTPException(
                status.HTTP_409_CONFLICT,
                "Remova os demais membros da equipe antes de excluir a conta do responsável.",
            )
        if ctx.stripe_subscription_id:
            raise HTTPException(status.HTTP_409_CONFLICT, "Cancele a assinatura antes de excluir a conta.")
        storage_service.remover(db_service.caminhos_de_arquivo(ctx.escritorio_id))
        c.table("escritorios").delete().eq("id", ctx.escritorio_id).execute()  # cascata: membros e documentos
    else:
        c.table("membros").delete().eq("id", ctx.membro_id).execute()
    c.auth.admin.delete_user(ctx.user_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# ── Equipe ───────────────────────────────────────────────────────────────
@router.get("/team", response_model=Equipe)
def equipe(ctx: Contexto = Depends(contexto_atual)) -> Equipe:
    return Equipe(
        escritorio_nome=ctx.escritorio_nome,
        membros=[Membro(**m) for m in tenancy.listar_membros(ctx.escritorio_id)],
        limite_operadores=ctx.plano.operadores,
    )


@router.post("/team/invite", response_model=Membro, status_code=status.HTTP_201_CREATED)
def convidar(body: ConviteNovo, ctx: Contexto = Depends(somente_dono)) -> Membro:
    if tenancy.contar_operadores(ctx.escritorio_id) >= ctx.plano.operadores:
        raise HTTPException(
            status.HTTP_402_PAYMENT_REQUIRED,
            f"O plano {ctx.plano.nome} permite {ctx.plano.operadores} operador(es). Faça upgrade para o plano Escritório.",
        )
    email = str(body.email).lower()
    if any(m["email"] == email for m in tenancy.listar_membros(ctx.escritorio_id)):
        raise HTTPException(status.HTTP_409_CONFLICT, "Este e-mail já faz parte da equipe.")
    return Membro(**tenancy.convidar(ctx, email))


@router.delete("/team/{membro_id}", status_code=status.HTTP_204_NO_CONTENT)
def remover(membro_id: str, ctx: Contexto = Depends(somente_dono)) -> Response:
    if not tenancy.remover_membro(ctx, membro_id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Membro não encontrado.")
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/team/accept/{convite_id}", status_code=status.HTTP_204_NO_CONTENT)
def aceitar(convite_id: str, ctx: Contexto = Depends(contexto_atual)) -> Response:
    if ctx.dono and len(tenancy.listar_membros(ctx.escritorio_id)) > 1:
        raise HTTPException(status.HTTP_409_CONFLICT, "Você é responsável por um escritório com equipe ativa.")
    if not tenancy.aceitar_convite(ctx, convite_id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Convite não encontrado.")
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# ── Assinatura ───────────────────────────────────────────────────────────
@router.post("/billing/checkout", response_model=UrlResposta)
def checkout(body: CheckoutNovo, ctx: Contexto = Depends(somente_dono)) -> UrlResposta:
    try:
        return UrlResposta(url=billing_service.criar_checkout(ctx, body.plano))
    except billing_service.StripeDesativado:
        return UrlResposta(url=settings.contato_comercial_url)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc


@router.post("/billing/portal", response_model=UrlResposta)
def portal(ctx: Contexto = Depends(somente_dono)) -> UrlResposta:
    try:
        return UrlResposta(url=billing_service.criar_portal(ctx))
    except billing_service.StripeDesativado:
        return UrlResposta(url=settings.contato_comercial_url)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc


@router.post("/billing/webhook", include_in_schema=False)
async def webhook(request: Request, stripe_signature: str = Header("", alias="Stripe-Signature")) -> dict[str, str]:
    payload = await request.body()
    try:
        tipo = billing_service.processar_webhook(payload, stripe_signature)
    except billing_service.StripeDesativado as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Stripe não configurado.") from exc
    except Exception as exc:  # noqa: BLE001 — assinatura inválida ou payload ruim
        logger.warning("Webhook Stripe rejeitado: %s", exc)
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Webhook inválido.") from exc
    return {"recebido": tipo}
