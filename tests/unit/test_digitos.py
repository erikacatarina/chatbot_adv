"""Testes dos dígitos verificadores de CPF, CNPJ e número CNJ."""

import random

import pytest

from assistente_juridico.seguranca.digitos import cnj_valido, cnpj_valido, cpf_valido
from scripts.dados_ficticios import identificadores as gerador


@pytest.mark.parametrize("cpf", ["794.026.542-32", "79402654232"])
def test_cpf_valido_com_e_sem_pontuacao(cpf: str) -> None:
    assert cpf_valido(cpf)


@pytest.mark.parametrize(
    "cpf",
    [
        "794.026.542-33",
        "794.026.542-23",
        "111.111.111-11",
        "794.026.542-3",
    ],
)
def test_cpf_invalido(cpf: str) -> None:
    assert not cpf_valido(cpf)


@pytest.mark.parametrize(
    "cnpj",
    [
        "10.433.218/0001-93",
        "12.ABC.345/01DE-35",
        "12abc34501de35",
    ],
)
def test_cnpj_valido(cnpj: str) -> None:
    assert cnpj_valido(cnpj)


@pytest.mark.parametrize(
    "cnpj",
    [
        "10.433.218/0001-94",
        "12.ABC.345/01DE-36",
        "12.ABC.345/01DE-3A",
        "00.000.000/0000-00",
    ],
)
def test_cnpj_invalido(cnpj: str) -> None:
    assert not cnpj_valido(cnpj)


def test_cnj_valido_e_invalido() -> None:
    assert cnj_valido("4408072-32.2024.5.02.0061")
    assert not cnj_valido("4408072-33.2024.5.02.0061")
    assert not cnj_valido("4408072-32.2024.5.02.006")


def test_concorda_com_o_gerador_do_projeto() -> None:
    """Duas implementações independentes da mesma regra precisam concordar."""
    rng = random.Random(2026)
    for _ in range(1000):
        assert cpf_valido(gerador.gerar_cpf(rng))
        assert cnpj_valido(gerador.gerar_cnpj(rng))
        assert cnj_valido(gerador.gerar_numero_cnj(rng, 2024, 8, "26", "0100"))


def test_numeros_aleatorios_quase_nunca_passam() -> None:
    """O DV descarta cerca de 99% dos números que só têm o formato de um CPF."""
    rng = random.Random(0)
    sorteados = ["".join(rng.choice("0123456789") for _ in range(11)) for _ in range(10_000)]
    taxa = sum(cpf_valido(numero) for numero in sorteados) / len(sorteados)
    assert taxa < 0.02
