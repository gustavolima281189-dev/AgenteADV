"""Fonte única dos planos comerciais.

Se mudar algo aqui, atualize também `Front end/src/lib/plans.ts` (exibição).
O backend é quem aplica os limites; o front só mostra.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class Plano:
    id: str
    nome: str
    preco_mensal_centavos: int
    pecas_mes: int
    operadores: int
    historico_dias: Optional[int]  # None = permanente


PLANOS: dict[str, Plano] = {
    "gratuito": Plano("gratuito", "Gratuito", 0, pecas_mes=15, operadores=1, historico_dias=30),
    "profissional": Plano("profissional", "Profissional", 14900, pecas_mes=300, operadores=1, historico_dias=None),
    "escritorio": Plano("escritorio", "Escritório", 44900, pecas_mes=1500, operadores=10, historico_dias=None),
}

PLANO_PADRAO = "gratuito"
PLANOS_PAGOS = ("profissional", "escritorio")


def get_plano(plano_id: Optional[str]) -> Plano:
    return PLANOS.get(plano_id or PLANO_PADRAO, PLANOS[PLANO_PADRAO])
