"""Extração de texto de PDF.

Estratégia: PDFs digitais já trazem texto embutido, então lemos direto (rápido,
sem erro de OCR). Só as páginas sem texto (escaneadas) passam pelo Tesseract.
"""
from __future__ import annotations

import io
import logging
from dataclasses import dataclass
from typing import Optional

from pypdf import PdfReader
from pypdf.errors import PdfReadError

from app.config import settings

logger = logging.getLogger(__name__)

_TESSERACT_CONFIG = "--psm 6 --oem 3"


class PdfInvalido(ValueError):
    pass


class PdfGrandeDemais(ValueError):
    pass


@dataclass
class Extracao:
    texto: str
    paginas: int
    paginas_ocr: int
    confianca_ocr: Optional[float] = None  # média 0–100 das páginas com OCR

    @property
    def ilegivel(self) -> bool:
        """Sem texto útil, ou só OCR de baixa confiança (foto tremida, scan ruim).
        Nesses casos a IA receberia lixo: o documento vai direto para revisão."""
        if len(self.texto.strip()) < 30:
            return True
        return (
            self.paginas_ocr == self.paginas
            and self.confianca_ocr is not None
            and self.confianca_ocr < settings.ocr_confianca_minima
        )

    @property
    def metodo(self) -> str:
        if self.paginas_ocr == 0:
            return "texto_nativo"
        if self.paginas_ocr == self.paginas:
            return "ocr"
        return "misto"


def extrair_texto(pdf_bytes: bytes) -> Extracao:
    try:
        reader = PdfReader(io.BytesIO(pdf_bytes))
        if reader.is_encrypted:
            try:
                reader.decrypt("")
            except Exception as exc:  # noqa: BLE001
                raise PdfInvalido("PDF protegido por senha.") from exc
        total = len(reader.pages)
    except PdfInvalido:
        raise
    except (PdfReadError, ValueError, OSError) as exc:
        raise PdfInvalido("Arquivo não é um PDF válido ou está corrompido.") from exc

    if total == 0:
        raise PdfInvalido("PDF sem páginas.")
    if total > settings.max_pages:
        raise PdfGrandeDemais(
            f"PDF com {total} páginas. O limite é {settings.max_pages} páginas por peça."
        )

    textos: list[str] = []
    paginas_ocr = 0
    confiancas: list[float] = []
    for i, page in enumerate(reader.pages):
        try:
            nativo = (page.extract_text() or "").strip()
        except Exception:  # noqa: BLE001 — páginas malformadas caem no OCR
            nativo = ""
        if len(nativo) >= settings.min_chars_texto_nativo:
            textos.append(nativo)
            continue
        paginas_ocr += 1
        texto_ocr, conf = _ocr_pagina(pdf_bytes, i + 1)
        textos.append(texto_ocr)
        if conf is not None:
            confiancas.append(conf)

    texto = "\n\n".join(t for t in textos if t.strip())
    media = round(sum(confiancas) / len(confiancas), 1) if confiancas else None
    logger.info("Extração: %d páginas, %d via OCR, confiança %s", total, paginas_ocr, media)
    return Extracao(texto=texto, paginas=total, paginas_ocr=paginas_ocr, confianca_ocr=media)


def _ocr_pagina(pdf_bytes: bytes, numero: int) -> tuple[str, Optional[float]]:
    """Retorna (texto, confiança média 0–100 das palavras). Uma única passada do Tesseract."""
    # imports pesados só quando realmente há página escaneada
    import pytesseract
    from pdf2image import convert_from_bytes

    imagens = convert_from_bytes(
        pdf_bytes, dpi=settings.ocr_dpi, fmt="png", first_page=numero, last_page=numero
    )
    if not imagens:
        return "", None
    dados = pytesseract.image_to_data(
        _preprocess(imagens[0]), lang="por", config=_TESSERACT_CONFIG, output_type=pytesseract.Output.DICT
    )
    return montar_texto_ocr(dados)


def montar_texto_ocr(dados: dict) -> tuple[str, Optional[float]]:
    linhas: dict[tuple[int, int, int], list[str]] = {}
    confs: list[float] = []
    for i, palavra in enumerate(dados.get("text", [])):
        palavra = (palavra or "").strip()
        try:
            conf = float(dados["conf"][i])
        except (TypeError, ValueError):
            conf = -1.0
        if not palavra or conf < 0:
            continue
        confs.append(conf)
        chave = (dados["block_num"][i], dados["par_num"][i], dados["line_num"][i])
        linhas.setdefault(chave, []).append(palavra)
    texto = "\n".join(" ".join(p) for _, p in sorted(linhas.items()))
    return texto, (sum(confs) / len(confs) if confs else None)


def _preprocess(pil_image):
    import cv2
    import numpy as np
    from PIL import Image

    arr = np.array(pil_image.convert("RGB"))
    gray = cv2.cvtColor(arr, cv2.COLOR_RGB2GRAY)
    denoised = cv2.fastNlMeansDenoising(gray, h=10)
    _, binary = cv2.threshold(denoised, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    return Image.fromarray(binary)
