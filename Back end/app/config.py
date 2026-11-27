from __future__ import annotations

from typing import Optional

from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # LLM (qualquer API compatível com OpenAI: Groq, OpenAI, OpenRouter...)
    llm_api_key: str = Field(validation_alias=AliasChoices("LLM_API_KEY", "OPENAI_API_KEY"))
    llm_base_url: str = Field(
        default="https://api.groq.com/openai/v1",
        validation_alias=AliasChoices("LLM_BASE_URL", "OPENAI_BASE_URL"),
    )
    llm_model: str = Field(
        default="llama-3.3-70b-versatile",
        validation_alias=AliasChoices("LLM_MODEL", "OPENAI_MODEL"),
    )
    llm_max_chars: int = 14000

    # Supabase — a chave PRECISA ser a service_role (fica só no servidor)
    supabase_url: str
    supabase_service_key: str = Field(
        validation_alias=AliasChoices("SUPABASE_SERVICE_KEY", "SUPABASE_KEY")
    )
    supabase_table: str = "documentos_juridicos"
    storage_bucket: str = "pecas"

    # Limites de processamento
    max_pdf_size_mb: int = 20
    max_pages: int = 150
    ocr_dpi: int = 300
    min_chars_texto_nativo: int = 40  # abaixo disso a página é tratada como escaneada
    ocr_confianca_minima: float = 55.0  # abaixo disso o scan vai direto para revisão humana

    # Web
    cors_origins: str = "http://localhost:3000"
    frontend_url: str = "http://localhost:3000"
    contato_comercial_url: str = "mailto:contato@leitoradv.com.br"

    # Stripe (opcional — sem isso, o botão de assinatura cai no contato comercial)
    stripe_secret_key: Optional[str] = None
    stripe_webhook_secret: Optional[str] = None
    stripe_price_profissional: Optional[str] = None
    stripe_price_escritorio: Optional[str] = None

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    @property
    def cors_list(self) -> list[str]:
        return [o.strip().rstrip("/") for o in self.cors_origins.split(",") if o.strip()]

    @property
    def stripe_ativo(self) -> bool:
        return bool(self.stripe_secret_key)


settings = Settings()
