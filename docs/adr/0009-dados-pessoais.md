# ADR-09: Dados pessoais – detecção, pseudonimização e nomes de pessoas

- Status: Aceito
- Data: 2026-12-14

## Contexto

Os documentos do escritório trazem dados pessoais de clientes e de terceiros. No acervo
fictício há CPF, RG, telefone, CEP, e-mail, números de processo, OAB e nomes de pessoas
(clientes, partes contrárias, testemunhas, peritos e os próprios advogados).

O requisito nº 1 (LGPD e sigilo profissional) pede um detector de dados pessoais,
com a opção de pseudonimizar antes de indexar ou antes de enviar o texto a um LLM externo.

Para isso, vamos à LGPD: dado pessoal é a informação relacionada a pessoa natural identificada ou
identificável (art. 5º, I). A anonimização faz o dado perder a associação com o indivíduo
(art. 5º, XI), e o dado anonimizado deixa de ser dado pessoal, salvo se a anonimização puder ser
revertida (art. 12). A pseudonimização também tira essa associação, mas pode ser revertida com
uma informação adicional mantida separadamente pelo controlador, em ambiente controlado e
seguro (art. 13, § 4º).

O sistema precisa devolver ao advogado autorizado a resposta com os dados reais. Isso exige
reversão: no nosso caso, a técnica é a pseudonimização. Hoje o LLM roda localmente (ADR-02).

## Opções consideradas

### 1. O que detectar
1. **Oito identificadores, cada um com o seu tipo:** CPF, CNPJ, RG, e-mail, telefone, CEP,
   número de processo (CNJ) e OAB, além dos nomes de pessoas. Detectar não obriga a esconder:
   uma política decide, para cada destino, o que pseudonimizar.
2. Só a lista do plano original: CPF, RG, e-mail, telefone, número de processo e nomes.

### 2. Quando pseudonimizar
1. **Guardar e indexar o texto original; pseudonimizar só quando o texto sair do ambiente**,
   por exemplo antes de um LLM externo.
2. Pseudonimizar antes de indexar. Protege num vazamento do banco, mas mostra "[NOME_1]" ao
   próprio advogado, quebra a busca por número de processo e obriga a guardar a tabela de
   correspondência (ponto sensível).

### 3. Nomes de pessoas
1. Lista de pessoas do cadastro (clientes pessoa física e usuários): não erra quem está
   cadastrado, mas não acha partes contrárias, testemunhas e peritos, que não estão no banco.
2. spaCy `pt_core_news` (md: 42 MB; lg: 568 MB): licença CC BY-SA 4.0, roda em CPU, treinado
   em notícias e Wikipédia (WikiNER).
3. BERT treinado no LeNER-Br (433 MB): domínio jurídico, mas sem licença declarada no modelo e
   nos dados de treino, e com o arquivo principal em formato pickle.

## Decisão tomada

- Detectar os oito identificadores com o seu tipo, por regex. CPF, CNPJ e número CNJ são
  validados pelo dígito verificador, para descartar números que só têm o formato. O RG não tem
  dígito verificador nacional: é reconhecido pelo formato e pela palavra "RG" antes do número.
- Guardar e indexar o texto original. O acesso continua controlado pelo ADR-07.
- Pseudonimização reversível: cada dado vira um marcador (`[CPF_1]`, `[NOME_2]`) e a tabela
  de correspondência fica só na memória do processamento: não vai para o LLM nem é gravada em
  disco.
- Nomes: spaCy somado à lista do cadastro. A escolha entre md e lg sai de um experimento nos
  30 documentos fictícios, com o catálogo como gabarito, comparando: só a lista, spaCy md,
  spaCy lg, spaCy lg + lista e, apenas como referência, o BERT LeNER-Br (que não vai para
  produção).
- Condição: nenhum provedor de LLM externo é ligado antes de o detector de nomes ser medido e
  aprovado.
- Código em `src/assistente_juridico/seguranca/`, usado pela ingestão (marca
  `contem_dados_pessoais`) e, na Fase 5, pela geração da resposta.

## Consequências

- (+) O advogado autorizado vê os dados reais, e a busca por número de processo funciona.
- (+) Um único detector atende à ingestão e à geração.
- (+) Só licenças permissivas em produção.
- (−) O banco guarda os dados reais: a proteção vem do controle de acesso (ADR-07), da
  segurança do servidor e do RIPD, e não da pseudonimização.
- (−) Dado pseudonimizado continua sendo dado pessoal (arts. 12 e 13, § 4º): o RIPD também
  vale para ele.
- (−) Limitações conhecidas: e-mail que o OCR leu sem o "@" não é detectado; nomes fora do
  cadastro dependem da qualidade do modelo, que não foi treinado em textos jurídicos.
- Revisitar antes de ligar um LLM externo, ou se o experimento mostrar uma diferença grande
  para o BERT, vale considerar treinar um modelo próprio a partir do BERTimbau,
  que é MIT, com os dados anotados mais à frente.