"""Testes do detector de dados pessoais."""

import csv
from collections import Counter
from pathlib import Path

import pytest

from assistente_juridico.ingestao.leitores import ler_documento
from assistente_juridico.ingestao.limpeza import limpar_paginas
from assistente_juridico.ingestao.ocr import tesseract_disponivel
from assistente_juridico.seguranca.dados_pessoais import Achado, _sem_sobreposicao, detectar

PASTA = Path("data/sample")
TIPOS_PESSOAIS = {"CPF", "RG", "EMAIL", "TELEFONE", "CEP"}


def _manifesto() -> list[dict[str, str]]:
    with (PASTA / "manifesto.csv").open(encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def _texto(arquivo: str) -> str:
    return "\n".join(p.texto for p in limpar_paginas(ler_documento(PASTA / arquivo)))


def _tipos_e_trechos(texto: str) -> list[tuple[str, str]]:
    return [(a.tipo, a.trecho) for a in detectar(texto)]


@pytest.mark.parametrize(
    ("texto", "tipo", "trecho"),
    [
        ("CPF 794.026.542-32.", "CPF", "794.026.542-32"),
        ("CPF 79402654232.", "CPF", "79402654232"),
        ("CNPJ 10.433.218/0001-93", "CNPJ", "10.433.218/0001-93"),
        ("CNPJ 12.ABC.345/01DE-35", "CNPJ", "12.ABC.345/01DE-35"),
        ("Processo 4408072-32.2024.5.02.0061", "CNJ", "4408072-32.2024.5.02.0061"),
        ("RG nº 35.116.155-9 SSP/SP", "RG", "35.116.155-9"),
        ("RG 35.116. 155-9", "RG", "35.116. 155-9"),
        ("e-mail jose.tavares@exemplo.com.br", "EMAIL", "jose.tavares@exemplo.com.br"),
        ("tel. (11) 95534-1928", "TELEFONE", "(11) 95534-1928"),
        ("tel. 11 3456-7890", "TELEFONE", "11 3456-7890"),
        ("tel. +55 11 98765-4321", "TELEFONE", "+55 11 98765-4321"),
        ("CEP 04000-000", "CEP", "04000-000"),
        ("Bruno Lacerda Pimenta – OAB/SP 402.118", "OAB", "OAB/SP 402.118"),
        ("estagiária – OAB/SP 512.340-E", "OAB", "OAB/SP 512.340-E"),
    ],
)
def test_detecta_cada_tipo(texto: str, tipo: str, trecho: str) -> None:
    assert _tipos_e_trechos(texto) == [(tipo, trecho)]


@pytest.mark.parametrize(
    "texto",
    [
        "CPF 794.026.542-33",  # dígito verificador errado
        "Processo 4408072-33.2024.5.02.0061",  # dígito verificador do CNJ errado
        "Sentença de 15/04/2019, valor de R$ 186.400,00.",
        "Nos termos do art. 235-C da CLT e da Lei 13.103/2015.",
        "número solto 35.116.155-9, sem a palavra RG antes",  # RG sem contexto
        "Processo 1234-5678",  # parece telefone, mas não tem DDD
    ],
)
def test_nao_detecta_o_que_so_parece_dado_pessoal(texto: str) -> None:
    assert detectar(texto) == []


def test_email_lido_pelo_ocr_sem_arroba_nao_e_detectado() -> None:
    """Limitação conhecida (ADR-09): é assim que o OCR leu o e-mail da procuração D018."""
    assert detectar("e-mail maria. fontes. ficticia(Dexemplo.com.br.") == []


def test_achado_guarda_a_posicao_exata_no_texto() -> None:
    texto = "Maria Aparecida Fontes, CPF 794.026.542-32, residente em São Paulo."
    achado = detectar(texto)[0]
    assert texto[achado.inicio : achado.fim] == achado.trecho


def test_na_sobreposicao_fica_o_achado_mais_longo() -> None:
    curto = Achado("CEP", 5, 14, "curto")
    longo = Achado("CNJ", 0, 25, "longo")
    depois = Achado("CPF", 30, 44, "depois")
    assert _sem_sobreposicao([curto, longo, depois]) == [longo, depois]


@pytest.mark.skipif(not tesseract_disponivel(), reason="a D018 é escaneada e precisa do OCR")
def test_inventario_do_acervo() -> None:
    contagem: Counter[str] = Counter()
    for linha in _manifesto():
        contagem.update(achado.tipo for achado in detectar(_texto(linha["arquivo"])))
    esperado = {
        "CNJ": 13,
        "OAB": 12,
        "CNPJ": 7,
        "CPF": 4,
        "TELEFONE": 2,
        "CEP": 2,
        "RG": 1,
        "EMAIL": 1,
    }
    assert contagem == Counter(esperado)


@pytest.mark.parametrize(
    "arquivo",
    [
        "documentos/D007_P002_contestacao_rota_sul.docx",
        "documentos/D008_P002_sentenca_parcial.pdf",
        "documentos/D020_P006_sentenca_procedente_jec.pdf",
    ],
)
def test_documentos_com_dado_pessoal_so_no_nome(arquivo: str) -> None:
    """Caracterização: aqui o dado pessoal é só o nome da parte."""
    tipos = {achado.tipo for achado in detectar(_texto(arquivo))}
    assert not tipos & TIPOS_PESSOAIS
