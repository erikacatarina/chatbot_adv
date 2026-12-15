"""Testes da pseudonimização reversível (tarefa 4a da Fase 2, ADR-09)."""

import csv
from collections.abc import Iterable
from pathlib import Path

import pytest

from assistente_juridico.ingestao.leitores import ler_documento
from assistente_juridico.ingestao.limpeza import limpar_paginas
from assistente_juridico.seguranca.dados_pessoais import detectar
from assistente_juridico.seguranca.pseudonimizacao import Pseudonimizador

PASTA = Path("data/sample")


def _arquivos_do_acervo() -> list[str]:
    with (PASTA / "manifesto.csv").open(encoding="utf-8-sig") as f:
        return [linha["arquivo"] for linha in csv.DictReader(f)]


def _texto(arquivo: str) -> str:
    return "\n".join(p.texto for p in limpar_paginas(ler_documento(PASTA / arquivo)))


def test_cada_dado_vira_o_marcador_do_seu_tipo() -> None:
    texto = "Maria, CPF 794.026.542-32, RG nº 35.116.155-9, CEP 04000-000."
    esperado = "Maria, CPF [CPF_1], RG nº [RG_1], CEP [CEP_1]."
    assert Pseudonimizador().pseudonimizar(texto) == esperado


def test_dados_diferentes_ganham_numeros_diferentes() -> None:
    texto = "CPF 794.026.542-32 e CPF 413.164.752-47"
    assert Pseudonimizador().pseudonimizar(texto) == "CPF [CPF_1] e CPF [CPF_2]"


def test_mesmo_dado_mesmo_marcador_em_textos_diferentes() -> None:
    p = Pseudonimizador()
    pergunta = p.pseudonimizar("Qual o RG de quem tem o CPF 794.026.542-32?")
    trecho = p.pseudonimizar("Maria, CPF 794.026.542-32, RG nº 35.116.155-9.")
    assert pergunta == "Qual o RG de quem tem o CPF [CPF_1]?"
    assert trecho == "Maria, CPF [CPF_1], RG nº [RG_1]."


@pytest.mark.parametrize(
    ("texto", "esperado"),
    [
        ("CPF 794.026.542-32 / CPF 79402654232", "CPF [CPF_1] / CPF [CPF_1]"),
        ("RG 35.116.155-9 / RG 35.116. 155-9", "RG [RG_1] / RG [RG_1]"),
        ("(11) 94078-1618 / (11)\n94078-1618", "[TELEFONE_1] / [TELEFONE_1]"),
        ("jose@exemplo.com.br / JOSE@EXEMPLO.COM.BR", "[EMAIL_1] / [EMAIL_1]"),
    ],
)
def test_mesmo_dado_escrito_de_outro_jeito_tem_o_mesmo_marcador(texto: str, esperado: str) -> None:
    assert Pseudonimizador().pseudonimizar(texto) == esperado


def test_o_tipo_faz_parte_da_chave() -> None:
    """O celular tem os mesmos 11 dígitos do CPF, mas não pode herdar o marcador dele."""
    texto = "CPF 119.987.654-23, celular (11) 99876-5423"
    esperado = "CPF [CPF_1], celular [TELEFONE_1]"
    assert Pseudonimizador().pseudonimizar(texto) == esperado


def test_reidentificar_devolve_os_dados_reais() -> None:
    p = Pseudonimizador()
    p.pseudonimizar("Maria, CPF 794.026.542-32, RG nº 35.116.155-9.")
    resposta_do_llm = "Quem tem o CPF [CPF_1] tem o RG [RG_1]."
    esperado = "Quem tem o CPF 794.026.542-32 tem o RG 35.116.155-9."
    assert p.reidentificar(resposta_do_llm) == esperado


def test_marcador_desconhecido_fica_como_esta() -> None:
    """Se o LLM inventar um marcador, nenhum dado é inventado no lugar dele."""
    p = Pseudonimizador()
    p.pseudonimizar("CPF 794.026.542-32")
    assert p.reidentificar("[CPF_1] e [CPF_2]") == "794.026.542-32 e [CPF_2]"


def test_cada_objeto_tem_a_sua_tabela() -> None:
    """O marcador de uma conversa não revela nada em outra (ADR-07)."""
    primeiro = Pseudonimizador()
    primeiro.pseudonimizar("CPF 794.026.542-32")
    segundo = Pseudonimizador()
    assert segundo.reidentificar("[CPF_1]") == "[CPF_1]"


def test_so_os_tipos_pedidos() -> None:
    p = Pseudonimizador(tipos={"CPF"})
    texto = "CPF 794.026.542-32, processo 4408072-32.2024.5.02.0061."
    assert p.pseudonimizar(texto) == "CPF [CPF_1], processo 4408072-32.2024.5.02.0061."


@pytest.mark.parametrize(
    ("tipos", "mensagem"),
    [
        ([], "em claro"),  # nada a esconder: tudo sairia em claro
        (["CPFF"], "desconhecidos"),  # erro de digitação
        ("CPF", "desconhecidos"),  # texto em vez de lista: vira {"C", "P", "F"}
    ],
)
def test_lista_de_tipos_errada_e_erro(tipos: Iterable[str], mensagem: str) -> None:
    with pytest.raises(ValueError, match=mensagem):
        Pseudonimizador(tipos=tipos)


def test_a_tabela_nao_aparece_quando_o_objeto_e_impresso() -> None:
    p = Pseudonimizador()
    p.pseudonimizar("CPF 794.026.542-32")
    assert "794.026.542-32" not in str(p)


@pytest.mark.parametrize("arquivo", _arquivos_do_acervo())
def test_no_acervo_nenhum_identificador_sobra_e_a_volta_e_exata(arquivo: str) -> None:
    """Depois da troca, o detector não acha mais nada, e a volta devolve o texto idêntico."""
    texto = _texto(arquivo)
    if not texto.strip():
        pytest.skip("documento escaneado e Tesseract ausente: não há texto para conferir")
    p = Pseudonimizador()
    pseudonimizado = p.pseudonimizar(texto)
    assert detectar(pseudonimizado) == []
    assert p.reidentificar(pseudonimizado) == texto
