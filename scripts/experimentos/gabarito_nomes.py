"""Gabarito do experimento de nomes de pessoas.

A resposta certa vem do catálogo do escritório fictício: sabe-se quem é pessoa porque fomos nós
que escrevemos os documentos. Além dos 30 documentos, há frases difíceis escritas à mão, com
casos que o acervo não tem.
"""

import csv
import re
from dataclasses import dataclass
from pathlib import Path

from assistente_juridico.ingestao.leitores import ler_documento
from assistente_juridico.ingestao.limpeza import limpar_paginas
from scripts.dados_ficticios.catalogo import montar_catalogo

PASTA = Path("data/sample")

Trecho = tuple[int, int]  # (início, fim) no texto, como no Achado


@dataclass(frozen=True)
class Exemplo:
    """Um texto e as posições dos nomes de pessoa que estão nele: a resposta certa."""

    origem: str
    texto: str
    nomes: list[Trecho]


_catalogo = montar_catalogo()

# Quem está no banco de dados (usuários e clientes pessoa física): a "lista do cadastro".
CADASTRO = [a["nome"] for a in _catalogo["advogados"].values()] + [
    c.nome for c in _catalogo["clientes"].values() if c.tipo == "PF"
]

# Quem aparece nos documentos, mas não está no banco: parte contrária, testemunha e perito.
TERCEIROS = [
    _catalogo["terceiros"][papel]["nome"].removeprefix("Eng. ")
    for papel in ("motorista", "conferente", "perito")
]

# Cada frase testa uma dificuldade que o acervo não tem: (frase, nomes que estão nela).
CASOS_DIFICEIS = [
    # nome em maiúsculas, de quem não está no cadastro
    ("RECLAMANTE: JOSÉ RICARDO TAVARES, brasileiro, motorista.", ["José Ricardo Tavares"]),
    # nome em maiúsculas, de quem está no cadastro
    ("OUTORGANTE: MARIA APARECIDA FONTES, professora.", ["Maria Aparecida Fontes"]),
    # "Santa Catarina" como pessoa, como escritório e como estado
    (
        "A Dra. Érika Santa Catarina, sócia do escritório Santa Catarina Advogados Associados, "
        "viajou a Florianópolis, em Santa Catarina.",
        ["Érika Santa Catarina"],
    ),
    # escritório com sobrenomes no nome: é organização, não pessoa
    ("Contrarrazões apresentadas pelo escritório Mendes Prado Advocacia.", []),
    # título antes do nome
    (
        "O perito Eng. Marcos Vinícius Albuquerque concluiu pela falha de projeto.",
        ["Marcos Vinícius Albuquerque"],
    ),
    # quebra de linha do OCR no meio do nome
    ("Outorgante: Maria Aparecida\nFontes, CPF 794.026.542-32.", ["Maria Aparecida Fontes"]),
    # dois nomes longos, com "dos" e "Neto"
    (
        "Compareceram Antônio Carlos Ribeiro Neto e Ana Paula dos Santos Lima.",
        ["Antônio Carlos Ribeiro Neto", "Ana Paula dos Santos Lima"],
    ),
    # só o sobrenome
    ("O Sr. Tavares não compareceu à audiência.", ["Tavares"]),
    # siglas jurídicas
    ("Nos termos do art. 85, § 2º, do CPC, e da LGPD, condeno a ré.", []),
    # papéis processuais com inicial maiúscula
    ("Presentes o Reclamante, a Reclamada e seus advogados.", []),
    # cargo antes do nome; "Prado" também está no nome do escritório acima
    ("Juíza de Direito: Helena Vasconcelos Prado", ["Helena Vasconcelos Prado"]),
    # apóstrofo no sobrenome, seguido de uma cidade
    ("Testemunha: Ana Paula D'Ávila Rocha, residente em Campinas.", ["Ana Paula D'Ávila Rocha"]),
]


def mencoes(texto: str, nomes: list[str]) -> list[Trecho]:
    """Onde cada nome aparece, sem ligar para maiúsculas e aceitando quebra de linha no meio."""
    trechos: list[Trecho] = []
    for nome in nomes:
        padrao = re.compile(r"\s+".join(re.escape(p) for p in nome.split()), re.IGNORECASE)
        trechos += [encontrado.span() for encontrado in padrao.finditer(texto)]
    return sorted(trechos)


def acervo() -> list[Exemplo]:
    """Os 30 documentos, com os nomes do catálogo marcados onde aparecem."""
    with (PASTA / "manifesto.csv").open(encoding="utf-8-sig") as f:
        linhas = list(csv.DictReader(f))
    exemplos = []
    for linha in linhas:
        paginas = limpar_paginas(ler_documento(PASTA / linha["arquivo"]))
        texto = "\n".join(p.texto for p in paginas)
        exemplos.append(Exemplo(linha["id"], texto, mencoes(texto, CADASTRO + TERCEIROS)))
    return exemplos


def casos_dificeis() -> list[Exemplo]:
    """As frases difíceis, numeradas a partir de 1."""
    return [
        Exemplo(f"difícil {n}", frase, mencoes(frase, nomes))
        for n, (frase, nomes) in enumerate(CASOS_DIFICEIS, start=1)
    ]
