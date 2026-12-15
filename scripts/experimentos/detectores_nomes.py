"""Os candidatos do experimento de nomes: cada um recebe um texto e devolve onde achou pessoas.

As bibliotecas dos modelos são importadas dentro das funções. Assim, este arquivo pode ser
testado sem o spaCy e sem o BERT instalados.
"""

from collections.abc import Callable

from scripts.experimentos.gabarito_nomes import CADASTRO, Trecho, mencoes

Detector = Callable[[str], list[Trecho]]

MODELO_BERT = "pierreguillou/ner-bert-base-cased-pt-lenerbr"
TITULOS = {"sr.", "sra.", "srta.", "dr.", "dra.", "eng.", "prof.", "profa."}
PARTICULAS = {"de", "da", "do", "dos", "das", "e"}


def parece_nome(trecho: str) -> bool:
    """Filtro de forma: descarta o que o modelo chamou de pessoa, mas não tem cara de nome."""
    palavras = trecho.split()
    depois_de_titulo = False
    while palavras and palavras[0].lower() in TITULOS:
        palavras = palavras[1:]
        depois_de_titulo = True
    nomes = [p for p in palavras if p.lower() not in PARTICULAS]
    if len(nomes) < (1 if depois_de_titulo else 2):
        return False
    if not all(p[0].isupper() and p.replace("'", "").replace("-", "").isalpha() for p in nomes):
        return False
    maiusculas = [p.isupper() for p in nomes]
    return all(maiusculas) or not any(maiusculas)


def detector_lista() -> Detector:
    """Só a lista do cadastro: acha quem está no banco, escrito de qualquer jeito."""

    def detectar(texto: str) -> list[Trecho]:
        return mencoes(texto, CADASTRO)

    return detectar


def detector_spacy(modelo: str, *, com_lista: bool = False, com_filtro: bool = False) -> Detector:
    """Um modelo do spaCy; opcionalmente, somado à lista do cadastro e ao filtro de forma."""
    import spacy

    nlp = spacy.load(modelo)
    if com_lista:
        regua = nlp.add_pipe("entity_ruler", before="ner", config={"phrase_matcher_attr": "LOWER"})
        regua.add_patterns([{"label": "PER", "pattern": nome} for nome in CADASTRO])

    def detectar(texto: str) -> list[Trecho]:
        trechos = [(e.start_char, e.end_char) for e in nlp(texto).ents if e.label_ == "PER"]
        if com_filtro:
            trechos = [(i, f) for i, f in trechos if parece_nome(texto[i:f])]
        return trechos

    return detectar


def detector_bert() -> Detector | None:
    """Referência que não vai para produção: BERT treinado em textos jurídicos (LeNER-Br).

    Devolve None se o grupo "bert" não estiver instalado.
    """
    try:
        from transformers import AutoTokenizer, pipeline
    except ImportError:
        return None

    tokenizador = AutoTokenizer.from_pretrained(MODELO_BERT, model_max_length=512)
    ner = pipeline(
        "token-classification",
        model=MODELO_BERT,
        tokenizer=tokenizador,
        aggregation_strategy="simple",
        stride=128,
    )

    def detectar(texto: str) -> list[Trecho]:
        return [(e["start"], e["end"]) for e in ner(texto) if e["entity_group"] == "PESSOA"]

    return detectar
