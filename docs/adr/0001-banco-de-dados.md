# ADR-0001: PostgreSQL + pgvector como banco único

- Status: Aceito
- Data: 2026-11-18

## Contexto

O sistema precisa guardar quatro coisas: **metadados** dos documentos (cliente, processo,
sigilo), **permissões** (quem vê o quê), **vetores** (embeddings dos trechos) e **logs de
auditoria**. A regra mais importante do projeto é que o filtro de permissão seja aplicado
**dentro** da consulta de busca, antes de ranquear os resultados.

Volume estimado:
- ~5.000 documentos iniciais × ~50 trechos (chunks) = **~250 mil vetores**;
- crescimento de ~200 documentos/mês ≈ +10 mil vetores/mês;
- 1.024 dimensões × 4 bytes ≈ 4 KB por vetor → **~1 GB de vetores** no início (metade disso com
  `halfvec`, que usa números de 2 bytes).

## Opções consideradas

1. **PostgreSQL + extensão pgvector** (tudo num banco só).
2. **PostgreSQL para metadados + banco vetorial separado** (Qdrant, Milvus, Weaviate, Pinecone…).
3. **Só um banco vetorial**, guardando metadados como "payload".

## Decisão

**Opção 1.** Neste volume, o pgvector com índice HNSW atende com folga. O ganho decisivo é de
segurança: o filtro de permissão, a busca vetorial e a busca textual ficam numa **única consulta
SQL**, com `JOIN` na tabela de permissões. Isso torna impossível "esquecer" de filtrar.

### Por que não um banco vetorial separado

- **Sincronização de permissões:** as permissões viveriam no Postgres e os vetores em outro
  lugar. Toda mudança de acesso (por exemplo, um advogado que sai de um processo) teria de ser
  replicada. Uma falha nessa cópia vira vazamento de dados entre clientes.
- **Mais superfície de risco (LGPD):** dois lugares guardando trechos de documentos sigilosos
  significam dois controles de acesso, dois backups e duas políticas de retenção.
- **Busca híbrida nativa:** o Postgres já tem busca textual (`tsvector`, com dicionário em
  português). A busca por "nº de processo" ou "art. 445" funciona sem outra ferramenta.
- **Transações:** documento, chunks e vetores são gravados juntos ou nenhum é (atomicidade).
  Com dois bancos, uma falha no meio deixa os dois inconsistentes.
- **Custo e operação:** um único serviço para subir no Docker, monitorar e fazer backup. Tudo
  grátis e local.

## Consequências

- (+) Uma consulta, um backup, um controle de acesso.
- (+) Possibilidade de usar **RLS (Row Level Security)**, as regras de acesso por linha do próprio
  Postgres, como segunda camada de defesa (avaliar na Fase 4).
- (−) O índice HNSW consome memória RAM; ele precisa caber na memória do servidor para ter boa
  velocidade (~1–2 GB neste volume).
- (−) Filtrar antes de buscar pode reduzir a qualidade da busca aproximada quando o filtro é muito
  restritivo. A versão 0.8 do pgvector trouxe as "buscas iterativas" para mitigar isso. Vamos
  medir na Fase 4.
- **Revisitar se:** passarmos de ~10 milhões de vetores, ou se a latência p95 da busca (o tempo
  dentro do qual ficam 95% das buscas) passar de 500 ms com o índice em memória.

Imagem Docker: `pgvector/pgvector` com tag fixa de versão (definida na Fase 9).
