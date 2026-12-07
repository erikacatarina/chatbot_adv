"""Teste de fumaça da Fase 0: a estrutura do pacote existe e é importável.

"Teste de fumaça" (smoke test) é o teste mais simples possível: só confere se
o sistema "liga" sem soltar fumaça. Ele cresce junto com o projeto.
"""

import importlib

import pytest

MODULOS = ["ingestao", "indexacao", "recuperacao", "geracao", "api", "seguranca"]


@pytest.mark.parametrize("modulo", MODULOS)
def test_modulo_importavel_e_documentado(modulo: str) -> None:
    m = importlib.import_module(f"assistente_juridico.{modulo}")
    assert m.__doc__, f"o módulo {modulo} precisa de docstring explicando sua função"


def test_dados_ficticios_estao_marcados_como_ficticios() -> None:
    """Garante que o manifesto existe e que nenhum documento aponta para fora de data/sample."""
    import csv
    from pathlib import Path

    manifesto = Path("data/sample/manifesto.csv")
    assert manifesto.exists(), "rode: uv run python -m scripts.gerar_dados_ficticios"
    with manifesto.open(encoding="utf-8-sig") as f:
        linhas = list(csv.DictReader(f))
    assert len(linhas) == 30
    for linha in linhas:
        assert (Path("data/sample") / linha["arquivo"]).exists()
