"""Transforma o texto de um Documento em arquivo PDF, DOCX, TXT ou PDF "escaneado".

Detalhes propositais (para as fases de ingestão e limpeza terem o que testar):
- PDF e DOCX trazem cabeçalho repetido em toda página e rodapé "Página X de Y";
- alguns PDFs quebram palavras no fim da linha com hífen ("hifenização");
- o PDF escaneado é só imagem (sem texto selecionável): precisa de OCR.

Reprodutibilidade: os arquivos são gravados sem data/hora variável, para que o
hash de cada arquivo seja idêntico a cada execução.
"""

from __future__ import annotations

import io
import random
import zipfile
from pathlib import Path

from docx import Document as DocxDocument
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Pt
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfgen import canvas

from .documentos import Documento

DATA_FIXA = (2025, 1, 1, 0, 0, 0)

# ----------------------------------------------------------------------------- utilidades


def _blocos(texto: str) -> list[tuple[str, str]]:
    """Divide o texto em blocos (tipo, conteúdo): 'titulo', 'secao' ou 'paragrafo'."""
    blocos: list[tuple[str, str]] = []
    for bruto in texto.strip().split("\n\n"):
        linha = " ".join(bruto.split())  # junta as linhas do bloco e normaliza espaços
        if not linha:
            continue
        if linha.startswith("## "):
            blocos.append(("secao", linha[3:]))
        elif linha.startswith("# "):
            blocos.append(("titulo", linha[2:]))
        else:
            blocos.append(("paragrafo", linha))
    return blocos


def _quebrar_linhas(
    texto: str, fonte: str, tamanho: float, largura: float, hifenizar: bool
) -> list[str]:
    """Quebra um parágrafo em linhas que cabem na largura. Opcionalmente hifeniza."""
    linhas: list[str] = []
    atual = ""
    for palavra in texto.split():
        tentativa = f"{atual} {palavra}".strip()
        if stringWidth(tentativa, fonte, tamanho) <= largura:
            atual = tentativa
            continue
        if hifenizar and len(palavra) >= 9 and palavra.isalpha():
            # tenta colocar um pedaço da palavra + "-" no fim da linha atual
            for corte in range(len(palavra) - 4, 3, -1):
                pedaco = f"{atual} {palavra[:corte]}-".strip()
                if stringWidth(pedaco, fonte, tamanho) <= largura:
                    linhas.append(pedaco)
                    atual = palavra[corte:]
                    break
            else:
                linhas.append(atual)
                atual = palavra
        else:
            if atual:
                linhas.append(atual)
            atual = palavra
    if atual:
        linhas.append(atual)
    return linhas


# ----------------------------------------------------------------------------- TXT


def gerar_txt(doc: Documento, destino: Path) -> None:
    """Grava o texto puro em UTF-8 (sem marcação de títulos)."""
    linhas = []
    for tipo, conteudo in _blocos(doc.texto):
        linhas.append(conteudo.upper() if tipo == "secao" else conteudo)
    destino.write_text("\n\n".join(linhas) + "\n", encoding="utf-8", newline="\n")


# ----------------------------------------------------------------------------- PDF com texto


def _layout_paginas(doc: Documento, largura_util: float) -> list[list[tuple[str, str]]]:
    """Distribui as linhas em páginas. Cada linha é (estilo, texto)."""
    estilos = {
        "titulo": ("Times-Bold", 14),
        "secao": ("Times-Bold", 12),
        "paragrafo": ("Times-Roman", 11),
    }
    linhas: list[tuple[str, str]] = []
    for tipo, conteudo in _blocos(doc.texto):
        fonte, tam = estilos[tipo]
        for ln in _quebrar_linhas(
            conteudo, fonte, tam, largura_util, doc.hifenizar and tipo == "paragrafo"
        ):
            linhas.append((tipo, ln))
        linhas.append(("espaco", ""))
    por_pagina = 46
    return [linhas[i : i + por_pagina] for i in range(0, len(linhas), por_pagina)]


def gerar_pdf(doc: Documento, destino: Path) -> None:
    """Gera um PDF com texto selecionável, cabeçalho repetido e numeração de páginas."""
    largura, altura = A4
    margem = 72
    paginas = _layout_paginas(doc, largura - 2 * margem)
    c = canvas.Canvas(str(destino), pagesize=A4, invariant=1)  # invariant=1: sem data variável
    c.setTitle(doc.titulo)
    c.setAuthor("Dados fictícios – projeto Assistente Jurídico RAG")
    total = len(paginas)
    for n, linhas in enumerate(paginas, start=1):
        if doc.cabecalho:
            c.setFont("Helvetica", 8)
            c.drawCentredString(largura / 2, altura - 40, doc.cabecalho)
            c.line(margem, altura - 46, largura - margem, altura - 46)
        y = altura - margem - 10
        for tipo, texto in linhas:
            if tipo == "espaco":
                y -= 6
                continue
            if tipo == "titulo":
                c.setFont("Times-Bold", 14)
                c.drawCentredString(largura / 2, y, texto)
                y -= 20
            elif tipo == "secao":
                c.setFont("Times-Bold", 12)
                c.drawString(margem, y, texto)
                y -= 16
            else:
                c.setFont("Times-Roman", 11)
                c.drawString(margem, y, texto)
                y -= 14
        c.setFont("Helvetica", 8)
        c.drawCentredString(largura / 2, 30, f"Página {n} de {total}")
        c.showPage()
    c.save()


# ----------------------------------------------------------------------------- PDF escaneado


def _fonte_ttf(tamanho: int, negrito: bool = False) -> ImageFont.ImageFont | ImageFont.FreeTypeFont:
    """Procura uma fonte TrueType comum em Linux, Windows ou macOS."""
    candidatas = (
        [
            "DejaVuSerif-Bold.ttf",
            "timesbd.ttf",
            "Times New Roman Bold.ttf",
            "LiberationSerif-Bold.ttf",
        ]
        if negrito
        else ["DejaVuSerif.ttf", "times.ttf", "Times New Roman.ttf", "LiberationSerif-Regular.ttf"]
    )
    pastas = [
        "/usr/share/fonts/truetype/dejavu",
        "/usr/share/fonts/truetype/liberation",
        "C:/Windows/Fonts",
        "/System/Library/Fonts/Supplemental",
        "/Library/Fonts",
    ]
    for pasta in pastas:
        for nome in candidatas:
            caminho = Path(pasta) / nome
            if caminho.exists():
                return ImageFont.truetype(str(caminho), tamanho)
    return ImageFont.load_default(size=tamanho)


def gerar_pdf_escaneado(doc: Documento, destino: Path, semente: int) -> None:
    """Simula um documento escaneado: imagem levemente torta, com ruído e sem camada de texto."""
    rng = random.Random(semente)
    larg_px, alt_px, margem = 1240, 1754, 110  # A4 a ~150 dpi
    f_txt, f_neg, f_tit = _fonte_ttf(22), _fonte_ttf(24, True), _fonte_ttf(30, True)

    # quebra de linhas por largura em pixels
    def quebrar(texto: str, fonte: ImageFont.ImageFont) -> list[str]:
        linhas, atual = [], ""
        for p in texto.split():
            t = f"{atual} {p}".strip()
            if fonte.getlength(t) <= larg_px - 2 * margem:
                atual = t
            else:
                linhas.append(atual)
                atual = p
        return linhas + ([atual] if atual else [])

    itens: list[tuple[ImageFont.ImageFont, str, int]] = []
    for tipo, conteudo in _blocos(doc.texto):
        fonte = {"titulo": f_tit, "secao": f_neg}.get(tipo, f_txt)
        altura_linha = {"titulo": 46, "secao": 38}.get(tipo, 33)
        for ln in quebrar(conteudo, fonte):
            itens.append((fonte, ln, altura_linha))
        itens.append((f_txt, "", 14))

    paginas: list[Image.Image] = []
    y, img, draw = alt_px, None, None
    for fonte, linha, alt_linha in itens:
        if img is None or y + alt_linha > alt_px - margem:
            if img is not None:
                paginas.append(img)
            img = Image.new("L", (larg_px, alt_px), 250)
            draw = ImageDraw.Draw(img)
            y = margem
        assert draw is not None
        draw.text((margem, y), linha, fill=rng.randint(15, 45), font=fonte)
        y += alt_linha
    if img is not None:
        paginas.append(img)

    finais = []
    for pag in paginas:
        ruido = Image.effect_noise((larg_px, alt_px), 18)
        pag = Image.blend(pag, ruido, 0.08)
        pag = pag.rotate(rng.uniform(-0.9, 0.9), fillcolor=245, resample=Image.BICUBIC)
        pag = pag.filter(ImageFilter.GaussianBlur(0.5))
        finais.append(pag.convert("RGB"))
    finais[0].save(destino, "PDF", resolution=150, save_all=True, append_images=finais[1:])
    _remover_datas_pdf(destino)


def _remover_datas_pdf(caminho: Path) -> None:
    """Troca datas de criação gravadas pelo Pillow por uma data fixa (reprodutibilidade)."""
    import re

    dados = caminho.read_bytes()
    dados = re.sub(rb"\((D:\d{14}[^)]*)\)", b"(D:20250101000000Z)", dados)
    caminho.write_bytes(dados)


# ----------------------------------------------------------------------------- DOCX


def gerar_docx(doc: Documento, destino: Path) -> None:
    """Gera um DOCX com títulos como estilos de cabeçalho (preserva a estrutura)."""
    import datetime as dt

    d = DocxDocument()
    estilo = d.styles["Normal"]
    estilo.font.name = "Times New Roman"
    estilo.font.size = Pt(11)
    secao = d.sections[0]
    if doc.cabecalho:
        secao.header.paragraphs[0].text = doc.cabecalho
        secao.header.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
    _rodape_com_paginas(secao.footer.paragraphs[0])

    for tipo, conteudo in _blocos(doc.texto):
        if tipo == "titulo":
            d.add_heading(conteudo, level=1).alignment = WD_ALIGN_PARAGRAPH.CENTER
        elif tipo == "secao":
            d.add_heading(conteudo, level=2)
        else:
            d.add_paragraph(conteudo).alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

    props = d.core_properties
    props.title = doc.titulo
    props.author = "Dados fictícios – projeto Assistente Jurídico RAG"
    props.last_modified_by = props.author
    props.created = props.modified = dt.datetime(*DATA_FIXA)
    props.revision = 1

    buffer = io.BytesIO()
    d.save(buffer)
    _regravar_zip_deterministico(buffer.getvalue(), destino)


def _rodape_com_paginas(paragrafo) -> None:  # type: ignore[no-untyped-def]
    """Insere 'Página X de Y' usando campos automáticos do Word."""
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn

    def campo(instrucao: str) -> None:
        for tipo, texto in (("begin", None), (None, instrucao), ("end", None)):
            run = paragrafo.add_run()
            if tipo:
                el = OxmlElement("w:fldChar")
                el.set(qn("w:fldCharType"), tipo)
            else:
                el = OxmlElement("w:instrText")
                el.set(qn("xml:space"), "preserve")
                el.text = texto
            run._r.append(el)

    paragrafo.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragrafo.add_run("Página ")
    campo("PAGE")
    paragrafo.add_run(" de ")
    campo("NUMPAGES")


def _regravar_zip_deterministico(conteudo: bytes, destino: Path) -> None:
    """Um DOCX é um ZIP. Regravamos com data fixa e ordem fixa para o hash não mudar."""
    with (
        zipfile.ZipFile(io.BytesIO(conteudo)) as origem,
        zipfile.ZipFile(destino, "w", zipfile.ZIP_DEFLATED) as saida,
    ):
        for nome in sorted(origem.namelist(), key=lambda n: (n != "[Content_Types].xml", n)):
            info = zipfile.ZipInfo(nome, date_time=DATA_FIXA)
            info.compress_type = zipfile.ZIP_DEFLATED
            saida.writestr(info, origem.read(nome))
