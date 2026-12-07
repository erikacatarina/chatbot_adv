# Assistente Jurídico com RAG

Assistente de **pesquisa interna** para advogados de um escritório: responde perguntas sobre os
documentos do próprio escritório (peças, pareceres, contratos-modelo, decisões, notas internas)
**sempre citando o documento e o trecho de origem**. Não é um robô de consultoria ao cliente final.

> Status: **Fase 1 – banco de dados e migrações.** O banco sobe com Docker e as tabelas são
> criadas pelas migrações. Ainda não há ingestão, busca nem API.

## Requisitos não negociáveis

1. **LGPD e sigilo profissional** – cada usuário só recupera trechos de documentos que pode ver.
   Nenhum dado real de cliente no ambiente de desenvolvimento.
2. **Rastreabilidade** – pergunta, trechos, resposta e versões de modelo/prompt ficam registrados.
3. **Reprodutibilidade** – clonar, rodar um comando e ter o sistema com dados fictícios.
4. **Qualidade medida** – testes de código e avaliação automática das respostas no CI.
5. **Documentação** suficiente para outra pessoa operar o projeto sozinha.

## Como começar (por enquanto)

Pré-requisitos: Python 3.12+, [uv](https://docs.astral.sh/uv/) e Docker.

```bash
uv sync                          # cria o ambiente e instala as dependências
cp .env.example .env             # depois edite o .env e troque as senhas
docker compose up -d db          # sobe o PostgreSQL + pgvector (porta 5432, só local)
uv run alembic upgrade head      # cria as tabelas (migrações)
uv run pytest                    # roda os testes (os de integração sobem um banco descartável)
uv run ruff check .              # verifica estilo e erros comuns
uv run mypy                      # verifica os tipos
```

Dados de desenvolvimento:

```bash
uv run python -m scripts.gerar_dados_ficticios   # (re)gera os 30 documentos fictícios
uv run python -m scripts.baixar_legislacao       # baixa a legislação (precisa de internet)
```

## Estrutura do repositório

```
src/assistente_juridico/   código do sistema (pacote Python)
  ingestao/                leitura de arquivos, limpeza, detecção de dados pessoais
  indexacao/               chunking e geração de embeddings
  recuperacao/             busca híbrida com filtro de permissão
  geracao/                 prompt, chamada ao LLM, validação de citações
  api/                     FastAPI: endpoints, autenticação, auditoria
  seguranca/               controle de acesso e pseudonimização
  banco/                   modelos das tabelas (SQLAlchemy)
migracoes/                 migrações versionadas do banco (Alembic)
frontend/                  interface Streamlit (só conversa com a API)
prompts/                   prompts de sistema versionados (v1.md, v2.md...)
tests/unit/                testes rápidos, sem banco
tests/integration/         testes com banco real em container
tests/eval/                conjunto-ouro e avaliação da qualidade das respostas
scripts/                   utilitários de desenvolvimento (dados fictícios, legislação)
data/sample/               SOMENTE dados fictícios
data/legislacao/           legislação pública (Planalto)
docs/                      arquitetura, ADRs, LGPD, definição do MVP
infra/                     scripts de inicialização do banco e implantação
compose.yaml               serviços locais (por enquanto, só o banco)
```

## Documentação

- [Arquitetura](docs/arquitetura.md)
- [Modelo de dados](docs/modelo-de-dados.md)
- [Decisões de arquitetura (ADRs)](docs/adr/README.md)
- [Definição do MVP e métricas](docs/mvp.md)
- [RIPD – Relatório de Impacto à Proteção de Dados (rascunho)](docs/lgpd/ripd.md)
- [Dados de desenvolvimento](data/README.md)
