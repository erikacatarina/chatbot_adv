# ADR-0005: Código e documentação em português

- Status: Aceito
- Data: 2026-11-18

## Contexto

O plano pede nomes em português **ou** inglês, de forma consistente. O domínio é o Direito
brasileiro, a equipe fala português e muitos termos não têm tradução fiel ("acórdão", "embargos",
"tutela de urgência", "procuração ad judicia").

## Decisão

- **Português** para tudo que é do projeto: nomes de módulos, funções, variáveis, classes, tabelas
  e colunas do banco, docstrings, comentários, documentação e mensagens de commit.
- **Sem acentos nem cedilha em identificadores** (`permissao`, `nivel_sigilo`, `acordao`). O Python
  aceita acentos, mas eles causam problemas em bancos, terminais e buscas.
- **Termos técnicos consagrados ficam em inglês** quando não há equivalente usual: `chunk`,
  `embedding`, `token`, `prompt`, `hash`, `cache`, `endpoint`.
- Estilo Python: `snake_case` para funções e variáveis, `PascalCase` para classes, constantes em
  `MAIUSCULAS`, tipos em todas as funções públicas.
- Commits seguem o padrão *Conventional Commits* com descrição em português:
  `feat(ingestao): leitor de DOCX`, `fix(recuperacao): filtro de sigilo`.

## Consequências

- (+) Código lido como linguagem do negócio: `filtrar_por_permissao(usuario, processo)`.
- (−) Bibliotecas e mensagens de erro continuam em inglês. A mistura é inevitável e aceitável.
