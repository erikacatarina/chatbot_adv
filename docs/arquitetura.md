# Arquitetura

O sistema tem dois fluxos:
1. **Ingestão e indexação (offline):** prepara os documentos para a busca.
2. **Consulta (online):** responde às perguntas dos advogados.

Os dois se encontram num único banco PostgreSQL com pgvector ([ADR-0001](adr/0001-banco-de-dados.md)).

## Visão geral

```mermaid
flowchart LR
    subgraph ING["1 · Ingestão e indexação (offline)"]
        A["Upload de documento<br/>PDF · DOCX · TXT"] --> B["Leitor + OCR opcional"]
        B --> C["Limpeza<br/>cabeçalhos, rodapés, hifenização"]
        C --> D["Detector de dados pessoais<br/>+ pseudonimização opcional"]
        D --> E["Metadados herdados<br/>cliente · processo · sigilo"]
        E --> F["Chunking por estrutura"]
        F --> G["Embeddings locais<br/>bge-m3"]
    end

    subgraph DB["PostgreSQL + pgvector"]
        T1[("documentos")]
        T2[("chunks + vetores")]
        T3[("usuarios / permissoes")]
        T4[("consultas_log")]
    end

    G --> T1
    G --> T2

    subgraph CONS["2 · Consulta (online)"]
        U["Advogado"] --> FE["Streamlit"]
        FE -->|"HTTPS + token"| API["FastAPI<br/>autenticação e perfil"]
        API --> R["Recuperação híbrida<br/>vetorial + textual + RRF"]
        R -->|"filtro de permissão<br/>DENTRO do SQL"| T2
        T3 -.-> R
        R --> P["Prompt versionado<br/>trechos delimitados"]
        P --> L["Camada LLM<br/>Ollama ou API"]
        L --> V["Validação de citações"]
        V --> RESP["Resposta com citações<br/>documento, página"]
        RESP --> FE
        V --> LOG["Auditoria"]
        LOG --> T4
    end
```

## Uma pergunta, passo a passo

```mermaid
sequenceDiagram
    autonumber
    actor Adv as Advogado
    participant FE as Streamlit
    participant API as FastAPI
    participant DB as PostgreSQL
    participant LLM as Camada LLM
    Adv->>FE: digita a pergunta
    FE->>API: POST /perguntas (token)
    API->>API: valida token e perfil
    API->>DB: busca híbrida COM filtro de permissão
    DB-->>API: top-k trechos permitidos
    alt nenhum trecho relevante
        API-->>FE: "não encontrei nos documentos"
    else há trechos
        API->>LLM: prompt v1 + trechos delimitados
        LLM-->>API: resposta com citações
        API->>API: confere se cada citação está nos trechos
    end
    API->>DB: grava consultas_log
    API-->>FE: resposta + citações clicáveis
    FE-->>Adv: exibe com aviso de apoio à pesquisa
```

## Componentes e responsabilidades

| Componente | Pasta | Responsabilidade | Fase |
|---|---|---|---|
| Ingestão | `src/assistente_juridico/ingestao/` | Ler arquivos, limpar, detectar dados pessoais, garantir idempotência pelo hash | 2 |
| Indexação | `src/assistente_juridico/indexacao/` | Chunking ([ADR-0003](adr/0003-estrategia-de-chunking.md)) e embeddings ([ADR-0004](adr/0004-modelo-de-embeddings.md)) | 3 |
| Recuperação | `src/assistente_juridico/recuperacao/` | Busca híbrida com filtro de permissão no SQL | 4 |
| Geração | `src/assistente_juridico/geracao/` | Prompt versionado, interface `ProvedorLLM` ([ADR-0002](adr/0002-provedor-de-llm.md)), validação de citações | 5 |
| API | `src/assistente_juridico/api/` | Endpoints, autenticação, autorização, auditoria | 6 |
| Segurança | `src/assistente_juridico/seguranca/` | Regras de acesso e pseudonimização, compartilhadas pelos módulos | 2, 4, 6 |
| Front-end | `frontend/` | Interface; fala **só** com a API, nunca com o banco | 7 |

## Princípios de segurança

1. **Filtro antes de ranquear.** O filtro de permissão faz parte da mesma consulta SQL da busca. Se
   filtrássemos depois, um trecho proibido poderia ocupar uma das k posições, ou vazar por log,
   cache ou erro antes do filtro.
2. **Documento é dado, não instrução.** Os trechos entram no prompt delimitados, e o modelo é
   instruído a ignorar ordens contidas neles.
3. **Nenhuma citação sem origem.** Toda citação da resposta precisa apontar para um trecho
   efetivamente recuperado. Se não apontar, a resposta é bloqueada ou marcada.
4. **Menor privilégio.** O usuário de banco da aplicação lê e escreve dados, mas não altera a
   estrutura das tabelas. As migrações usam outro usuário.
5. **Rastreabilidade.** Cada resposta registra pergunta, IDs dos trechos, modelo, versão do prompt,
   latência e custo.

## Ambientes

| Ambiente | Dados | LLM | Onde |
|---|---|---|---|
| Desenvolvimento | Só fictícios (`data/sample/`) e legislação | Ollama local | Máquina do dev (Docker Compose) |
| CI | Só fictícios | `ProvedorFalso` + modelo pequeno (a decidir na Fase 8) | GitHub Actions |
| Produção | Reais | A decidir (ADR futuro) | Servidor do escritório ou nuvem (Fase 10) |
