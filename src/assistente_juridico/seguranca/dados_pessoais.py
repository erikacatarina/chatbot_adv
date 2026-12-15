"""Detector de dados pessoais por regex (ADR-09).

Encontra oito tipos de identificador. CPF, CNPJ e número de processo só contam se o dígito
verificador fechar; o RG só conta com a palavra "RG" antes do número. Nomes de pessoas ficam
para outro arquivo.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass
from typing import Literal

from assistente_juridico.seguranca.digitos import cnj_valido, cnpj_valido, cpf_valido

TipoDado = Literal["CPF", "CNPJ", "RG", "EMAIL", "TELEFONE", "CEP", "CNJ", "OAB", "NOME"]


@dataclass(frozen=True)
class Achado:
    """Um dado pessoal encontrado: o tipo, onde começa e termina no texto, e o trecho."""

    tipo: TipoDado
    inicio: int
    fim: int
    trecho: str


@dataclass(frozen=True)
class Regra:
    """Como encontrar um tipo de dado: o padrão (regex) e, se houver, a validação extra."""

    tipo: TipoDado
    padrao: re.Pattern[str]
    validar: Callable[[str], bool] | None = None


REGRAS = [
    # Número de processo: 0000000-00.0000.0.00.0000
    Regra("CNJ", re.compile(r"\b\d{7}-\d{2}\.\d{4}\.\d\.\d{2}\.\d{4}\b"), cnj_valido),
    # CNPJ, com ou sem pontuação; desde 2026 as 12 primeiras posições podem ter letras
    Regra(
        "CNPJ",
        re.compile(r"\b[0-9A-Z]{2}\.?[0-9A-Z]{3}\.?[0-9A-Z]{3}/?[0-9A-Z]{4}-?\d{2}\b"),
        cnpj_valido,
    ),
    # CPF, com ou sem pontuação: 000.000.000-00 ou 00000000000
    Regra("CPF", re.compile(r"\b\d{3}\.?\d{3}\.?\d{3}-?\d{2}\b"), cpf_valido),
    # RG: só o número que vem depois da palavra "RG" (o OCR às vezes põe espaços no meio)
    Regra(
        "RG",
        re.compile(
            r"\bRG\s*(?:n[º°o]\.?\s*)?:?\s*(?P<dado>\d{1,2}\.?\s?\d{3}\.?\s?\d{3}-?\s?[\dX])"
        ),
    ),
    Regra("EMAIL", re.compile(r"\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b")),
    # Telefone: (11) 98765-4321, 11 3456-7890, +55 11 98765-4321
    Regra("TELEFONE", re.compile(r"(?<!\d)(?:\+55\s?)?\(?\d{2}\)?\s?9?\d{4}-\d{4}(?!\d)")),
    Regra("CEP", re.compile(r"\b\d{5}-\d{3}\b")),
    # Inscrição na OAB: OAB/SP 402.118 ou OAB/SP 512.340-E (estagiário)
    Regra(
        "OAB", re.compile(r"\bOAB/?\s?[A-Z]{2}\s?(?:n[º°]\s?)?\d{1,3}(?:\.?\d{3})*(?:-[A-Z])?\b")
    ),
]


def _sem_sobreposicao(achados: list[Achado]) -> list[Achado]:
    """Se dois achados disputam o mesmo trecho, fica o mais longo."""
    ordenados = sorted(achados, key=lambda a: (a.inicio, -(a.fim - a.inicio)))
    resultado: list[Achado] = []
    for achado in ordenados:
        if not resultado or achado.inicio >= resultado[-1].fim:
            resultado.append(achado)
    return resultado


def detectar(texto: str) -> list[Achado]:
    """Encontra os identificadores pessoais do texto, na ordem em que aparecem."""
    achados: list[Achado] = []
    for regra in REGRAS:
        for encontrado in regra.padrao.finditer(texto):
            grupo = "dado" if "dado" in regra.padrao.groupindex else 0
            trecho = encontrado.group(grupo)
            if regra.validar is None or regra.validar(trecho):
                inicio, fim = encontrado.span(grupo)
                achados.append(Achado(regra.tipo, inicio, fim, trecho))
    return _sem_sobreposicao(achados)
