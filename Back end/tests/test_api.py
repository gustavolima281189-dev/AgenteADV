"""Testes de API com serviços simulados (sem rede, sem Supabase)."""
import uuid

import pytest
from fastapi.testclient import TestClient

from app.auth import contexto_atual
from app.main import app
from app.models.schemas import DadosExtraidos, Documento
from app.plans import get_plano
from app.routers import documents
from app.services import ocr_service
from app.services.tenancy import Contexto

client = TestClient(app)


def _ctx(plano="gratuito", papel="dono"):
    return Contexto(
        user_id="u1", email="a@b.com", membro_id="m1", escritorio_id="e1", escritorio_nome="X",
        papel=papel, plano=get_plano(plano), stripe_customer_id=None, stripe_subscription_id=None,
    )


@pytest.fixture(autouse=True)
def limpar():
    yield
    app.dependency_overrides.clear()


def test_upload_sem_login_e_negado():
    r = client.post("/api/v1/documents/upload", files={"file": ("a.pdf", b"%PDF-1.4", "application/pdf")})
    assert r.status_code == 401


def test_listagem_sem_login_e_negada():
    assert client.get("/api/v1/documents").status_code == 401


def test_cors_nao_libera_qualquer_site():
    r = client.options("/api/v1/documents", headers={
        "Origin": "https://site-malicioso.com", "Access-Control-Request-Method": "GET"})
    assert r.headers.get("access-control-allow-origin") != "*"
    assert r.headers.get("access-control-allow-origin") != "https://site-malicioso.com"


def test_cota_estourada_retorna_402(monkeypatch):
    app.dependency_overrides[contexto_atual] = lambda: _ctx()
    monkeypatch.setattr(documents.db_service, "contar_pecas_mes", lambda e: 15)
    r = client.post("/api/v1/documents/upload", files={"file": ("a.pdf", b"%PDF-1.4", "application/pdf")})
    assert r.status_code == 402


def test_arquivo_que_nao_e_pdf(monkeypatch):
    app.dependency_overrides[contexto_atual] = lambda: _ctx()
    monkeypatch.setattr(documents.db_service, "contar_pecas_mes", lambda e: 0)
    r = client.post("/api/v1/documents/upload", files={"file": ("a.pdf", b"MZ executavel", "application/pdf")})
    assert r.status_code == 422


def test_upload_feliz(monkeypatch):
    app.dependency_overrides[contexto_atual] = lambda: _ctx()
    monkeypatch.setattr(documents.db_service, "contar_pecas_mes", lambda e: 0)
    monkeypatch.setattr(documents.ocr_service, "extrair_texto",
                        lambda b: ocr_service.Extracao(texto="PETIÇÃO INICIAL " * 10, paginas=1, paginas_ocr=0))
    monkeypatch.setattr(documents.llm_service, "extrair_dados", lambda t: (DadosExtraidos(tipo="Petição Inicial"), False))
    monkeypatch.setattr(documents.storage_service, "salvar", lambda p, b: p)
    capturado = {}

    def inserir(**kw):
        capturado.update(kw)
        return Documento(id=kw["documento_id"], escritorio_id=kw["escritorio_id"], tipo=kw["dados"].tipo, tem_arquivo=True)

    monkeypatch.setattr(documents.db_service, "inserir", inserir)
    r = client.post("/api/v1/documents/upload", files={"file": ("a.pdf", b"%PDF-1.4 ...", "application/pdf")})
    assert r.status_code == 201, r.text
    assert r.json()["tipo"] == "Petição Inicial"
    assert capturado["escritorio_id"] == "e1" and capturado["user_id"] == "u1"
    assert capturado["arquivo_path"].startswith("e1/")


def test_texto_ilegivel_nao_chama_ia(monkeypatch):
    app.dependency_overrides[contexto_atual] = lambda: _ctx()
    monkeypatch.setattr(documents.db_service, "contar_pecas_mes", lambda e: 0)
    monkeypatch.setattr(documents.ocr_service, "extrair_texto",
                        lambda b: ocr_service.Extracao(texto="  ", paginas=1, paginas_ocr=1))

    def nao_chamar(t):
        raise AssertionError("IA não deveria ser chamada")

    monkeypatch.setattr(documents.llm_service, "extrair_dados", nao_chamar)
    monkeypatch.setattr(documents.storage_service, "salvar", lambda p, b: p)
    monkeypatch.setattr(documents.db_service, "inserir",
                        lambda **kw: Documento(id=kw["documento_id"], status_leitura=kw["dados"].status_leitura))
    r = client.post("/api/v1/documents/upload", files={"file": ("a.pdf", b"%PDF-1.4", "application/pdf")})
    assert r.status_code == 201 and r.json()["status_leitura"] == "Falha"


def test_operador_nao_exclui_peca_de_outro(monkeypatch):
    app.dependency_overrides[contexto_atual] = lambda: _ctx(papel="operador")
    monkeypatch.setattr(documents.db_service, "obter", lambda e, d: {"id": d, "user_id": "outra-pessoa"})
    r = client.delete(f"/api/v1/documents/{uuid.uuid4()}")
    assert r.status_code == 403


def test_convite_respeita_limite_do_plano(monkeypatch):
    from app.routers import account

    app.dependency_overrides[contexto_atual] = lambda: _ctx(plano="profissional")
    monkeypatch.setattr(account.tenancy, "contar_operadores", lambda e: 1)
    r = client.post("/api/v1/team/invite", json={"email": "novo@x.com"})
    assert r.status_code == 402


def test_operador_nao_convida(monkeypatch):
    app.dependency_overrides[contexto_atual] = lambda: _ctx(plano="escritorio", papel="operador")
    r = client.post("/api/v1/team/invite", json={"email": "novo@x.com"})
    assert r.status_code == 403


def test_checkout_sem_stripe_cai_no_contato():
    app.dependency_overrides[contexto_atual] = lambda: _ctx()
    r = client.post("/api/v1/billing/checkout", json={"plano": "profissional"})
    assert r.status_code == 200 and r.json()["url"].startswith("mailto:")


def test_planos_publicos():
    r = client.get("/api/v1/plans")
    assert [p["id"] for p in r.json()] == ["gratuito", "profissional", "escritorio"]
