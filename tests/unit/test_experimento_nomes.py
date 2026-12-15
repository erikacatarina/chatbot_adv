"""Testes do experimento de nomes (tarefa 4b): o gabarito, o filtro de forma e a régua."""

import pytest

from assistente_juridico.ingestao.ocr import tesseract_disponivel
from scripts.experimentos.detectores_nomes import detector_lista, parece_nome
from scripts.experimentos.experimento_nomes import avaliar, coberto
from scripts.experimentos.gabarito_nomes import (
    CASOS_DIFICEIS,
    Exemplo,
    Trecho,
    acervo,
    casos_dificeis,
    mencoes,
)


def test_mencoes_ignora_maiusculas_e_quebra_de_linha() -> None:
    texto = "MARIA APARECIDA FONTES e Maria Aparecida\nFontes"
    assert mencoes(texto, ["Maria Aparecida Fontes"]) == [(0, 22), (25, 47)]


@pytest.mark.parametrize(("frase", "nomes"), CASOS_DIFICEIS)
def test_cada_nome_esperado_esta_na_frase(frase: str, nomes: list[str]) -> None:
    """Protege o gabarito de erro de digitação: um nome que não está na frase nunca é cobrado."""
    assert len(mencoes(frase, nomes)) == len(nomes)


@pytest.mark.skipif(not tesseract_disponivel(), reason="a D018 é escaneada e precisa do OCR")
def test_gabarito_do_acervo() -> None:
    exemplos = acervo()
    assert len(exemplos) == 30
    assert sum(len(exemplo.nomes) for exemplo in exemplos) == 26


@pytest.mark.parametrize(
    ("trecho", "esperado"),
    [
        ("Antônio Carlos Ribeiro Neto", True),
        ("JOSÉ RICARDO TAVARES", True),  # maiúsculas também valem
        ("Maria Aparecida\nFontes", True),  # quebra de linha do OCR
        ("Ana Paula D'Ávila Rocha", True),  # apóstrofo
        ("Sr. Tavares", True),  # depois de título, basta uma palavra
        ("CPC", False),  # sigla
        ("Presentes", False),  # uma palavra só
        ("CPF 794.026.542-32", False),  # números
        ("Assistente da Ré\nPARECER DO ASSISTENTE", False),  # mistura de estilos
    ],
)
def test_parece_nome(trecho: str, esperado: bool) -> None:
    assert parece_nome(trecho) is esperado


def test_meio_nome_nao_conta_como_coberto() -> None:
    texto = "Maria Aparecida Fontes"
    assert coberto(texto, (0, 22), [(0, 22)])
    assert coberto(texto, (0, 22), [(0, 15), (16, 22)])  # em dois pedaços, mas inteiro
    assert not coberto(texto, (0, 22), [(0, 15)])  # "Fontes" ficaria à mostra


def test_avaliar_conta_coberturas_perdas_e_falsos_positivos() -> None:
    exemplos = [Exemplo("teste", "Maria Aparecida Fontes citou o CPC.", [(0, 22)])]

    def detector_de_mentira(texto: str) -> list[Trecho]:
        return [(0, 15), (31, 34)]  # meio nome e a sigla

    resultado = avaliar(detector_de_mentira, exemplos)
    assert (resultado.mencoes, resultado.cobertas, resultado.achados) == (1, 0, 2)
    assert resultado.perdidos == ["teste: Maria Aparecida Fontes"]
    assert resultado.falsos_positivos == {"CPC": 1}
    assert resultado.precisao == 0.5


def test_lista_do_cadastro_nas_frases_dificeis() -> None:
    """A lista acha quem está no cadastro, em qualquer caixa, e nunca acha ninguém de fora."""
    resultado = avaliar(detector_lista(), casos_dificeis())
    assert (resultado.cobertas, resultado.mencoes) == (3, 10)
    assert not resultado.falsos_positivos
