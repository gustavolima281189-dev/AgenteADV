import io
import json

import pytest

from app.models.schemas import DadosExtraidos, StatusLeitura, normalizar_categoria, normalizar_data
from app.services import llm_service, ocr_service


def test_data_invalida_vira_none():
    assert normalizar_data("2024-02-30") is None
    assert normalizar_data("12/03/2024") is None
    assert normalizar_data("null") is None
    assert normalizar_data("2024-03-12") == "2024-03-12"


def test_categoria_tolera_variacao():
    assert normalizar_categoria("civel") == "Cível"
    assert normalizar_categoria("TRABALHISTA") == "Trabalhista"
    assert normalizar_categoria("Ambiental") == "Outros"


def test_resposta_valida_da_ia():
    raw = json.dumps({
        "tipo": "Petição Inicial", "categoria_area": "Cível", "numero_processo_ou_id": "0001234-56.2024.8.26.0100",
        "data_identificada": "2024-05-02", "polo_ativo_ou_contratante": ["Maria"], "polo_passivo_ou_contratado": "Banco X",
        "pedidos": ["Danos morais"], "sintese": "Ação de indenização.", "status_leitura": "Sucesso", "motivo_falha": "x",
    })
    d = llm_service.interpretar_resposta(raw)
    assert d.status_leitura == StatusLeitura.SUCESSO
    assert d.polo_passivo_ou_contratado == ["Banco X"]
    assert d.motivo_falha is None


def test_resposta_quebrada_vai_para_revisao():
    d = llm_service.interpretar_resposta("isto não é json")
    assert d.status_leitura == StatusLeitura.FALHA
    assert d.motivo_falha


def test_falha_sem_motivo_ganha_motivo():
    d = llm_service.interpretar_resposta(json.dumps({"status_leitura": "Falha"}))
    assert d.motivo_falha


def test_texto_longo_preserva_inicio_e_fim():
    texto = "INICIO " + ("x" * 50_000) + " PEDIDOS FINAIS"
    out, truncado = llm_service.preparar_texto(texto, limite=1000)
    assert truncado and out.startswith("INICIO") and out.endswith("PEDIDOS FINAIS")
    assert len(out) < 1100


def _pdf(paginas: list[str]) -> bytes:
    from reportlab.pdfgen import canvas

    buf = io.BytesIO()
    c = canvas.Canvas(buf)
    for texto in paginas:
        y = 800
        for linha in texto.split("\n"):
            c.drawString(40, y, linha)
            y -= 14
        c.showPage()
    c.save()
    return buf.getvalue()


def test_pdf_digital_nao_usa_ocr():
    linha = "EXCELENTISSIMO SENHOR DOUTOR JUIZ DE DIREITO DA VARA CIVEL"
    e = ocr_service.extrair_texto(_pdf([linha, linha]))
    assert e.paginas == 2 and e.paginas_ocr == 0 and e.metodo == "texto_nativo"
    assert "JUIZ DE DIREITO" in e.texto


def test_pdf_invalido():
    with pytest.raises(ocr_service.PdfInvalido):
        ocr_service.extrair_texto(b"%PDF-lixo")


def test_limite_de_paginas(monkeypatch):
    monkeypatch.setattr(ocr_service.settings, "max_pages", 2)
    with pytest.raises(ocr_service.PdfGrandeDemais):
        ocr_service.extrair_texto(_pdf(["a" * 50] * 3))


def test_dados_padrao_sao_validos():
    assert DadosExtraidos().tipo == "Indeterminado"


def test_montar_texto_ocr_e_confianca():
    dados = {"text": ["Olá", "mundo", "", "fim"], "conf": ["90", "80", "-1", "70"],
             "block_num": [1, 1, 1, 2], "par_num": [1, 1, 1, 1], "line_num": [1, 1, 1, 1]}
    texto, conf = ocr_service.montar_texto_ocr(dados)
    assert texto == "Olá mundo\nfim" and conf == 80


def test_scan_com_baixa_confianca_e_ilegivel():
    e = ocr_service.Extracao(texto="x" * 5000, paginas=1, paginas_ocr=1, confianca_ocr=30)
    assert e.ilegivel
    e2 = ocr_service.Extracao(texto="x" * 5000, paginas=1, paginas_ocr=1, confianca_ocr=88)
    assert not e2.ilegivel
    e3 = ocr_service.Extracao(texto="x" * 5000, paginas=2, paginas_ocr=1, confianca_ocr=20)
    assert not e3.ilegivel  # há página digital boa: deixa a IA tentar
