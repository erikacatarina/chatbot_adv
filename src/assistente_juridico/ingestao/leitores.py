"""Leitores de TXT, DOCX e PDF: cada um transforma um arquivo em uma lista de páginas."""

from __future__ import annotations

from pathlib import Path

from docx import Document
from pypdf import PdfReader

from assistente_juridico.ingestao.ocr import ocr_da_pagina, tesseract_disponivel
from assistente_juridico.ingestao.tipos import Leitor, Pagina


class FormatoNaoSuportadoError(ValueError):
    """O arquivo tem uma extensão que nenhum leitor sabe abrir."""


class LeitorTxt:
    """TXT não tem páginas: o arquivo inteiro vira a página 1."""

    def ler(self, caminho: Path) -> list[Pagina]:
        # "utf-8-sig" lê UTF-8 normal e também ignora o BOM que alguns editores do Windows gravam.
        texto = caminho.read_text(encoding="utf-8-sig")
        return [Pagina(numero=1, texto=texto, metodo="texto")]


class LeitorDocx:
    """DOCX não tem páginas fixas: elas dependem de fonte, margens e impressora.

    Os parágrafos do corpo viram a página 1, separados por uma linha em branco. O cabeçalho e o
    rodapé do Word ficam de fora, porque são guardados em partes separadas do arquivo.
    """

    def ler(self, caminho: Path) -> list[Pagina]:
        documento = Document(str(caminho))
        paragrafos = [p.text for p in documento.paragraphs if p.text.strip()]
        return [Pagina(numero=1, texto="\n\n".join(paragrafos), metodo="texto")]


class LeitorPdf:
    """Lê o texto de cada página. Página sem texto é escaneada: vai para o OCR, se houver."""

    def ler(self, caminho: Path) -> list[Pagina]:
        paginas: list[Pagina] = []
        for numero, pagina in enumerate(PdfReader(caminho).pages, start=1):
            texto = pagina.extract_text() or ""
            if texto.strip():
                paginas.append(Pagina(numero=numero, texto=texto, metodo="texto"))
            elif tesseract_disponivel():
                paginas.append(Pagina(numero=numero, texto=ocr_da_pagina(pagina), metodo="ocr"))
            else:
                paginas.append(Pagina(numero=numero, texto="", metodo="sem_texto"))
        return paginas


# Qual leitor atende cada extensão de arquivo.
LEITORES: dict[str, Leitor] = {
    ".txt": LeitorTxt(),
    ".docx": LeitorDocx(),
    ".pdf": LeitorPdf(),
}


def ler_documento(caminho: Path) -> list[Pagina]:
    """Escolhe o leitor pela extensão do arquivo e devolve as páginas."""
    extensao = caminho.suffix.lower()
    leitor = LEITORES.get(extensao)
    if leitor is None:
        raise FormatoNaoSuportadoError(f"Formato não suportado: '{extensao}' ({caminho.name})")
    return leitor.ler(caminho)
