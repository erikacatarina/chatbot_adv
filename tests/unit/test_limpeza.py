"""Testes da limpeza do texto (tarefa 3 da Fase 2)."""

import csv
import re
from pathlib import Path

import pytest

from assistente_juridico.ingestao.leitores import ler_documento
from assistente_juridico.ingestao.limpeza import (
    juntar_palavras_hifenizadas,
    limpar_paginas,
    limpar_texto,
)
from assistente_juridico.ingestao.tipos import Pagina

PASTA = Path("data/sample")
CABECALHO = "Santa Catarina Advogados Associados – Documento de uso interno"


def _manifesto() -> list[dict[str, str]]:
    with (PASTA / "manifesto.csv").open(encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


# ----------------------------------------------------------------- numeração de página


@pytest.mark.parametrize(
    "numeracao", ["Página 2 de 5", "página 2", "PÁGINA 10 DE 12", "Pág. 3", "pag 3/10"]
)
def test_remove_a_linha_de_numeracao_de_pagina(numeracao: str) -> None:
    assert limpar_texto(f"Texto do documento.\n{numeracao}") == "Texto do documento."


def test_mantem_a_frase_que_apenas_cita_uma_pagina() -> None:
    texto = "Conforme a página 3 do laudo, o forno apresentou defeito."
    assert limpar_texto(texto) == texto


# ----------------------------------------------------------------- hifenização


def test_junta_a_palavra_quebrada_com_hifen() -> None:
    texto = "Valor provi-\nsório da condenação"
    assert juntar_palavras_hifenizadas(texto) == "Valor provisório da condenação"


@pytest.mark.parametrize("texto", ["Comarca de São Paulo-\nSP", "Processo 4408072-\n32.2024"])
def test_mantem_o_hifen_quando_nao_e_palavra_quebrada(texto: str) -> None:
    assert juntar_palavras_hifenizadas(texto) == texto


# ----------------------------------------------------------------- cabeçalhos e rodapés


def test_cabecalho_repetido_sai_de_todas_as_paginas() -> None:
    paginas = [
        Pagina(1, f"{CABECALHO}\nPrimeira página.\nPágina 1 de 3", "texto"),
        Pagina(2, f"{CABECALHO}\nSegunda página.\nPágina 2 de 3", "texto"),
        Pagina(3, f"{CABECALHO}\nTerceira página.\nPágina 3 de 3", "texto"),
    ]
    limpas = limpar_paginas(paginas)
    assert [p.texto for p in limpas] == ["Primeira página.", "Segunda página.", "Terceira página."]
    assert [(p.numero, p.metodo) for p in limpas] == [(1, "texto"), (2, "texto"), (3, "texto")]


def test_linhas_que_mudam_so_no_numero_sao_mantidas() -> None:
    paginas = [
        Pagina(1, "Art. 5º\nTodos são iguais perante a lei.", "texto"),
        Pagina(2, "Art. 6º\nSão direitos sociais a educação e a saúde.", "texto"),
    ]
    assert [p.texto for p in limpar_paginas(paginas)] == [p.texto for p in paginas]


def test_documento_de_uma_pagina_mantem_o_cabecalho() -> None:
    """Limitação conhecida: com uma página só, não há repetição para detectar."""
    pagina = Pagina(1, f"{CABECALHO}\nTexto da nota.\nPágina 1 de 1", "texto")
    assert limpar_paginas([pagina])[0].texto == f"{CABECALHO}\nTexto da nota."


# ----------------------------------------------------------------- documentos fictícios


def test_peticao_d001_sem_cabecalho_numeracao_e_hifen() -> None:
    arquivo = PASTA / "documentos/D001_P001_peticao_inicial_rescisao_forno.pdf"
    paginas = limpar_paginas(ler_documento(arquivo))
    texto = "\n".join(p.texto for p in paginas)
    assert CABECALHO not in texto
    assert "Página" not in texto
    assert "alienante" in texto
    assert paginas[1].texto == "Bruno Lacerda Pimenta – OAB/SP 402.118"


@pytest.mark.parametrize(
    ("arquivo", "quebrada", "inteira"),
    [
        ("D001_P001_peticao_inicial_rescisao_forno.pdf", "alien-\nante", "alienante"),
        ("D008_P002_sentenca_parcial.pdf", "provi-\nsório", "provisório"),
        ("D013_P004_peticao_inicial_anulatoria_iss.pdf", "empreg-\nados", "empregados"),
        ("D013_P004_peticao_inicial_anulatoria_iss.pdf", "exclusiva-\nmente", "exclusivamente"),
    ],
)
def test_palavras_quebradas_nos_documentos_sao_juntadas(
    arquivo: str, quebrada: str, inteira: str
) -> None:
    paginas = ler_documento(PASTA / "documentos" / arquivo)
    antes = "\n".join(p.texto for p in paginas)
    depois = "\n".join(p.texto for p in limpar_paginas(paginas))
    assert quebrada in antes  # o defeito existe antes da limpeza...
    assert quebrada not in depois  # ...e some depois dela
    assert inteira in depois


@pytest.mark.parametrize("linha", _manifesto(), ids=lambda linha: linha["id"])
def test_nenhum_documento_fica_com_numeracao_ou_palavra_quebrada(linha: dict[str, str]) -> None:
    for pagina in limpar_paginas(ler_documento(PASTA / linha["arquivo"])):
        assert not re.search(r"P[áa]gina \d+ de \d+", pagina.texto)
        assert not re.search(r"[a-zà-ÿ]-\n[a-zà-ÿ]", pagina.texto)
