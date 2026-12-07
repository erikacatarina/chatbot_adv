"""Gera os documentos jurídicos FICTÍCIOS em data/sample/.

Uso (a partir da raiz do repositório):
    python -m scripts.gerar_dados_ficticios

Saída:
    data/sample/documentos/   -> 30 arquivos (PDF, PDF escaneado, DOCX, TXT)
    data/sample/manifesto.csv -> metadados de cada documento + hash SHA-256
    data/sample/clientes.csv  -> clientes fictícios
    data/sample/processos.csv -> processos fictícios

O script é determinístico: rodar duas vezes produz arquivos idênticos (mesmo hash).
"""

from __future__ import annotations

import csv
import hashlib
import shutil
from dataclasses import asdict
from pathlib import Path

from scripts.dados_ficticios import renderizar
from scripts.dados_ficticios.catalogo import SEMENTE, montar_catalogo
from scripts.dados_ficticios.documentos import listar_documentos

RAIZ = Path(__file__).resolve().parents[1]
SAIDA = RAIZ / "data" / "sample"
EXTENSAO = {"pdf": ".pdf", "pdf_escaneado": ".pdf", "docx": ".docx", "txt": ".txt"}


def sha256(caminho: Path) -> str:
    """Calcula o hash SHA-256 do arquivo (a 'impressão digital' usada na idempotência)."""
    return hashlib.sha256(caminho.read_bytes()).hexdigest()


def escrever_csv(caminho: Path, linhas: list[dict]) -> None:
    """Grava uma lista de dicionários em CSV UTF-8 (abre corretamente no Excel)."""
    with caminho.open("w", newline="", encoding="utf-8-sig") as f:
        escritor = csv.DictWriter(f, fieldnames=list(linhas[0].keys()))
        escritor.writeheader()
        escritor.writerows(linhas)


def main() -> None:
    cat = montar_catalogo()
    docs = listar_documentos(cat)

    pasta_docs = SAIDA / "documentos"
    if pasta_docs.exists():
        shutil.rmtree(pasta_docs)  # recria do zero para não sobrar arquivo antigo
    pasta_docs.mkdir(parents=True)

    manifesto = []
    for i, doc in enumerate(docs):
        destino = pasta_docs / f"{doc.id}_{doc.nome_arquivo}{EXTENSAO[doc.formato]}"
        if doc.formato == "pdf":
            renderizar.gerar_pdf(doc, destino)
        elif doc.formato == "pdf_escaneado":
            renderizar.gerar_pdf_escaneado(doc, destino, semente=SEMENTE + i)
        elif doc.formato == "docx":
            renderizar.gerar_docx(doc, destino)
        else:
            renderizar.gerar_txt(doc, destino)

        processo = cat["processos"].get(doc.processo_id)
        linha = {
            k: v for k, v in asdict(doc).items() if k not in {"texto", "nome_arquivo", "hifenizar"}
        }
        linha["cabecalho_repetido"] = bool(doc.cabecalho) and doc.formato in {"pdf", "docx"}
        linha["hifenizado"] = doc.hifenizar and doc.formato == "pdf"
        linha["numero_processo"] = processo.numero if processo else ""
        linha["arquivo"] = f"documentos/{destino.name}"
        linha["sha256"] = sha256(destino)
        manifesto.append(linha)
        print(f"  ok  {destino.name}")

    escrever_csv(SAIDA / "manifesto.csv", manifesto)
    escrever_csv(
        SAIDA / "clientes.csv",
        [
            {
                "cliente_id": c.id,
                "nome": c.nome,
                "tipo": c.tipo,
                "documento": c.documento,
                "areas": ";".join(c.areas),
            }
            for c in cat["clientes"].values()
        ],
    )
    escrever_csv(SAIDA / "processos.csv", [asdict(p) for p in cat["processos"].values()])
    print(f"\n{len(docs)} documentos gerados em {SAIDA}")


if __name__ == "__main__":
    main()
