"""Dígitos verificadores de CPF, CNPJ e número de processo no padrão CNJ.

O dígito verificador (DV) é calculado a partir dos outros dígitos do número. Para o detector de
dados pessoais, ele separa um CPF de verdade de um número qualquer que só tem o mesmo formato.
"""

from __future__ import annotations

DIGITOS = "0123456789"
LETRAS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"


def _dv_modulo_11(valores: list[int], pesos: list[int]) -> int:
    """Regra do módulo 11 (CPF e CNPJ): resto 0 ou 1 vira DV 0; senão, DV = 11 - resto."""
    resto = sum(valor * peso for valor, peso in zip(valores, pesos, strict=True)) % 11
    return 0 if resto < 2 else 11 - resto


def cpf_valido(cpf: str) -> bool:
    """Confere os dois dígitos verificadores de um CPF, com ou sem pontuação."""
    numeros = [int(c) for c in cpf if c in DIGITOS]
    if len(numeros) != 11 or len(set(numeros)) == 1:
        return False  # "111.111.111-11" fecha a conta, mas não é um CPF de verdade
    dv1 = _dv_modulo_11(numeros[:9], [10, 9, 8, 7, 6, 5, 4, 3, 2])
    dv2 = _dv_modulo_11(numeros[:10], [11, 10, 9, 8, 7, 6, 5, 4, 3, 2])
    return numeros[9:] == [dv1, dv2]


def cnpj_valido(cnpj: str) -> bool:
    """Confere os dois dígitos verificadores de um CNPJ, numérico ou alfanumérico.

    Desde julho de 2026, as 12 primeiras posições podem ter letras. Cada posição vale o código
    ASCII do caractere menos 48: os números continuam valendo de 0 a 9, "A" vale 17, "B" 18...
    """
    caracteres = [c for c in cnpj.upper() if c in DIGITOS or c in LETRAS]
    if len(caracteres) != 14 or len(set(caracteres)) == 1:
        return False
    if not all(c in DIGITOS for c in caracteres[12:]):
        return False  # os dois dígitos verificadores são sempre números
    valores = [ord(c) - 48 for c in caracteres]
    pesos = [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    dv1 = _dv_modulo_11(valores[:12], pesos[1:])
    dv2 = _dv_modulo_11(valores[:12] + [dv1], pesos)
    return valores[12:] == [dv1, dv2]


def cnj_valido(numero: str) -> bool:
    """Confere o dígito verificador de um número de processo (Resolução CNJ 65/2008).

    Formato NNNNNNN-DD.AAAA.J.TR.OOOO. O DV (DD) usa o módulo 97: junta-se NNNNNNN, AAAA, J, TR e
    OOOO, acrescenta-se "00" no fim, e DD = 98 - (resto da divisão desse número por 97).
    """
    digitos = "".join(c for c in numero if c in DIGITOS)
    if len(digitos) != 20:
        return False
    sequencial, dv, restante = digitos[:7], digitos[7:9], digitos[9:]
    return int(dv) == 98 - int(sequencial + restante + "00") % 97
