# RIPD – Relatório de Impacto à Proteção de Dados Pessoais (RASCUNHO)

> **Rascunho técnico, não é parecer jurídico.** Elaborado pela equipe de desenvolvimento para
> subsidiar o encarregado (DPO) e a sócia responsável. Itens marcados com **[VALIDAR – DPO]**
> dependem de decisão do escritório.

- Sistema: Assistente de pesquisa interna com RAG
- Versão do documento: 0.1 (Fase 0) – 2026-11-18
- Fundamento: LGPD, art. 5º, XVII (definição de RIPD) e art. 38 (a ANPD pode exigir o relatório).
  Como uma das bases legais prováveis é o legítimo interesse, o art. 10, § 3º, também autoriza a
  ANPD a solicitá-lo.

## 1. Identificação dos agentes

| Papel | Quem | Observação |
|---|---|---|
| Controlador | O escritório de advocacia | Decide finalidade e meios do tratamento |
| Encarregado (DPO) | **[VALIDAR – DPO]** nome e contato | Art. 41 |
| Operadores | Provedor de nuvem/hospedagem e, se houver, provedor de LLM externo | Contratos com cláusulas do art. 39 – **[VALIDAR – DPO]** |
| Titulares | Clientes PF, sócios e representantes de clientes PJ, partes contrárias, testemunhas, empregados de clientes, magistrados e servidores citados, advogados do escritório (usuários) | Muitos titulares **não são clientes** e não sabem do tratamento |

## 2. Descrição do tratamento

**Natureza:** indexar documentos do acervo do escritório (peças, pareceres, contratos, decisões,
notas) para permitir busca e respostas com citação; registrar as consultas para auditoria.

**Operações:** coleta (upload interno), extração de texto, pseudonimização opcional, divisão em
trechos, geração de embeddings, armazenamento, consulta, envio de trechos ao LLM, registro em log
e eliminação.

**Escopo:** ~5.000 documentos iniciais, crescendo ~200 por mês; 20 usuários internos (3 perfis).

**Contexto:** advogados já têm acesso a esses documentos. O sistema **não** amplia quem pode ver o
quê: ele reproduz as permissões existentes por cliente e processo.

**Finalidade:** apoio à pesquisa jurídica interna, para reaproveitar teses, modelos e decisões.
**Não** inclui: decisões automatizadas sobre titulares, perfilamento de pessoas, atendimento ao
cliente final, nem treinamento de modelos com os documentos.

> ⚠️ **Ponto de atenção – tratamento posterior.** Os documentos foram produzidos para atender casos
> específicos. Reaproveitá-los numa ferramenta de pesquisa transversal é uma **nova finalidade**, e
> é preciso avaliar a compatibilidade com a finalidade original (art. 6º, I, princípio da
> finalidade). **[VALIDAR – DPO]**

## 3. Categorias de dados

| Categoria | Exemplos prováveis no acervo | Sensível? |
|---|---|---|
| Identificação | nome, CPF, RG, CTPS, OAB, endereço, telefone, e-mail | Não |
| Financeiros e patrimoniais | salários, valores de causa, dívidas, bens | Não, mas de alto risco |
| Profissionais e trabalhistas | jornada, função, histórico funcional | Não |
| Saúde | atestados e laudos em ações trabalhistas e indenizatórias | **Sim (art. 5º, II)** |
| Filiação sindical | ações trabalhistas e convenções | **Sim** |
| Dados de crianças e adolescentes | eventuais menções em ações cíveis | Regime do art. 14 |
| Antecedentes e processos | menções a processos e condenações | Não é dado sensível na LGPD, mas é alto risco |
| Dados dos usuários | login, perguntas feitas, horários | Não |

**[VALIDAR – DPO]** fazer o inventário real a partir de uma amostra do acervo, sem copiá-la para o
ambiente de desenvolvimento.

## 4. Necessidade e proporcionalidade – bases legais prováveis

| Titulares/dados | Base legal provável | Comentário |
|---|---|---|
| Dados de clientes, no atendimento ao próprio caso | Art. 7º, V (execução de contrato) e VI (exercício regular de direitos em processo) | **[VALIDAR – DPO]** |
| Dados de terceiros (partes contrárias, testemunhas) | Art. 7º, VI (exercício regular de direitos) | **[VALIDAR – DPO]** |
| Reuso transversal para pesquisa interna | Art. 7º, IX (legítimo interesse), com **teste de balanceamento (LIA)** documentado (art. 10) | Exige mínimo necessário e transparência – **[VALIDAR – DPO]** |
| Dados sensíveis | Art. 11, II, "d" (exercício regular de direitos, inclusive em contrato e em processo) | Fora desse contexto, avaliar a pseudonimização obrigatória – **[VALIDAR – DPO]** |
| Logs de uso dos advogados | Art. 7º, IX (segurança e auditoria) e, se houver, obrigação regulatória | Informar os usuários na política interna |

**Sigilo profissional:** além da LGPD, valem a inviolabilidade dos arquivos e dados do advogado
(Lei 8.906/1994, art. 7º, II) e o dever de sigilo do Código de Ética e Disciplina da OAB. Esses
deveres reforçam a necessidade de segregar o acesso por cliente. **[VALIDAR – DPO/sócia]**

**Minimização (como o sistema aplica):**
- o filtro de permissão por cliente/processo e sigilo é aplicado **dentro** da consulta;
- só os trechos necessários (top-k) vão para o LLM, nunca o documento inteiro;
- pseudonimização antes do envio a LLM externo (obrigatória se houver provedor externo);
- logs guardam os **IDs** dos trechos, não o texto completo deles.

## 5. Riscos identificados (versão inicial)

Escala: Probabilidade (P) e Impacto (I) de 1 (baixo) a 3 (alto). Risco = P × I.

| # | Risco | P | I | Risco | Medidas (seção 6) |
|---|---|---|---|---|---|
| R1 | Advogado recebe trecho de cliente/processo a que não tem acesso | 2 | 3 | **6** | M1, M2, M9 |
| R2 | Provedor de LLM externo retém ou usa os dados para treinamento | 2 | 3 | **6** | M3, M4 |
| R3 | Resposta inventa fato ou jurisprudência e isso vai para uma peça | 3 | 2 | **6** | M5, M6 |
| R4 | Injeção de prompt em documento de terceiro induz vazamento ou resposta falsa | 2 | 3 | **6** | M5, M7 |
| R5 | Logs de consulta acumulam dados pessoais em texto aberto | 3 | 2 | **6** | M8, M10 |
| R6 | Uso fora da finalidade (ex.: curiosidade sobre pessoa específica) | 2 | 2 | 4 | M9, M11 |
| R7 | Vazamento de backup ou do servidor | 1 | 3 | 3 | M12 |
| R8 | Dados reais copiados para desenvolvimento ou repositório | 1 | 3 | 3 | M13 |
| R9 | Pedido de eliminação de titular (art. 18) não consegue ser atendido no índice | 2 | 2 | 4 | M14 |

## 6. Medidas de segurança e mitigação

| # | Medida | Fase |
|---|---|---|
| M1 | Filtro de permissão no SQL da busca; teste de segurança obrigatório no CI | 4 |
| M2 | Perfis (sócio, advogado, estagiário) e níveis de sigilo (interno, restrito, confidencial) | 1, 4 |
| M3 | Provedor externo só com contrato de não retenção e não treinamento, ou modelo local | ADR-0002 |
| M4 | Pseudonimização antes de enviar ao LLM externo | 2, 5 |
| M5 | Prompt que restringe a resposta aos trechos fornecidos, com trechos delimitados como dados | 5 |
| M6 | Validação automática das citações e aviso fixo de que a resposta não substitui a análise do advogado | 5, 7 |
| M7 | Testes com documentos maliciosos (já incluídos nos dados fictícios) | 5, 8 |
| M8 | Logs estruturados sem dados pessoais em texto aberto (guardar IDs, mascarar a pergunta) | 6 |
| M9 | Trilha de auditoria completa (quem, quando, o quê) e revisão periódica | 1, 6 |
| M10 | Política de retenção dos logs com descarte automático | 10 |
| M11 | Política de uso interna, treinamento e canal para contestar respostas | 11 |
| M12 | TLS em trânsito, criptografia em repouso, backups criptografados, menor privilégio no banco | 1, 10 |
| M13 | Somente dados fictícios em dev; `.gitignore` e verificação automática antes do commit | 0, 9 |
| M14 | Rastreio de documento → chunks para eliminação completa, incluindo reindexação | 2, 3 |

## 7. Retenção e descarte (proposta)

| Item | Proposta | Status |
|---|---|---|
| Documentos e chunks | Seguem a política de guarda documental já existente no escritório; ao excluir um documento, seus chunks e vetores são apagados na mesma transação | **[VALIDAR – DPO]** |
| Logs de consulta detalhados | 12 meses; depois, só métricas agregadas e anônimas | **[VALIDAR – DPO]** |
| Feedback dos usuários | 24 meses (melhoria contínua) | **[VALIDAR – DPO]** |
| Backups | Rotação de 30 dias; exclusões propagam quando o backup expira | **[VALIDAR – DPO]** |
| Encerramento da relação com cliente | Remoção do índice em até X dias, conforme política documental | **[VALIDAR – DPO]** |

## 8. Direitos dos titulares (art. 18)

Fluxo previsto: localizar por identificador (com o mapa de pseudonimização, quando houver) →
listar documentos e chunks → corrigir ou eliminar → reindexar → registrar o atendimento.
Ressalva: a eliminação pode ser recusada nas hipóteses de conservação do art. 16 (por exemplo,
cumprimento de obrigação legal ou regulatória). Também é preciso avaliar como o dever de guarda
documental e a defesa em processos em curso interagem com o pedido. **[VALIDAR – DPO]**

## 9. Aprovação

| Papel | Nome | Data | Parecer |
|---|---|---|---|
| Encarregado (DPO) | | | |
| Sócia responsável | | | |
| Responsável técnico | | | |
