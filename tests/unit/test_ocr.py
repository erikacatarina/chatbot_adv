"""Testes do OCR (tarefa 2 da Fase 2). São pulados se o Tesseract não estiver instalado."""

from pathlib import Path

import pytest

from assistente_juridico.ingestao.leitores import ler_documento
from assistente_juridico.ingestao.ocr import tesseract_disponivel

pytestmark = pytest.mark.skipif(
    not tesseract_disponivel(), reason="Tesseract com português não instalado (ADR-0008)"
)

PASTA = Path("data/sample/documentos")


def _texto_lido(nome_arquivo: str) -> str:
    paginas = ler_documento(PASTA / nome_arquivo)
    assert all(p.metodo == "ocr" for p in paginas)
    # Junta tudo numa linha só: o OCR pode quebrar as linhas em lugares diferentes.
    return " ".join(" ".join(p.texto for p in paginas).split())


def test_ocr_le_a_sentenca_escaneada() -> None:
    texto = _texto_lido("D003_P001_sentenca_procedente.pdf")
    assert "SENTENÇA" in texto
    assert "Fornos Industriais Brasa Forte" in texto


def test_ocr_le_a_procuracao_escaneada() -> None:
    texto = _texto_lido("D018_P006_procuracao_maria_fontes.pdf")
    assert "PROCURAÇÃO" in texto
    assert "Maria Aparecida Fontes" in texto
    assert "Santa Catarina Advogados Associados" in texto
