# Registros de Decisão de Arquitetura (ADRs)

Um **ADR** (*Architecture Decision Record*) é um documento curto que registra **uma** decisão
técnica importante: o contexto, as opções consideradas, o que foi escolhido e as consequências.
Serve para que alguém, daqui a um ano, entenda *por que* o sistema é como é, e não só *como* ele é.

Regras:
- ADRs não são apagados. Se uma decisão mudar, cria-se um novo ADR que **substitui** o anterior
  e o antigo recebe o status "Substituído por ADR-XX".
- Status possíveis: **Proposto** → **Aceito** → (eventualmente) **Substituído** ou **Descontinuado**.

| Nº | Decisão | Status |
|---|---|---|
| [01](01-banco-de-dados.md) | PostgreSQL + pgvector como banco único | Aceito |
| [02](02-provedor-de-llm.md) | Camada de LLM própria; Ollama local no desenvolvimento | Aceito (produção: pendente) |
| [03](03-estrategia-de-chunking.md) | Chunking por estrutura do documento, com limite de tamanho | Proposto (confirmar na Fase 3) |
| [04](04-modelo-de-embeddings.md) | BAAI/bge-m3 rodando localmente | Aceito |
| [05](05-idioma-e-convencoes.md) | Código e documentação em português | Aceito |
| [06](06-dados-no-repositorio.md) | Dados fictícios e legislação versionados no Git | Aceito |
| [07](07-modelo-de-acesso.md) | Acesso = vínculo com cliente/processo + perfil × sigilo | Aceito |
| [08](08-ingestao.md) | Ingestão: pypdf, OCR com Tesseract, texto por página no banco | Aceito |
| [09](09-dados-pessoais.md) | Dados pessoais: detecção, pseudonimização e nomes | Aceito |
| [10](10-modelo-de-nomes.md) | Detector de nomes: spaCy lg, lista do cadastro e filtro de forma | Aceito |

## Modelo para novos ADRs

```markdown
# ADR-XX: Título curto

- Status: Proposto
- Data: AAAA-MM-DD

## Contexto
O problema e as restrições.

## Opções consideradas
1. ...
2. ...

## Decisão
O que foi escolhido e por quê.

## Consequências
O que fica mais fácil, o que fica mais difícil, quando revisitar.
```
