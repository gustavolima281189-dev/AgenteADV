"""Extração de texto de PDF.

Estratégia: PDFs digitais já trazem texto embutido, então lemos direto (rápido,
sem erro de OCR). Só as páginas sem texto (escaneadas) passam pelo Tesseract.
"""
from __future__ import annotations

import io
import logging
from dataclasses import dataclass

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
    for i, page in enumerate(reader.pages):
        try:
            nativo = (page.extract_text() or "").strip()
        except Exception:  # noqa: BLE001 — páginas malformadas caem no OCR
            nativo = ""
        if len(nativo) >= settings.min_chars_texto_nativo:
            textos.append(nativo)
            continue
        paginas_ocr += 1
        textos.append(_ocr_pagina(pdf_bytes, i + 1))

    texto = "\n\n".join(t for t in textos if t.strip())
    logger.info("Extração: %d páginas, %d via OCR", total, paginas_ocr)
    return Extracao(texto=texto, paginas=total, paginas_ocr=paginas_ocr)


def _ocr_pagina(pdf_bytes: bytes, numero: int) -> str:
    # imports pesados só quando realmente há página escaneada
    import pytesseract
    from pdf2image import convert_from_bytes

    imagens = convert_from_bytes(
        pdf_bytes, dpi=settings.ocr_dpi, fmt="png", first_page=numero, last_page=numero
    )
    if not imagens:
        return ""
    return pytesseract.image_to_string(_preprocess(imagens[0]), lang="por", config=_TESSERACT_CONFIG)


def _preprocess(pil_image):
    import cv2
    import numpy as np
    from PIL import Image

    arr = np.array(pil_image.convert("RGB"))
    gray = cv2.cvtColor(arr, cv2.COLOR_RGB2GRAY)
    denoised = cv2.fastNlMeansDenoising(gray, h=10)
    _, binary = cv2.threshold(denoised, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    return Image.fromarray(binary)
