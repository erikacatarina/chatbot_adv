# ADR-0002: Camada de LLM própria; Ollama local no desenvolvimento

- Status: Aceito para desenvolvimento. **Produção: pendente** (depende do servidor e do orçamento)
- Data: 2026-11-18

## Contexto

O LLM (o modelo de linguagem que redige a resposta) recebe a pergunta e os trechos recuperados.
Em produção, esses trechos contêm dados sigilosos de clientes. Restrições:
- todo o desenvolvimento deve ser **grátis**;
- no desenvolvimento só circulam **dados fictícios**;
- o provedor de produção ainda não foi escolhido.

## Opções consideradas

| Opção | Vantagens | Riscos |
|---|---|---|
| **A. Modelo local via Ollama** | Dado não sai do servidor; grátis; funciona offline | Exige máquina com GPU para ser rápido; modelos menores erram mais |
| **B. API externa com contrato de não retenção** | Qualidade alta; sem infraestrutura | Dado sai do escritório; depende de contrato e de transferência internacional (LGPD, art. 33) |
| **C. Planos gratuitos de APIs** | Grátis | Muitos planos gratuitos permitem usar os dados enviados para treinar modelos. **Proibido com dados reais.** |

## Decisão

1. Todo o código fala com o LLM por uma **interface própria** (`ProvedorLLM`, em
   `src/assistente_juridico/geracao/`), com implementações intercambiáveis:
   - `ProvedorOllama`: desenvolvimento e possivelmente produção;
   - `ProvedorFalso`: devolve respostas fixas, usado nos testes unitários (rápido e determinístico);
   - `ProvedorAPIExterna`: implementado só quando houver contrato.
2. **Desenvolvimento:** Ollama local com um modelo multilíngue de ~8 bilhões de parâmetros
   (candidato inicial: família Qwen3). O nome do modelo vem de variável de ambiente, nunca fixo no
   código.
3. **Produção:** a escolha entre A e B será um novo ADR, decidido **com números da avaliação
   (Fase 8)**. Critérios: qualidade no conjunto-ouro, latência, custo mensal, contrato (não
   retenção, não treinamento, localização dos dados) e parecer do encarregado (DPO).
4. Se for usada API externa, os trechos passam por **pseudonimização** antes do envio (Fase 2).

## Consequências

- (+) Trocar de provedor é trocar uma configuração, não reescrever o sistema.
- (+) Os testes não dependem de LLM real (o `ProvedorFalso` responde na hora).
- (−) Modelos locais pequenos seguem pior a regra de "citar a fonte". Por isso a **validação de
  citações** (Fase 5) é obrigatória, independentemente do provedor.
- (−) A avaliação no CI (GitHub Actions) roda sem GPU. Alternativas a decidir na Fase 8: usar um
  modelo bem pequeno no CI ou avaliar a recuperação no CI e a geração localmente.
- Cada resposta registra **provedor, modelo e versão** no log de auditoria.
