"""Baixa a legislação federal principal do site do Planalto e salva como texto limpo.

Uso (a partir da raiz do repositório, com internet):
    python -m scripts.baixar_legislacao            # baixa tudo
    python -m scripts.baixar_legislacao CDC CLT    # baixa só algumas leis

Saída:
    data/legislacao/<SIGLA>.txt            -> texto da lei em vigor (sem trechos revogados)
    data/legislacao/manifesto_legislacao.csv -> URL, data do download e hash de cada arquivo

Por que é seguro usar estes textos?
- Leis não são protegidas por direito autoral (Lei 9.610/1998, art. 8º, IV).
- Não contêm dados pessoais de clientes.

Atenção!: a lei muda com o tempo. Por isso o manifesto registra a data do download
e o hash. Se o hash mudar entre dois downloads, o texto da lei foi atualizado e a
base precisa ser reindexada.
"""

from __future__ import annotations

import csv
import datetime as dt
import hashlib
import re
import sys
import time
from pathlib import Path

import requests
from bs4 import BeautifulSoup

RAIZ = Path(__file__).resolve().parents[1]
SAIDA = RAIZ / "data" / "legislacao"
BASE = "https://www.planalto.gov.br/ccivil_03"

# sigla -> (nome, área, lista de URLs; tenta em ordem até uma funcionar)
LEIS: dict[str, tuple[str, str, list[str]]] = {
    "CF": (
        "Constituição Federal de 1988",
        "geral",
        [f"{BASE}/constituicao/constituicaocompilado.htm", f"{BASE}/constituicao/constituicao.htm"],
    ),
    "CC": (
        "Código Civil – Lei 10.406/2002",
        "civel",
        [f"{BASE}/leis/2002/l10406compilada.htm", f"{BASE}/leis/2002/l10406.htm"],
    ),
    "CPC": (
        "Código de Processo Civil – Lei 13.105/2015",
        "civel",
        [f"{BASE}/_ato2015-2018/2015/lei/l13105.htm"],
    ),
    "CDC": (
        "Código de Defesa do Consumidor – Lei 8.078/1990",
        "civel",
        [f"{BASE}/leis/l8078compilado.htm", f"{BASE}/leis/l8078.htm"],
    ),
    "JEC": ("Lei dos Juizados Especiais – Lei 9.099/1995", "civel", [f"{BASE}/leis/l9099.htm"]),
    "CLT": (
        "Consolidação das Leis do Trabalho – Decreto-Lei 5.452/1943",
        "trabalhista",
        [f"{BASE}/decreto-lei/del5452compilado.htm", f"{BASE}/decreto-lei/del5452.htm"],
    ),
    "LEI_MOTORISTAS": (
        "Lei dos Motoristas – Lei 13.103/2015",
        "trabalhista",
        [f"{BASE}/_ato2015-2018/2015/lei/l13103.htm"],
    ),
    "CTN": (
        "Código Tributário Nacional – Lei 5.172/1966",
        "tributario",
        [f"{BASE}/leis/l5172compilado.htm", f"{BASE}/leis/l5172.htm"],
    ),
    "LEF": ("Lei de Execução Fiscal – Lei 6.830/1980", "tributario", [f"{BASE}/leis/l6830.htm"]),
    "LC116": (
        "Lei do ISS – Lei Complementar 116/2003",
        "tributario",
        [f"{BASE}/leis/lcp/lcp116.htm"],
    ),
    "LOCACOES": ("Lei de Locações – Lei 8.245/1991", "contratos", [f"{BASE}/leis/l8245.htm"]),
    "LGPD": (
        "Lei Geral de Proteção de Dados – Lei 13.709/2018",
        "contratos",
        [
            f"{BASE}/_ato2015-2018/2018/lei/l13709compilado.htm",
            f"{BASE}/_ato2015-2018/2018/lei/l13709.htm",
        ],
    ),
}

CABECALHOS = {
    # alguns sites recusam pedidos sem cara de navegador
    "User-Agent": (
        "Mozilla/5.0 (projeto educacional de RAG juridico; download pontual de legislacao)"
    ),
}


def baixar_html(urls: list[str], tentativas: int = 3) -> tuple[str, bytes]:
    """Tenta cada URL (com algumas repetições) e devolve (url_usada, conteúdo bruto)."""
    ultimo_erro: Exception | None = None
    for url in urls:
        for n in range(1, tentativas + 1):
            try:
                resp = requests.get(url, headers=CABECALHOS, timeout=60)
                resp.raise_for_status()
                return url, resp.content
            except requests.RequestException as erro:
                ultimo_erro = erro
                time.sleep(2 * n)  # espera crescente antes de tentar de novo ("backoff")
    raise RuntimeError(f"Falha ao baixar {urls}: {ultimo_erro}")


def decodificar(html: bytes) -> str:
    """Transforma os bytes da página em texto, sem deixar a biblioteca adivinhar a codificação.

    O Planalto publica páginas em UTF-8 ou em windows-1252 (a codificação antiga do Windows).
    Quando o BeautifulSoup adivinhava, escolhia a da Europa Central (windows-1250) e "não"
    virava "năo". Por isso a decisão é explícita: tenta UTF-8; se não der, usa windows-1252.
    """
    try:
        return html.decode("utf-8")
    except UnicodeDecodeError:
        return html.decode("cp1252", errors="replace")


def html_para_texto(html: bytes) -> str:
    """Converte o HTML do Planalto em texto limpo, removendo dispositivos revogados.

    No Planalto, texto revogado ou com redação antiga aparece riscado
    (<strike>, <s> ou <del>). Ele é removido para o chatbot não citar norma revogada.
    """
    sopa = BeautifulSoup(decodificar(html), "html.parser")  # o BeautifulSoup detecta a codificação da página
    for tag in sopa(["strike", "s", "del", "script", "style", "head"]):
        tag.decompose()
    texto = sopa.get_text("\n")
    linhas = [re.sub(r"\s+", " ", ln).strip() for ln in texto.splitlines()]
    texto = "\n".join(ln for ln in linhas if ln)
    # junta linhas de artigo quebradas no meio da frase (heurística simples)
    texto = re.sub(r"(?<=[a-zà-ú,;])\n(?=[a-zà-ú])", " ", texto)
    return texto + "\n"


def main(siglas: list[str]) -> None:
    SAIDA.mkdir(parents=True, exist_ok=True)
    manifesto_path = SAIDA / "manifesto_legislacao.csv"
    manifesto: dict[str, dict] = {}
    if manifesto_path.exists():  # preserva registros de leis que não forem baixadas agora
        with manifesto_path.open(encoding="utf-8-sig") as f:
            manifesto = {linha["sigla"]: linha for linha in csv.DictReader(f)}

    falhas = []
    for sigla in siglas:
        nome, area, urls = LEIS[sigla]
        print(f"Baixando {sigla} – {nome} ...", end=" ", flush=True)
        try:
            url, html = baixar_html(urls)
        except RuntimeError as erro:
            print("FALHOU")
            falhas.append((sigla, str(erro)))
            continue
        texto = html_para_texto(html)
        destino = SAIDA / f"{sigla}.txt"
        destino.write_text(texto, encoding="utf-8", newline="\n")
        manifesto[sigla] = {
            "sigla": sigla,
            "nome": nome,
            "area": area,
            "url": url,
            "arquivo": destino.name,
            "data_download": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
            "caracteres": len(texto),
            "sha256": hashlib.sha256(destino.read_bytes()).hexdigest(),
        }
        print(f"ok ({len(texto):,} caracteres)")
        time.sleep(1.5)  # gentileza com o servidor público

    if manifesto:
        with manifesto_path.open("w", newline="", encoding="utf-8-sig") as f:
            escritor = csv.DictWriter(f, fieldnames=list(next(iter(manifesto.values())).keys()))
            escritor.writeheader()
            escritor.writerows(manifesto[s] for s in LEIS if s in manifesto)

    if falhas:
        print("\nNão foi possível baixar:")
        for sigla, erro in falhas:
            print(f"  - {sigla}: {erro}")
        sys.exit(1)
    print(f"\nLegislação salva em {SAIDA}")


if __name__ == "__main__":
    pedidas = [s.upper() for s in sys.argv[1:]] or list(LEIS)
    desconhecidas = [s for s in pedidas if s not in LEIS]
    if desconhecidas:
        sys.exit(f"Siglas desconhecidas: {desconhecidas}. Opções: {', '.join(LEIS)}")
    main(pedidas)
