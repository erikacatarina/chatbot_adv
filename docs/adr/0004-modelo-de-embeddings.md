# ADR-0004: BAAI/bge-m3 como modelo de embeddings, rodando localmente

- Status: Aceito
- Data: 2026-11-18

## Contexto

Um **embedding** é uma lista de números (um vetor) que representa o significado de um texto.
Textos com sentido parecido geram vetores próximos, e é assim que a busca semântica funciona.

Para gerar os embeddings, **o texto integral dos documentos passa pelo modelo**. Se o modelo fosse
uma API externa, todos os documentos do escritório sairiam do ambiente na indexação. Por isso o
modelo precisa **rodar localmente**, ser **multilíngue**, com bom desempenho em português, e ter
**licença** que permita uso comercial.

## Opções consideradas

| Modelo | Dimensões | Tamanho máx. de entrada | Observação |
|---|---|---|---|
| **BAAI/bge-m3** | 1.024 | 8.192 tokens | Multilíngue (100+ idiomas), licença MIT |
| intfloat/multilingual-e5-large | 1.024 | 512 tokens | Bom, mas entrada curta |
| paraphrase-multilingual-MiniLM-L12-v2 | 384 | 128 tokens | Muito leve e rápido; qualidade menor |
| APIs (OpenAI, Google…) | variável | variável | **Descartadas:** documentos sairiam do ambiente |

## Decisão

**BAAI/bge-m3**, executado com `sentence-transformers` na própria máquina. Motivos: suporte a
português, licença MIT, entrada longa (um artigo extenso ou uma seção inteira cabem sem corte) e
1.024 dimensões, abaixo do limite de 2.000 do índice HNSW do pgvector para o tipo `vector`.

Regras:
- vetores **normalizados** e comparados por **similaridade de cosseno**;
- cada chunk guarda `modelo_embedding` (nome) e `versao_modelo_embedding` (a revisão exata do
  repositório no Hugging Face). Vetores de modelos diferentes **nunca** são misturados numa busca;
- a revisão do modelo fica fixa na configuração (reprodutibilidade);
- `MiniLM` fica como alternativa "leve" para máquinas fracas e para o CI, se o bge-m3 for lento
  demais lá.

## Consequências

- (+) Nenhum texto sai do ambiente na indexação.
- (−) O modelo ocupa ~2 GB de RAM e o download inicial é grande. Na CPU, indexar os 30 documentos
  fictícios leva poucos minutos; os ~5 mil reais levam algumas horas (uma vez só). Com GPU, cai
  muito.
- (−) Trocar de modelo = **reindexar tudo**. O comando de reindexação é requisito da Fase 3.
- **Revisitar** se a avaliação (Fase 8) mostrar recall baixo em perguntas jurídicas. Opções nesse
  caso: reranqueador (*reranker*) ou ajuste fino (*fine-tuning*).
