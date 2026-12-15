"""Pseudonimização reversível de dados pessoais (ADR-09).

Antes de um texto sair do ambiente (por exemplo, para um LLM externo), cada dado pessoal vira
um marcador, como [CPF_1]. A tabela que liga o marcador ao dado real fica só na memória do
objeto: não vai para o LLM, não é gravada em disco e some quando o objeto deixa de existir.
"""

import re
from collections import Counter
from collections.abc import Iterable
from typing import get_args

from assistente_juridico.seguranca.dados_pessoais import TipoDado, detectar

TODOS_OS_TIPOS: frozenset[TipoDado] = frozenset(get_args(TipoDado))
MARCADOR = re.compile(r"\[[A-Z]+_\d+\]")


def _chave(tipo: TipoDado, trecho: str) -> tuple[TipoDado, str]:
    """Identifica o dado, e não o jeito de escrever: com ou sem pontuação é o mesmo CPF."""
    if tipo in ("EMAIL", "NOME"):
        return tipo, " ".join(trecho.split()).upper()
    return tipo, "".join(c for c in trecho if c.isalnum()).upper()


class Pseudonimizador:
    """Troca dados pessoais por marcadores e desfaz a troca. Use um objeto por envio ao LLM."""

    def __init__(self, tipos: Iterable[TipoDado] = TODOS_OS_TIPOS) -> None:
        self._tipos = frozenset(tipos)
        if not self._tipos:
            raise ValueError("nenhum tipo para pseudonimizar: o texto sairia todo em claro")
        if not self._tipos <= TODOS_OS_TIPOS:
            raise ValueError(f"tipos desconhecidos: {sorted(self._tipos - TODOS_OS_TIPOS)}")
        self._marcadores: dict[tuple[TipoDado, str], str] = {}
        self._dados: dict[str, str] = {}
        self._contagem: Counter[TipoDado] = Counter()

    def pseudonimizar(self, texto: str) -> str:
        """Devolve o texto com cada dado pessoal trocado pelo seu marcador."""
        partes: list[str] = []
        posicao = 0
        for achado in detectar(texto):
            if achado.tipo in self._tipos:
                partes.append(texto[posicao : achado.inicio])
                partes.append(self._marcador(achado.tipo, achado.trecho))
                posicao = achado.fim
        partes.append(texto[posicao:])
        return "".join(partes)

    def reidentificar(self, texto: str) -> str:
        """Devolve o texto com cada marcador conhecido trocado de volta pelo dado real."""
        return MARCADOR.sub(self._dado_do_marcador, texto)

    def _marcador(self, tipo: TipoDado, trecho: str) -> str:
        chave = _chave(tipo, trecho)
        if chave not in self._marcadores:
            self._contagem[tipo] += 1
            marcador = f"[{tipo}_{self._contagem[tipo]}]"
            self._marcadores[chave] = marcador
            self._dados[marcador] = trecho
        return self._marcadores[chave]

    def _dado_do_marcador(self, encontrado: re.Match[str]) -> str:
        marcador = encontrado.group(0)
        return self._dados.get(marcador, marcador)
