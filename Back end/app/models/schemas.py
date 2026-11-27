from __future__ import annotations

import re
from datetime import date
from enum import Enum
from typing import Any, List, Optional

from pydantic import BaseModel, EmailStr, Field, field_validator

_DATA_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_VAZIOS = ("", "null", "none", "n/a", "nao identificado", "não identificado")


class CategoriaArea(str, Enum):
    CIVEL = "Cível"
    TRABALHISTA = "Trabalhista"
    TRIBUTARIO = "Tributário"
    CRIMINAL = "Criminal"
    CONTRATUAL = "Contratual"
    ADMINISTRATIVO = "Administrativo"
    PREVIDENCIARIO = "Previdenciário"
    FAMILIA = "Família"
    CONSUMIDOR = "Consumidor"
    OUTROS = "Outros"


class StatusLeitura(str, Enum):
    SUCESSO = "Sucesso"
    FALHA = "Falha"


def _vazio(v: Any) -> bool:
    return v is None or str(v).strip().lower() in _VAZIOS


def normalizar_data(v: Any) -> Optional[str]:
    """Aceita só datas reais YYYY-MM-DD; qualquer outra coisa vira None
    (evita que uma data inventada pela IA derrube o insert no banco)."""
    if _vazio(v):
        return None
    s = str(v).strip()[:10]
    if not _DATA_RE.match(s):
        return None
    try:
        date.fromisoformat(s)
    except ValueError:
        return None
    return s


def normalizar_lista(v: Any) -> List[str]:
    if _vazio(v):
        return []
    if isinstance(v, str):
        v = [v]
    if not isinstance(v, list):
        return []
    return [str(x).strip() for x in v if not _vazio(x)][:30]


def normalizar_categoria(v: Any) -> str:
    if _vazio(v):
        return CategoriaArea.OUTROS.value
    s = str(v).strip().lower()
    for c in CategoriaArea:
        if c.value.lower() == s:
            return c.value
    sem_acento = (
        s.replace("í", "i").replace("á", "a").replace("ú", "u").replace("é", "e").replace("ç", "c")
    )
    for c in CategoriaArea:
        alvo = c.value.lower().replace("í", "i").replace("á", "a").replace("ú", "u").replace("é", "e")
        if alvo == sem_acento:
            return c.value
    return CategoriaArea.OUTROS.value


class DadosExtraidos(BaseModel):
    """O que a IA devolve, já normalizado."""

    tipo: str = "Indeterminado"
    categoria_area: CategoriaArea = CategoriaArea.OUTROS
    numero_processo_ou_id: Optional[str] = None
    data_identificada: Optional[str] = None
    polo_ativo_ou_contratante: List[str] = Field(default_factory=list)
    polo_passivo_ou_contratado: List[str] = Field(default_factory=list)
    pedidos: List[str] = Field(default_factory=list)
    sintese: str = ""
    status_leitura: StatusLeitura = StatusLeitura.SUCESSO
    motivo_falha: Optional[str] = None

    @field_validator("tipo", mode="before")
    @classmethod
    def _tipo(cls, v: Any) -> str:
        return "Indeterminado" if _vazio(v) else str(v).strip()[:200]

    @field_validator("categoria_area", mode="before")
    @classmethod
    def _cat(cls, v: Any) -> str:
        return normalizar_categoria(v)

    @field_validator("numero_processo_ou_id", mode="before")
    @classmethod
    def _num(cls, v: Any) -> Optional[str]:
        return None if _vazio(v) else str(v).strip()[:120]

    @field_validator("data_identificada", mode="before")
    @classmethod
    def _data(cls, v: Any) -> Optional[str]:
        return normalizar_data(v)

    @field_validator("polo_ativo_ou_contratante", "polo_passivo_ou_contratado", "pedidos", mode="before")
    @classmethod
    def _listas(cls, v: Any) -> List[str]:
        return normalizar_lista(v)

    @field_validator("sintese", mode="before")
    @classmethod
    def _sintese(cls, v: Any) -> str:
        return "" if _vazio(v) else str(v).strip()[:2000]

    @field_validator("status_leitura", mode="before")
    @classmethod
    def _status(cls, v: Any) -> str:
        valor = v.value if isinstance(v, Enum) else str(v)
        return StatusLeitura.FALHA.value if valor.strip().lower() == "falha" else StatusLeitura.SUCESSO.value


class Documento(DadosExtraidos):
    id: str
    escritorio_id: Optional[str] = None
    user_id: Optional[str] = None
    nome_arquivo: Optional[str] = None
    paginas: Optional[int] = None
    metodo_extracao: Optional[str] = None
    texto_truncado: bool = False
    tem_arquivo: bool = False
    revisado: bool = False
    revisado_em: Optional[str] = None
    criado_em: Optional[str] = None


class DocumentoLista(BaseModel):
    itens: List[Documento]
    total: int
    pagina: int
    por_pagina: int


class DocumentoRevisao(BaseModel):
    """Correção humana. Campos omitidos não mudam."""

    tipo: Optional[str] = None
    categoria_area: Optional[CategoriaArea] = None
    numero_processo_ou_id: Optional[str] = None
    data_identificada: Optional[str] = None
    polo_ativo_ou_contratante: Optional[List[str]] = None
    polo_passivo_ou_contratado: Optional[List[str]] = None
    pedidos: Optional[List[str]] = None
    sintese: Optional[str] = None
    revisado: Optional[bool] = None

    @field_validator("data_identificada", mode="before")
    @classmethod
    def _data(cls, v: Any) -> Optional[str]:
        return normalizar_data(v)

    @field_validator("polo_ativo_ou_contratante", "polo_passivo_ou_contratado", "pedidos", mode="before")
    @classmethod
    def _listas(cls, v: Any) -> Optional[List[str]]:
        return None if v is None else normalizar_lista(v)


class Estatisticas(BaseModel):
    total: int
    sucesso: int
    falha: int
    revisao_pendente: int
    ultimos_7_dias: int
    por_area: dict[str, int]
    taxa_leitura: int


class Uso(BaseModel):
    pecas_mes: int
    limite_pecas_mes: int
    operadores: int
    limite_operadores: int


class PlanoInfo(BaseModel):
    id: str
    nome: str
    preco_mensal_centavos: int
    pecas_mes: int
    operadores: int
    historico_dias: Optional[int]


class Convite(BaseModel):
    id: str
    escritorio_id: str
    escritorio_nome: str


class Conta(BaseModel):
    user_id: str
    email: str
    escritorio_id: str
    escritorio_nome: str
    papel: str
    plano: PlanoInfo
    uso: Uso
    assinatura_ativa: bool
    stripe_disponivel: bool
    contato_comercial_url: str
    convites: List[Convite]


class Membro(BaseModel):
    id: str
    email: str
    papel: str
    status: str
    user_id: Optional[str] = None


class Equipe(BaseModel):
    escritorio_nome: str
    membros: List[Membro]
    limite_operadores: int


class ConviteNovo(BaseModel):
    email: EmailStr


class RenomearEscritorio(BaseModel):
    nome: str = Field(min_length=2, max_length=120)


class CheckoutNovo(BaseModel):
    plano: str


class UrlResposta(BaseModel):
    url: str
