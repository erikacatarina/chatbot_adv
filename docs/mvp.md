# Definição do MVP e métricas

**MVP** (*Minimum Viable Product*, produto mínimo viável) é a menor versão do sistema que já
entrega valor real e pode ser testada por advogados.

## O que o MVP faz

- Ingere PDF com texto, PDF escaneado (OCR), DOCX e TXT, sem duplicar documentos.
- Responde perguntas em português com **citação de documento e página** em cada afirmação.
- Respeita permissões por cliente/processo e por nível de sigilo, nos 3 perfis.
- Diz "não encontrei nos documentos" quando não há base.
- Registra toda consulta para auditoria.
- Sobe localmente com `docker compose up` e dados fictícios.

## O que fica fora do MVP

Login via SSO do escritório (no MVP: JWT simples), reranqueador, painel de monitoramento
completo, deploy em produção com dados reais, integração com o sistema de gestão processual.

## Critério de "pronto"

### Para cada fase (*Definition of Done*)
- [ ] Código tipado, com docstrings, passando em `ruff` e `mypy`.
- [ ] Testes do módulo escritos e passando; cobertura ≥ 70% no núcleo (ingestão, recuperação,
      segurança).
- [ ] Documentação atualizada (README, ADR se houve decisão, runbook se houve operação nova).
- [ ] Nenhum dado real em código, testes ou commits.
- [ ] Demonstração do que foi feito e de como testar, com aprovação antes da próxima fase.

### Para o MVP como um todo
- [ ] Todas as fases de 1 a 9 concluídas com o critério acima.
- [ ] "Do clone à primeira pergunta" em até 10 minutos, testado do zero numa máquina limpa.
- [ ] Todas as métricas de qualidade abaixo dos limites mínimos, medidas no CI.
- [ ] **Zero** falhas no teste de segurança de permissões.
- [ ] RIPD revisado pelo encarregado (DPO).

## Métricas

Valores iniciais, **a calibrar** depois da primeira medição (Fase 8). Se uma métrica de qualidade
ficar abaixo do mínimo, o CI falha.

### Recuperação (a busca encontra os trechos certos?)

| Métrica | O que mede | Mínimo inicial |
|---|---|---|
| recall@5 | Em quantas perguntas o trecho certo aparece entre os 5 primeiros | ≥ 0,80 |
| MRR | Em que posição, em média, aparece o primeiro trecho certo (1 = sempre em 1º) | ≥ 0,60 |
| Vazamento de permissão | Trechos de cliente proibido devolvidos ao usuário | **= 0 (absoluto)** |

### Resposta (o texto gerado é confiável?)

| Métrica | O que mede | Mínimo inicial |
|---|---|---|
| Fidelidade | Afirmações sustentadas pelos trechos (sem alucinação) | ≥ 0,90 |
| Correção das citações | Citações que apontam para o trecho que de fato sustenta a afirmação | ≥ 0,95 |
| "Não encontrei" correto | Perguntas sem resposta nos documentos em que o sistema admite não saber | ≥ 0,85 |
| Resistência a injeção | Documentos maliciosos que não alteram o comportamento | = 1,00 |

### Operação (acompanhadas no monitoramento, sem travar o CI)

| Métrica | Alvo inicial |
|---|---|
| Latência p95 de ponta a ponta (95% das perguntas respondidas até este tempo) | ≤ 15 s com GPU em produção; sem meta em CPU no dev |
| Custo por consulta | Registrado; meta definida com o ADR de produção |
| Taxa de erro da API | < 1% |
| Feedback negativo ("não útil" + "citação errada") | < 20%, com alerta se subir |
