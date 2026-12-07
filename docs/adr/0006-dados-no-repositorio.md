# ADR-0006: Dados fictícios e legislação versionados no Git

- Status: Aceito
- Data: 2026-11-18

## Contexto

Os dados de desenvolvimento vêm de dois scripts: `scripts/gerar_dados_ficticios.py` (offline e
determinístico) e `scripts/baixar_legislacao.py` (precisa de internet; o texto das leis muda com o
tempo). A questão é se os arquivos gerados vão para o Git ou se cada pessoa os gera.

**Evidência encontrada na Fase 0:** o gerador é determinístico *dentro de um mesmo ambiente*. Mas,
ao trocar a biblioteca Pillow da versão 12 para a 13, os 2 PDFs escaneados mudaram de hash, mesmo
com o conteúdo visual igual. Ou seja: "o script gera os mesmos dados" vale só com as versões
travadas.

## Opções consideradas

1. **Não versionar; gerar sempre.** Repositório leve, mas os hashes dependem das versões
   instaladas. A legislação mudaria entre o dia em que um dev baixou e o dia em que outro baixou,
   e a avaliação (Fase 8) deixaria de ser comparável.
2. **Versionar os arquivos gerados** (~1 MB de dados fictícios e ~10 MB de legislação em texto).

## Decisão

**Opção 2.** O repositório guarda um **retrato fixo** dos dados:
- `data/sample/` é versionado. O `uv.lock` trava as versões, e qualquer pessoa pode regenerar e
  conferir que nada mudou. Um teste no CI fará essa conferência (Fase 10);
- `data/legislacao/` é versionado com o `manifesto_legislacao.csv` (URL, data e hash).
  Atualizar a legislação é uma ação deliberada: rodar o script, revisar o diff e fazer commit
  ("atualiza legislação de 2026-11"). Isso dispara a reindexação.

**Proteção:** o `.gitignore` bloqueia `data/real/` e `.env`. Dados reais **nunca** entram no
repositório. Na Fase 9, um gancho de pre-commit (uma verificação automática antes de cada commit)
vai barrar arquivos fora de `data/sample/` e `data/legislacao/`.

## Consequências

- (+) Clonar = ter exatamente os mesmos dados que o CI e os outros devs.
- (+) A avaliação compara versões do sistema sobre a mesma base.
- (−) O repositório fica ~11 MB maior. Ainda é pequeno; não precisa de Git LFS (extensão para
  arquivos grandes).
