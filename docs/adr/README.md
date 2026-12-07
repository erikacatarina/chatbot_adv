# Registros de Decisão de Arquitetura (ADRs)

Um **ADR** (*Architecture Decision Record*) é um documento curto que registra **uma** decisão
técnica importante: o contexto, as opções consideradas, o que foi escolhido e as consequências.
Serve para que alguém, daqui a um ano, entenda *por que* o sistema é como é, e não só *como* ele é.

Regras:
- ADRs não são apagados. Se uma decisão mudar, cria-se um novo ADR que **substitui** o anterior
  e o antigo recebe o status "Substituído por ADR-XXXX".
- Status possíveis: **Proposto** → **Aceito** → (eventualmente) **Substituído** ou **Descontinuado**.

| Nº | Decisão | Status |
|---|---|---|
| [0001](0001-banco-de-dados.md) | PostgreSQL + pgvector como banco único | Aceito |
| [0002](0002-provedor-de-llm.md) | Camada de LLM própria; Ollama local no desenvolvimento | Aceito (produção: pendente) |
| [0003](0003-estrategia-de-chunking.md) | Chunking por estrutura do documento, com limite de tamanho | Proposto (confirmar na Fase 3) |
| [0004](0004-modelo-de-embeddings.md) | BAAI/bge-m3 rodando localmente | Aceito |
| [0005](0005-idioma-e-convencoes.md) | Código e documentação em português | Aceito |
| [0006](0006-dados-no-repositorio.md) | Dados fictícios e legislação versionados no Git | Aceito |
| [0007](0007-modelo-de-acesso.md) | Acesso = vínculo com cliente/processo + perfil × sigilo | Aceito |
| [0008](0008-ingestao.md) | Ingestão: pypdf, OCR com Tesseract, texto por página no banco | Aceito |

## Modelo para novos ADRs

```markdown
# ADR-XXXX: Título curto

- Status: Proposto
- Data: AAAA-MM-DD

## Contexto
O problema e as restrições.

## Opções consideradas
1. ...
2. ...

## Decisão
O que foi escolhido e por quê (2–3 frases).

## Consequências
O que fica mais fácil, o que fica mais difícil, quando revisitar.
```
