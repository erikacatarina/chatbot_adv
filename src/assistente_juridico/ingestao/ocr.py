"""OCR de páginas escaneadas com o Tesseract.

O OCR é opcional: se o Tesseract não estiver instalado, nada quebra.
As páginas escaneadas ficam como "sem_texto" e são processadas numa
próxima execução, depois da instalação.
"""

from __future__ import annotations

import os
import shutil
from functools import cache
from pathlib import Path

import pytesseract
from pypdf import PageObject

IDIOMA = "por"

CAMINHO_PADRAO_WINDOWS = Path(r"C:\Program Files\Tesseract-OCR\tesseract.exe")


def _encontrar_tesseract() -> str | None:
    """Procura o programa: variável TESSERACT_CMD, depois o PATH, depois a pasta padrão."""
    configurado = os.environ.get("TESSERACT_CMD")
    if configurado:
        return configurado
    no_path = shutil.which("tesseract")
    if no_path:
        return no_path
    if CAMINHO_PADRAO_WINDOWS.exists():
        return str(CAMINHO_PADRAO_WINDOWS)
    return None


@cache
def tesseract_disponivel() -> bool:
    """Diz se o Tesseract está instalado e tem o modelo de português.

    O @cache guarda a resposta: a procura é feita uma vez só, e não a cada página.
    """
    caminho = _encontrar_tesseract()
    if caminho is None:
        return False
    pytesseract.pytesseract.tesseract_cmd = caminho
    try:
        return IDIOMA in pytesseract.get_languages(config="")
    except pytesseract.TesseractNotFoundError:
        return False


def ocr_da_pagina(pagina: PageObject) -> str:
    """Lê o texto das imagens de uma página de PDF escaneada."""
    textos = [pytesseract.image_to_string(imagem.image, lang=IDIOMA) for imagem in pagina.images]
    return "\n".join(textos)
