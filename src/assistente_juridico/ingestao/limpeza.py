"""Limpeza do texto extraído.

Tira do texto o que não é conteúdo do documento e atrapalharia a busca:
1. a numeração de página ("Página 2 de 5");
2. os cabeçalhos e rodapés que se repetem nas páginas;
3. as palavras quebradas com hífen no fim da linha ("provi-" + "sório" vira "provisório").
"""

from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import replace

from assistente_juridico.ingestao.tipos import Pagina

RE_NUMERO_DE_PAGINA = re.compile(r"^p[áa]g(?:ina|\.)?\s*\d+(?:\s*(?:de|/)\s*\d+)?$", re.IGNORECASE)

RE_HIFEN_NO_FIM_DA_LINHA = re.compile(r"([A-Za-zÀ-ÿ]+)-\n([A-Za-zÀ-ÿ]+)")

LINHAS_POR_BORDA = 2


def _normalizar(linha: str) -> str:
    """Versão da linha usada só para comparar: espaços simplificados e tudo em minúsculas."""
    return " ".join(linha.split()).casefold()


def linhas_repetidas(paginas: list[Pagina]) -> frozenset[str]:
    """Linhas que aparecem no topo ou no pé de pelo menos metade das páginas (e de 2 ou mais).

    Com uma página só não há repetição para detectar: o cabeçalho dela fica no texto.
    """
    if len(paginas) < 2:
        return frozenset()
    contagem: Counter[str] = Counter()
    for pagina in paginas:
        linhas = [_normalizar(linha) for linha in pagina.texto.splitlines() if linha.strip()]
        bordas = linhas[:LINHAS_POR_BORDA] + linhas[-LINHAS_POR_BORDA:]
        contagem.update(set(bordas))  # set: cada página conta uma vez só
    minimo = max(2, math.ceil(len(paginas) / 2))
    return frozenset(linha for linha, vezes in contagem.items() if vezes >= minimo)


def _juntar_se_minuscula(achado: re.Match[str]) -> str:
    """Junta as duas partes se a segunda começa com minúscula; senão, devolve tudo como estava."""
    inicio, continuacao = achado.group(1), achado.group(2)
    if continuacao[0].islower():
        return inicio + continuacao
    return achado.group(0)  # "São Paulo-\nSP": maiúscula, então o hífen é de verdade


def juntar_palavras_hifenizadas(texto: str) -> str:
    """Desfaz as quebras de palavra com hífen no fim da linha."""
    return RE_HIFEN_NO_FIM_DA_LINHA.sub(_juntar_se_minuscula, texto)


def limpar_texto(texto: str, repetidas: frozenset[str] = frozenset()) -> str:
    """Limpa o texto de uma página: numeração, linhas repetidas, hifenização e espaços."""
    linhas: list[str] = []
    # "\u00a0" é o espaço inseparável, comum em textos vindos do Word e de PDFs.
    for linha in texto.replace("\u00a0", " ").splitlines():
        eh_numero_de_pagina = RE_NUMERO_DE_PAGINA.search(linha.strip()) is not None
        eh_repetida = _normalizar(linha) in repetidas
        if not (eh_numero_de_pagina or eh_repetida):
            linhas.append(linha.rstrip())
    limpo = juntar_palavras_hifenizadas("\n".join(linhas))
    limpo = re.sub(r"\n{3,}", "\n\n", limpo)  # no máximo uma linha em branco seguida
    return limpo.strip()


def limpar_paginas(paginas: list[Pagina]) -> list[Pagina]:
    """Limpa todas as páginas de um documento. O número e o método de cada página não mudam."""
    repetidas = linhas_repetidas(paginas)
    return [replace(pagina, texto=limpar_texto(pagina.texto, repetidas)) for pagina in paginas]
