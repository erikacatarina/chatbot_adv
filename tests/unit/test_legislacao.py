"""Testes da legislação baixada do Planalto (data/legislacao): texto íntegro e manifesto em dia."""

import csv
import hashlib
from pathlib import Path

import pytest

PASTA = Path("data/legislacao")

# Letras da Europa Central que aparecem quando uma página em windows-1252 é lida com a
# codificação errada: "não" vira "năo", "art. 5º" vira "art. 5ş", "você" vira "vocę".
SINAIS_DE_CODIFICACAO_ERRADA = set("ăĂőŐşŞęĘŕŔ")


def _manifesto() -> list[dict[str, str]]:
    with (PASTA / "manifesto_legislacao.csv").open(encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


LEIS = _manifesto()


@pytest.mark.parametrize("lei", LEIS, ids=lambda lei: lei["sigla"])
def test_lei_sem_acentos_corrompidos(lei: dict[str, str]) -> None:
    texto = (PASTA / lei["arquivo"]).read_text(encoding="utf-8")
    corrompidos = sorted(set(texto) & SINAIS_DE_CODIFICACAO_ERRADA)
    assert not corrompidos, f"caracteres corrompidos: {corrompidos}"


@pytest.mark.parametrize("lei", LEIS, ids=lambda lei: lei["sigla"])
def test_lei_gravada_com_fim_de_linha_lf(lei: dict[str, str]) -> None:
    assert b"\r\n" not in (PASTA / lei["arquivo"]).read_bytes()


@pytest.mark.parametrize("lei", LEIS, ids=lambda lei: lei["sigla"])
def test_hash_do_manifesto_confere_com_o_arquivo(lei: dict[str, str]) -> None:
    conteudo = (PASTA / lei["arquivo"]).read_bytes()
    assert hashlib.sha256(conteudo).hexdigest() == lei["sha256"]
