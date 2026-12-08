"""Testes dos leitores de TXT, DOCX e PDF (tarefa 1 da Fase 2), com os documentos fictícios."""

import csv
from pathlib import Path

import pytest

from assistente_juridico.ingestao import leitores
from assistente_juridico.ingestao.leitores import FormatoNaoSuportadoError, ler_documento
from assistente_juridico.ingestao.ocr import tesseract_disponivel

PASTA = Path("data/sample")


def _manifesto() -> list[dict[str, str]]:
    with (PASTA / "manifesto.csv").open(encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def test_txt_vira_uma_pagina_com_o_texto_inteiro() -> None:
    paginas = ler_documento(PASTA / "documentos/D004_P001_nota_estrategia_recurso.txt")
    assert len(paginas) == 1
    assert paginas[0].numero == 1
    assert paginas[0].metodo == "texto"
    assert "NOTA INTERNA" in paginas[0].texto


def test_docx_le_o_corpo_e_deixa_o_cabecalho_do_word_de_fora() -> None:
    paginas = ler_documento(PASTA / "documentos/D007_P002_contestacao_rota_sul.docx")
    assert len(paginas) == 1
    assert "Transportadora Rota Sul" in paginas[0].texto
    assert "Documento de uso interno" not in paginas[0].texto


def test_pdf_com_texto_devolve_uma_pagina_por_pagina_do_arquivo() -> None:
    paginas = ler_documento(PASTA / "documentos/D001_P001_peticao_inicial_rescisao_forno.pdf")
    assert len(paginas) >= 1
    assert [p.numero for p in paginas] == list(range(1, len(paginas) + 1))
    assert all(p.metodo == "texto" for p in paginas)


def test_pdf_escaneado_sem_tesseract_fica_sem_texto(monkeypatch: pytest.MonkeyPatch) -> None:
    # Simula um computador sem o Tesseract, para este teste valer em qualquer máquina.
    monkeypatch.setattr(leitores, "tesseract_disponivel", lambda: False)
    paginas = ler_documento(PASTA / "documentos/D003_P001_sentenca_procedente.pdf")
    assert paginas
    assert all(p.metodo == "sem_texto" and p.texto.strip() == "" for p in paginas)


def test_formato_desconhecido_gera_erro_claro(tmp_path: Path) -> None:
    planilha = tmp_path / "custas.xlsx"
    planilha.write_bytes(b"")
    with pytest.raises(FormatoNaoSuportadoError, match="xlsx"):
        ler_documento(planilha)


@pytest.mark.parametrize("linha", _manifesto(), ids=lambda linha: linha["id"])
def test_todos_os_documentos_ficticios_sao_lidos(linha: dict[str, str]) -> None:
    paginas = ler_documento(PASTA / linha["arquivo"])
    assert paginas, "todo documento tem pelo menos uma página"
    if linha["formato"] == "pdf_escaneado":
        esperado = "ocr" if tesseract_disponivel() else "sem_texto"
        assert all(p.metodo == esperado for p in paginas)
    else:
        assert all(p.metodo == "texto" and p.texto.strip() for p in paginas)
