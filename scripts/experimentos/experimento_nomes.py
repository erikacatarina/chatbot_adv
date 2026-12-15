"""Experimento: qual detector de nomes de pessoa usar.

Roda cada candidato nos 30 documentos e nas frases difíceis, mostra a tabela no terminal e
grava o relatório em docs/experimentos/nomes.md. Para rodar, na pasta do projeto:

    uv run --group experimento --group bert python -m scripts.experimentos.experimento_nomes

Sem o "--group bert", o BERT fica de fora e o resto roda normalmente.
"""

import platform
import time
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import date
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

from scripts.experimentos.detectores_nomes import (
    Detector,
    detector_bert,
    detector_lista,
    detector_spacy,
)
from scripts.experimentos.gabarito_nomes import Exemplo, Trecho, acervo, casos_dificeis

RELATORIO = Path("docs/experimentos/nomes.md")

# (nome do candidato, função que monta o detector). Os modelos só carregam na hora de rodar.
CANDIDATOS: list[tuple[str, Callable[[], Detector | None]]] = [
    ("lista do cadastro", detector_lista),
    ("spaCy md", lambda: detector_spacy("pt_core_news_md")),
    ("spaCy md + lista", lambda: detector_spacy("pt_core_news_md", com_lista=True)),
    (
        "spaCy md + lista + filtro",
        lambda: detector_spacy("pt_core_news_md", com_lista=True, com_filtro=True),
    ),
    ("spaCy lg", lambda: detector_spacy("pt_core_news_lg")),
    ("spaCy lg + lista", lambda: detector_spacy("pt_core_news_lg", com_lista=True)),
    (
        "spaCy lg + lista + filtro",
        lambda: detector_spacy("pt_core_news_lg", com_lista=True, com_filtro=True),
    ),
    ("BERT LeNER-Br (referência)", detector_bert),
]


@dataclass
class Resultado:
    """O placar de um detector num conjunto de exemplos."""

    mencoes: int = 0  # nomes que deviam ser achados
    cobertas: int = 0  # nomes achados por inteiro
    achados: int = 0  # trechos que o detector marcou como pessoa
    falsos_positivos: Counter[str] = field(default_factory=Counter)
    perdidos: list[str] = field(default_factory=list)
    segundos: float = 0.0

    @property
    def precisao(self) -> float:
        """Dos trechos marcados como pessoa, a fração que é mesmo nome de pessoa."""
        if not self.achados:
            return 1.0
        return (self.achados - sum(self.falsos_positivos.values())) / self.achados


def coberto(texto: str, nome: Trecho, achados: list[Trecho]) -> bool:
    """O nome só conta se cada letra dele ficou dentro de algum achado: meio nome é vazamento."""
    inicio, fim = nome
    letras = [pos for pos in range(inicio, fim) if not texto[pos].isspace()]
    return all(any(a <= pos < b for a, b in achados) for pos in letras)


def avaliar(detector: Detector, exemplos: list[Exemplo]) -> Resultado:
    """Passa o detector em cada exemplo e compara com o gabarito."""
    resultado = Resultado()
    comeco = time.perf_counter()
    for exemplo in exemplos:
        achados = detector(exemplo.texto)
        resultado.achados += len(achados)
        for inicio, fim in exemplo.nomes:
            resultado.mencoes += 1
            if coberto(exemplo.texto, (inicio, fim), achados):
                resultado.cobertas += 1
            else:
                nome = " ".join(exemplo.texto[inicio:fim].split())
                resultado.perdidos.append(f"{exemplo.origem}: {nome}")
        for a, b in achados:
            if not any(a < fim and inicio < b for inicio, fim in exemplo.nomes):
                resultado.falsos_positivos[" ".join(exemplo.texto[a:b].split())] += 1
    resultado.segundos = time.perf_counter() - comeco
    return resultado


def _linha_da_tabela(nome: str, doc: Resultado, dif: Resultado) -> str:
    return (
        f"| {nome} | {doc.cobertas}/{doc.mencoes} | {sum(doc.falsos_positivos.values())} "
        f"| {doc.precisao:.0%} | {dif.cobertas}/{dif.mencoes} "
        f"| {sum(dif.falsos_positivos.values())} | {doc.segundos + dif.segundos:.1f} |"
    )


def main() -> None:
    documentos, dificeis = acervo(), casos_dificeis()
    tabela = [
        "| Candidato | Acervo: nomes cobertos | Acervo: falsos positivos | Acervo: precisão "
        "| Difíceis: nomes cobertos | Difíceis: falsos positivos | Tempo (s) |",
        "|---|---|---|---|---|---|---|",
    ]
    detalhes: list[str] = []
    for nome, montar in CANDIDATOS:
        print(f"Rodando: {nome}...")
        try:
            detector = montar()
        except OSError as erro:  # por exemplo, sem internet para baixar o modelo
            print(f"  (pulado: {erro})")
            continue
        if detector is None:
            print("  (pulado: grupo não instalado)")
            continue
        doc, dif = avaliar(detector, documentos), avaliar(detector, dificeis)
        tabela.append(_linha_da_tabela(nome, doc, dif))
        perdidos = doc.perdidos + dif.perdidos
        falsos = doc.falsos_positivos + dif.falsos_positivos
        detalhes += [
            f"### {nome}",
            "",
            "- Nomes perdidos: " + ("; ".join(perdidos) or "nenhum"),
            "- Falsos positivos mais comuns: "
            + ("; ".join(f"{t} ({n}x)" for t, n in falsos.most_common(10)) or "nenhum"),
            "",
        ]
    print("\n" + "\n".join(tabela))
    ambiente = f"Python {platform.python_version()} ({platform.system()}); {_versoes()}"
    RELATORIO.parent.mkdir(parents=True, exist_ok=True)
    RELATORIO.write_text(
        "\n".join(
            [
                "# Experimento: detector de nomes de pessoas (tarefa 4b, ADR-09)",
                "",
                f"- Data: {date.today():%d/%m/%Y}",
                f"- Ambiente: {ambiente}",
                f"- Acervo: {len(documentos)} documentos; frases difíceis: {len(dificeis)}",
                "- Como reproduzir: `uv run --group experimento --group bert "
                "python -m scripts.experimentos.experimento_nomes`",
                "",
                "## Resultado",
                "",
                *tabela,
                "",
                "Nome coberto: todas as letras do nome ficaram dentro de um trecho marcado.",
                "Falso positivo: trecho marcado como pessoa que não é nome de pessoa.",
                "",
                "## Detalhes por candidato",
                "",
                *detalhes,
            ]
        ),
        encoding="utf-8",
        newline="\n",
    )
    print(f"\nRelatório gravado em {RELATORIO}")


def _versoes() -> str:
    """As versões das bibliotecas, para o relatório dizer com o que foi medido."""
    partes = []
    for pacote in ("spacy", "transformers", "torch"):
        try:
            partes.append(f"{pacote} {version(pacote)}")
        except PackageNotFoundError:
            pass
    return ", ".join(partes)


if __name__ == "__main__":
    main()
