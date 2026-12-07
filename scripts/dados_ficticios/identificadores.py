"""Geradores de identificadores brasileiros FICTÍCIOS, porém com formato válido.

Por que "válidos"? Porque o detector de dados pessoais (Fase 2) vai checar
os dígitos verificadores. Se gerássemos números aleatórios, ele os ignoraria
e o teste não serviria para nada.

Nenhum número aqui pertence a uma pessoa real de propósito: todos saem de um
gerador aleatório com semente fixa (sempre os mesmos números a cada execução).
"""

from __future__ import annotations

import random


def _dv_cpf(digitos: list[int]) -> int:
    """Calcula um dígito verificador de CPF (regra do módulo 11)."""
    peso_inicial = len(digitos) + 1
    soma = sum(d * p for d, p in zip(digitos, range(peso_inicial, 1, -1), strict=True))
    resto = soma % 11
    return 0 if resto < 2 else 11 - resto


def gerar_cpf(rng: random.Random) -> str:
    """Gera um CPF fictício com dígitos verificadores corretos (ex.: 123.456.789-09)."""
    base = [rng.randint(0, 9) for _ in range(9)]
    base.append(_dv_cpf(base))
    base.append(_dv_cpf(base))
    s = "".join(map(str, base))
    return f"{s[:3]}.{s[3:6]}.{s[6:9]}-{s[9:]}"


def _dv_cnpj(digitos: list[int]) -> int:
    """Calcula um dígito verificador de CNPJ."""
    pesos = [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2][-len(digitos) :]
    resto = sum(d * p for d, p in zip(digitos, pesos, strict=True)) % 11
    return 0 if resto < 2 else 11 - resto


def gerar_cnpj(rng: random.Random) -> str:
    """Gera um CNPJ fictício com dígitos verificadores corretos."""
    base = [rng.randint(0, 9) for _ in range(8)] + [0, 0, 0, 1]
    base.append(_dv_cnpj(base))
    base.append(_dv_cnpj(base))
    s = "".join(map(str, base))
    return f"{s[:2]}.{s[2:5]}.{s[5:8]}/{s[8:12]}-{s[12:]}"


def gerar_rg(rng: random.Random) -> str:
    """Gera um RG fictício no formato paulista (sem validação oficial nacional)."""
    n = "".join(str(rng.randint(0, 9)) for _ in range(8))
    return f"{n[:2]}.{n[2:5]}.{n[5:]}-{rng.randint(0, 9)}"


def gerar_telefone(rng: random.Random, ddd: str = "11") -> str:
    """Gera um celular fictício no formato (11) 9XXXX-XXXX."""
    n = "".join(str(rng.randint(0, 9)) for _ in range(8))
    return f"({ddd}) 9{n[:4]}-{n[4:]}"


def gerar_numero_cnj(
    rng: random.Random, ano: int, segmento: int, tribunal: str, origem: str
) -> str:
    """Gera um número de processo no padrão CNJ (Resolução 65/2008).

    Formato: NNNNNNN-DD.AAAA.J.TR.OOOO
    - NNNNNNN: sequencial; DD: dígito verificador (módulo 97);
    - AAAA: ano; J: segmento (8 = Estadual, 5 = Trabalho, 4 = Federal);
    - TR: tribunal; OOOO: vara/unidade de origem.
    """
    seq = f"{rng.randint(0, 9_999_999):07d}"
    numero_sem_dv = int(f"{seq}{ano}{segmento}{tribunal}{origem}00")
    dv = 98 - (numero_sem_dv % 97)
    return f"{seq}-{dv:02d}.{ano}.{segmento}.{tribunal}.{origem}"
