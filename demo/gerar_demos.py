"""Gera PDFs FICTÍCIOS para demonstrar o Leitor ADV.

Uso:  pip install reportlab pillow  &&  python demo/gerar_demos.py
Saída: demo/pdfs/*.pdf

Cobre os três caminhos do sistema:
  1-3  PDF digital (texto nativo, sem OCR)
  4    PDF escaneado (imagem → OCR)
  5    PDF ilegível (vai para a fila de revisão)
Todos os nomes, CPFs, CNPJs e números de processo são inventados.
"""
from __future__ import annotations

import io
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

OUT = Path(__file__).parent / "pdfs"
AVISO = "DOCUMENTO FICTÍCIO PARA DEMONSTRAÇÃO — LEITOR ADV"

corpo = ParagraphStyle("c", fontName="Times-Roman", fontSize=12, leading=18, alignment=4, spaceAfter=8)
titulo = ParagraphStyle("t", parent=corpo, fontName="Times-Bold", alignment=1, spaceAfter=14)
cab = ParagraphStyle("h", parent=corpo, fontName="Times-Bold")


def rodape(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 8)
    canvas.drawCentredString(A4[0] / 2, 1.2 * cm, f"{AVISO} · pág. {doc.page}")
    canvas.restoreState()


def pdf_digital(nome: str, blocos: list[tuple[str, str]]) -> None:
    doc = SimpleDocTemplate(str(OUT / nome), pagesize=A4, leftMargin=3 * cm, rightMargin=2 * cm,
                            topMargin=2.5 * cm, bottomMargin=2.5 * cm, title=nome)
    flow = []
    for estilo, texto in blocos:
        flow.append(Paragraph(texto, {"t": titulo, "h": cab, "c": corpo}[estilo]))
        if estilo == "t":
            flow.append(Spacer(1, 6))
    doc.build(flow, onFirstPage=rodape, onLaterPages=rodape)


PETICAO = [
    ("c", "EXCELENTÍSSIMO SENHOR DOUTOR JUIZ DE DIREITO DA 3ª VARA CÍVEL DO FORO CENTRAL DA COMARCA DE SÃO PAULO – SP"),
    ("c", "Processo nº 1004567-21.2026.8.26.0100"),
    ("c", "<b>MARIA APARECIDA SOUZA</b>, brasileira, aposentada, portadora do CPF nº 000.111.222-33, residente na Rua das Acácias, 120, São Paulo – SP, por seu advogado infra-assinado, vem propor a presente"),
    ("t", "AÇÃO DECLARATÓRIA DE INEXISTÊNCIA DE DÉBITO C/C INDENIZAÇÃO POR DANOS MORAIS E PEDIDO DE TUTELA DE URGÊNCIA"),
    ("c", "em face de <b>BANCO HORIZONTE S.A.</b>, inscrito no CNPJ nº 00.000.000/0001-00, com sede na Avenida Paulista, 1000, São Paulo – SP, pelos fatos e fundamentos a seguir expostos."),
    ("h", "I – DOS FATOS"),
    ("c", "Em 03 de outubro de 2026, a Autora foi surpreendida ao tentar realizar compra a prazo e descobrir que seu nome estava inscrito nos órgãos de proteção ao crédito, por suposto débito de R$ 4.832,17 referente ao contrato nº 98765-X, que jamais celebrou com o Réu."),
    ("c", "A Autora nunca manteve relação contratual com a instituição ré, não recebeu cartão, não autorizou empréstimo e não foi notificada previamente da inscrição, como exige o art. 43, §2º, do Código de Defesa do Consumidor."),
    ("c", "Procurou o Réu por três vezes (protocolos 2026100311, 2026100587 e 2026101102), sem qualquer solução, permanecendo a negativação até a presente data."),
    ("h", "II – DO DIREITO"),
    ("c", "A relação é de consumo, aplicando-se a inversão do ônus da prova (art. 6º, VIII, CDC) e a responsabilidade objetiva do fornecedor (art. 14, CDC). A inscrição indevida gera dano moral presumido, conforme entendimento consolidado do Superior Tribunal de Justiça."),
    ("h", "III – DA TUTELA DE URGÊNCIA"),
    ("c", "Presentes a probabilidade do direito e o perigo de dano, requer a concessão de tutela de urgência (art. 300, CPC) para determinar a imediata exclusão do nome da Autora dos cadastros restritivos, sob pena de multa diária."),
    ("h", "IV – DOS PEDIDOS"),
    ("c", "Diante do exposto, requer: a) a concessão da tutela de urgência para exclusão imediata da negativação, sob pena de multa diária de R$ 500,00; b) a declaração de inexistência do débito de R$ 4.832,17; c) a condenação do Réu ao pagamento de indenização por danos morais no valor de R$ 15.000,00; d) a inversão do ônus da prova; e) a condenação do Réu nas custas e honorários advocatícios de 20% sobre o valor da condenação."),
    ("c", "Dá-se à causa o valor de R$ 19.832,17."),
    ("c", "Termos em que pede deferimento.<br/>São Paulo, 10 de novembro de 2026."),
    ("c", "<b>Dr. Ricardo Fictício</b> – OAB/SP 000.000"),
]

TRABALHISTA = [
    ("c", "EXCELENTÍSSIMO SENHOR DOUTOR JUIZ DA 11ª VARA DO TRABALHO DE SÃO PAULO – SP"),
    ("c", "Processo nº 0010234-55.2026.5.02.0011"),
    ("c", "<b>JOÃO PEDRO LIMA</b>, brasileiro, motorista, CTPS nº 000000 série 000-SP, CPF nº 444.555.666-77, vem ajuizar"),
    ("t", "RECLAMAÇÃO TRABALHISTA"),
    ("c", "em face de <b>LOGÍSTICA RÁPIDA LTDA.</b>, CNPJ nº 11.111.111/0001-11, pelos fatos a seguir."),
    ("h", "DO CONTRATO DE TRABALHO"),
    ("c", "O Reclamante foi admitido em 02/03/2022 na função de motorista de entregas, com salário de R$ 2.900,00, e dispensado sem justa causa em 15/09/2026, sem receber as verbas rescisórias."),
    ("c", "Cumpria jornada das 6h às 19h, de segunda a sábado, com 30 minutos de intervalo, sem pagamento de horas extras."),
    ("h", "DOS PEDIDOS"),
    ("c", "Requer a condenação da Reclamada ao pagamento de: 1) verbas rescisórias (aviso prévio, 13º proporcional, férias + 1/3, FGTS + 40%); 2) horas extras com adicional de 50% e reflexos; 3) intervalo intrajornada suprimido (art. 71, §4º, CLT); 4) multa do art. 477, §8º, da CLT; 5) honorários de sucumbência."),
    ("c", "Atribui-se à causa o valor de R$ 68.400,00.<br/>São Paulo, 20 de outubro de 2026."),
    ("c", "<b>Dra. Helena Exemplo</b> – OAB/SP 111.111"),
]

CONTRATO = [
    ("t", "CONTRATO DE PRESTAÇÃO DE SERVIÇOS DE SOFTWARE"),
    ("c", "Pelo presente instrumento, de um lado <b>CLÍNICA VIDA PLENA LTDA.</b>, CNPJ nº 22.222.222/0001-22, doravante CONTRATANTE, e de outro <b>TECHMED SISTEMAS LTDA.</b>, CNPJ nº 33.333.333/0001-33, doravante CONTRATADA, celebram o presente contrato, regido pelas cláusulas seguintes."),
    ("h", "CLÁUSULA 1ª – DO OBJETO"),
    ("c", "Licença de uso do sistema de prontuário eletrônico TechMed Pro para até 25 usuários, incluindo implantação, treinamento e suporte técnico."),
    ("h", "CLÁUSULA 2ª – DO PREÇO"),
    ("c", "A CONTRATANTE pagará R$ 3.200,00 mensais, com vencimento todo dia 10, reajustados anualmente pelo IPCA."),
    ("h", "CLÁUSULA 3ª – DO PRAZO"),
    ("c", "Vigência de 24 meses a partir de 01/12/2026, renovável automaticamente por iguais períodos, salvo aviso com 60 dias de antecedência."),
    ("h", "CLÁUSULA 4ª – DA PROTEÇÃO DE DADOS"),
    ("c", "A CONTRATADA atuará como operadora de dados pessoais nos termos da Lei nº 13.709/2018 (LGPD), obrigando-se a manter sigilo, adotar medidas de segurança e comunicar incidentes em até 48 horas."),
    ("h", "CLÁUSULA 5ª – DA MULTA"),
    ("c", "A rescisão antecipada imotivada sujeita a parte infratora a multa equivalente a 3 mensalidades."),
    ("c", "Fica eleito o foro da Comarca de Campinas – SP.<br/>Campinas, 25 de novembro de 2026."),
]

ESCANEADO = """PODER JUDICIÁRIO
TRIBUNAL DE JUSTIÇA DO ESTADO DE SÃO PAULO
Processo nº 1023344-10.2026.8.26.0224
Classe: Procedimento do Juizado Especial Cível
Requerente: CARLOS MENDES
Requerida: OPERADORA CONECTA S.A.

SENTENÇA

Vistos. Dispensado o relatório (art. 38 da Lei 9.099/95).
O requerente alega cobrança de serviço não contratado
na fatura de telefonia. A requerida não comprovou a
contratação. Ante o exposto, JULGO PROCEDENTE o pedido
para declarar inexigível o débito de R$ 389,90 e
condenar a requerida a restituir em dobro o valor pago
e a pagar indenização por danos morais de R$ 3.000,00.
Sem custas e honorários nesta instância.

Guarulhos, 05 de novembro de 2026.
Juiz de Direito (assinado digitalmente)

""" + AVISO


def _fonte(tam: int):
    for f in ("/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf", "/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf"):
        if Path(f).exists():
            return ImageFont.truetype(f, tam)
    return ImageFont.load_default()


def pdf_imagem(nome: str, texto: str, ruido: bool = False) -> None:
    """Simula um scan: texto vira imagem (sem camada de texto)."""
    img = Image.new("L", (1654, 2339), 248)  # A4 a 200 dpi
    d = ImageDraw.Draw(img)
    f = _fonte(34)
    y = 160
    for linha in texto.splitlines():
        d.text((150, y), linha, fill=25, font=f)
        y += 52
    img = img.rotate(0.6, fillcolor=248)
    if ruido:  # foto tremida de celular: ilegível de propósito
        img = img.resize((240, 340)).filter(ImageFilter.GaussianBlur(3)).resize((1654, 2339))
        px = img.load()
        rnd = random.Random(7)
        for _ in range(250_000):
            px[rnd.randrange(1654), rnd.randrange(2339)] = rnd.randrange(60, 200)
    buf = io.BytesIO()
    img.convert("RGB").save(buf, "PDF", resolution=200)
    (OUT / nome).write_bytes(buf.getvalue())


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    pdf_digital("1_peticao_inicial_civel.pdf", PETICAO)
    pdf_digital("2_reclamacao_trabalhista.pdf", TRABALHISTA)
    pdf_digital("3_contrato_prestacao_servicos.pdf", CONTRATO)
    pdf_imagem("4_sentenca_escaneada.pdf", ESCANEADO)
    pdf_imagem("5_foto_ilegivel_celular.pdf", ESCANEADO, ruido=True)
    for p in sorted(OUT.glob("*.pdf")):
        print(f"{p.name:40s} {p.stat().st_size // 1024:5d} KB")


if __name__ == "__main__":
    main()
