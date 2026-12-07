# Modelo de dados

Tudo fica num único PostgreSQL com pgvector ([ADR-0001](adr/0001-banco-de-dados.md)), dentro do
esquema `assistente`. As tabelas são criadas **somente** pelas migrações em
`migracoes/versions/`. Os modelos Python em `src/assistente_juridico/banco/modelos.py` descrevem as
mesmas tabelas, e um teste automático garante que os dois nunca divergem.

## Diagrama

```mermaid
erDiagram
    clientes ||--o{ processos : "tem"
    clientes ||--o{ documentos : "é dono de"
    processos ||--o{ documentos : "contém"
    documentos ||--o{ chunks : "dividido em"
    documentos |o--o{ documentos : "versão anterior"
    usuarios ||--o{ permissoes : "recebe"
    clientes |o--o{ permissoes : "por cliente"
    processos |o--o{ permissoes : "por processo"
    usuarios ||--o{ consultas_log : "pergunta"
    perfis ||--o{ usuarios : "define"
    perfis ||--o{ regras_sigilo : ""
    niveis_sigilo ||--o{ regras_sigilo : ""
    niveis_sigilo ||--o{ documentos : "classifica"
    areas_direito ||--o{ documentos : ""
    areas_direito ||--o{ processos : ""

    clientes {
        bigint id PK
        string codigo UK
        string nome
        string tipo_pessoa "PF ou PJ"
    }
    processos {
        bigint id PK
        string numero_cnj UK
        bigint cliente_id FK
        string area FK
    }
    documentos {
        bigint id PK
        bigint cliente_id FK
        bigint processo_id FK "mesmo cliente"
        string nivel_sigilo FK
        string sha256 UK "idempotência"
        int versao
        bool vigente
    }
    chunks {
        bigint id PK
        bigint documento_id FK "cascade"
        text texto
        string caminho_estrutural
        int pagina_inicial
        vector embedding "1024 dims, HNSW"
        tsvector texto_busca "GIN"
        string modelo_embedding
    }
    usuarios {
        bigint id PK
        string email UK
        string perfil FK
        bool ativo
    }
    permissoes {
        bigint id PK
        bigint usuario_id FK
        bigint cliente_id FK "ou"
        bigint processo_id FK "ou"
        timestamptz revogada_em
    }
    consultas_log {
        bigint id PK
        bigint usuario_id FK
        text pergunta
        bigint_array chunk_ids
        string versao_prompt
        string modelo_llm
        int latencia_ms
        string feedback
    }
    regras_sigilo {
        string perfil PK
        string nivel_sigilo PK
    }
```

Legenda: **PK** = chave primária (identifica a linha); **FK** = chave estrangeira (aponta para
outra tabela); **UK** = valor único.

## As tabelas, uma a uma

### Tabelas de referência: `perfis`, `niveis_sigilo`, `regras_sigilo`, `areas_direito`

Listas pequenas e estáveis, preenchidas pela própria migração. Ficam em tabela, e não fixas no
código, para que regras de acesso sejam **dados versionados e auditáveis**. A aplicação só tem
permissão de **ler** essas tabelas: mudar quem vê o quê exige uma nova migração, revisada.
`regras_sigilo` traduz a matriz perfil × sigilo do [ADR-0007](adr/0007-modelo-de-acesso.md).

### `clientes`

Quem contrata o escritório. **Não** guarda CPF nem CNPJ: a busca não precisa disso
(minimização, LGPD art. 6º, III). O `codigo` (ex.: `C001`) é o identificador usado pelas pessoas.

### `processos`

Sempre ligado a um cliente. O `numero_cnj` tem o formato conferido pelo banco (padrão CNJ). A
restrição única `(id, cliente_id)` existe para permitir a regra de integridade de `documentos`
descrita abaixo.

### `documentos`

Metadados de cada arquivo ingerido. O texto pesquisável fica em `chunks`. Destaques:
- **`sha256` único:** o mesmo arquivo nunca entra duas vezes (idempotência da Fase 2).
- **Versões:** uma nova versão aponta para a original (`documento_original_id`), e um índice único
  parcial garante **uma só versão vigente** por documento. O histórico fica preservado.
- **Integridade cliente × processo:** uma chave estrangeira **composta** `(processo_id, cliente_id)`
  impede, no próprio banco, ligar um documento do cliente A a um processo do cliente B. Esse erro
  de cadastro viraria vazamento de dados entre clientes, porque o documento herdaria a permissão
  errada.
- `nivel_sigilo`, `area`, `tipo_documento`, `data_documento` e `resultado` alimentam os filtros da
  busca.

### `chunks`

Os trechos, que são a unidade de busca e de citação. Cada um guarda:
- de onde veio: `documento_id`, `pagina_inicial` e `pagina_final`, `posicao_inicial` e
  `posicao_final` (caracteres), `caminho_estrutural` (ex.: `Contestação > III – TEMPO DE ESPERA`).
  É isso que permite citar;
- `embedding`: vetor de 1.024 números (bge-m3). Dimensão errada é recusada pelo banco;
- `modelo_embedding` e `versao_modelo_embedding`: com qual modelo o vetor foi gerado. Reindexar
  com outro modelo cria chunks novos, sem misturar;
- `texto_busca`: coluna **gerada automaticamente** pelo banco (`tsvector` em português), usada na
  busca por palavras. Ninguém precisa preenchê-la, e ela nunca fica desatualizada.

Apagar um documento apaga seus chunks na mesma operação (`ON DELETE CASCADE`). Assim, nenhum trecho
órfão sobra no índice quando um titular pede a eliminação (LGPD, art. 18).

### `usuarios`

Integrantes do escritório. O e-mail é guardado sempre em minúsculas (o banco confere). Usuário
desativado não é apagado, para manter a auditoria íntegra. A autenticação entra na Fase 6.

### `permissoes`

Liga um usuário a **um cliente ou a um processo**, nunca aos dois nem a nenhum (o banco confere).
Permissões não são apagadas, e sim **revogadas** (`revogada_em`). Isso responde perguntas de
auditoria como "quem tinha acesso ao processo X em março?". Índices únicos **parciais** garantem no
máximo uma permissão ativa por par e aceleram o filtro da busca, que sempre procura "permissões
ativas do usuário".

### `consultas_log`

Trilha de auditoria: pergunta, IDs dos chunks e documentos recuperados, resposta, citações,
provedor, modelo, versão do prompt, latência, tokens, custo e feedback.
- **Somente acréscimo para a aplicação:** ela insere e lê, mas **não** pode apagar nem reescrever
  respostas. Só pode atualizar as 3 colunas de feedback (privilégio por coluna).
- `chunk_ids` **não** tem chave estrangeira de propósito: o registro precisa continuar existindo
  depois de uma reindexação ou de uma eliminação.
- A pergunta será gravada já pseudonimizada (Fase 6), conforme o RIPD.

## Índices e o trade-off do HNSW

Um **índice** é uma estrutura auxiliar que acelera buscas, como o índice remissivo de um livro.
Custa espaço em disco e torna as gravações um pouco mais lentas.

| Índice | Tipo | Para quê |
|---|---|---|
| `ix_chunks_embedding_hnsw` | HNSW (cosseno) | Busca semântica: "trechos com sentido parecido com a pergunta" |
| `ix_chunks_texto_busca` | GIN | Busca por palavras: nº de processo, "art. 445", nomes de leis |
| `uq_permissoes_ativa_*` | B-tree parcial | Filtro de permissão: permissões ativas do usuário |
| `ix_documentos_cliente_id`, `ix_documentos_processo_id` | B-tree | Juntar chunks → documentos → permissões |
| `ix_documentos_filtros` | B-tree composto | Filtros por área, tipo e data |
| `ix_consultas_log_usuario_id_criado_em` | B-tree | Auditoria por usuário e período |

**Como o HNSW funciona, em uma frase:** ele monta uma rede de "vizinhos" entre os vetores, em
camadas (como um mapa com estradas, avenidas e ruas), e a busca vai saltando de vizinho em vizinho
em direção aos mais próximos da pergunta.

**O trade-off:** a busca é **aproximada**, não exata.

| Ganha | Perde |
|---|---|
| Busca em milissegundos, mesmo com milhões de vetores (a busca exata compara com todos) | Pode deixar de fora alguns vizinhos verdadeiros (recall < 100%) |
| Não precisa ser "treinado" antes, ao contrário do IVFFlat (a outra opção do pgvector) | Usa bastante memória RAM e a construção é lenta |
| Bom equilíbrio padrão (`m = 16`, `ef_construction = 64`) | Com filtro muito restritivo (ex.: usuário que vê só 1 processo), pode devolver menos resultados que o pedido |

Os parâmetros funcionam como botões de "qualidade × custo":
- **`m`** (vizinhos por nó): maior = mais preciso, mais memória;
- **`ef_construction`** (esforço ao construir): maior = índice melhor, construção mais lenta;
- **`hnsw.ef_search`** (esforço ao buscar, ajustado na consulta): maior = mais preciso, mais lento.

O último problema da tabela (filtro restritivo) é tratado na Fase 4, com as *buscas iterativas* do
pgvector 0.8+. Como alternativa, no volume do escritório, uma busca **exata** sobre os chunks já
filtrados pode ser rápida o bastante. Vamos medir antes de escolher.

## Menor privilégio no banco

| Papel | Pode | Não pode |
|---|---|---|
| `postgres` (superusuário) | Tudo. Usado só na criação do banco | Ser usado pela aplicação ou pelas migrações |
| `assistente_migracao` | Criar, alterar e remover tabelas (DDL). Dono do esquema | Ser usado pela API |
| `assistente_app` | Ler e gravar dados (DML) | Criar ou alterar tabelas; alterar regras de sigilo; apagar ou reescrever `consultas_log`; travar o banco por mais de 30 s |

Os papéis são criados por `infra/postgres/init/01-papeis.sql`, e as senhas vêm do `.env`
(`02-senhas.sh`). Os testes em `tests/integration/test_seguranca_do_banco.py` tentam cada ação
proibida e conferem que o banco recusa.
