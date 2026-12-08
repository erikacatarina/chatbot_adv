"""Tipos compartilhados da ingestão: a página extraída e o contrato que todo leitor segue."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Literal, Protocol

# Como o texto de uma página foi obtido:
# - "texto": o arquivo já tinha texto (PDF digital, DOCX, TXT);
# - "ocr": o texto foi lido da imagem da página;
# - "sem_texto": a página só tem imagem e ainda não passou pelo OCR.
MetodoExtracao = Literal["texto", "ocr", "sem_texto"]


@dataclass(frozen=True)
class Pagina:
    """Uma página extraída de um documento, ainda sem limpeza."""

    numero: int  # começa em 1, como o advogado conta as páginas
    texto: str
    metodo: MetodoExtracao


class Leitor(Protocol):
    """Contrato dos leitores: recebe o caminho de um arquivo e devolve as páginas dele."""

    def ler(self, caminho: Path) -> list[Pagina]: ...
