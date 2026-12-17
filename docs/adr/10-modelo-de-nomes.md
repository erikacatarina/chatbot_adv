# ADR-10: Detector de nomes – spaCy lg, lista do cadastro e filtro de forma

- Status: Aceito
- Data: 2026-12-17
- Complementa: ADR-09 (dados pessoais)

## Contexto

O ADR-09 decidiu detectar nomes de pessoas com o spaCy somado à lista do cadastro, e deixou
para um experimento a escolha entre o modelo médio (md, 42 MB) e o grande (lg, 541 MB para
baixar). O BERT LeNER-Br entraria só como referência, porque não declara licença e o arquivo
principal é pickle.

O experimento (tarefa 4b-1) mediu duas coisas:
- **Cobertura:** um nome só conta se todas as letras dele ficarem escondidas. Meio nome é
  vazamento. Mede a privacidade.
- **Falsos positivos e precisão:** o que o detector marca como pessoa sem ser. Mede a qualidade da
  resposta: se "CPC" virar "[NOME_1]", o LLM não sabe mais de qual código a peça fala.

O gabarito veio do catálogo do escritório fictício: 26 nomes em 18 dos 30 documentos, mais 12
frases difíceis escritas à mão, com 10 nomes (maiúsculas, "Santa Catarina" como pessoa,
escritório e estado, título antes do nome, quebra de linha do OCR, siglas jurídicas e outras).

## Opções consideradas

Resultado medido em 15/12/2026 (Windows, Python 3.12, spaCy 3.8.21). Relatório completo,
com os nomes perdidos e os falsos positivos de cada candidato: `docs/experimentos/nomes.md`.

| Candidato | Acervo: cobertos | Acervo: falsos positivos | Acervo: precisão | Difíceis: cobertos | Difíceis: falsos positivos | Tempo (s) |
|---|---|---|---|---|---|---|
| lista do cadastro | 20/26 | 0 | 100% | 3/10 | 0 | 0,0 |
| spaCy md | 25/26 | 40 | 38% | 8/10 | 5 | 1,4 |
| spaCy md + lista | 26/26 | 40 | 39% | 9/10 | 5 | 1,4 |
| spaCy md + lista + filtro | 26/26 | 6 | 81% | 9/10 | 1 | 1,5 |
| spaCy lg | 26/26 | 29 | 47% | 9/10 | 5 | 1,5 |
| spaCy lg + lista | 26/26 | 29 | 47% | 10/10 | 5 | 1,5 |
| spaCy lg + lista + filtro | 26/26 | 4 | 87% | 10/10 | 2 | 1,4 |
| BERT LeNER-Br (referência) | 25/26 | 5 | 88% | 10/10 | 0 | 9,9 |

## Decisão

1. **Modelo `pt_core_news_lg`.** Com lista e filtro, md e lg cobrem os 26 nomes do acervo, mas
   o md perde "JOSÉ RICARDO TAVARES" em maiúsculas: o caso de quem não está no cadastro, como a
   parte contrária no cabeçalho de uma petição. Na pseudonimização, um nome que vaza pesa mais
   do que o espaço em disco.
2. **Lista do cadastro antes do modelo** (EntityRuler, comparando em minúsculas): os nomes que o
   banco conhece (advogados e clientes pessoa física) são sempre marcados, em qualquer caixa.
3. **Filtro de forma:** depois do modelo, só fica o que tem cara de nome. Tira títulos (Sr., Dra.,
   Eng....), ignora partículas (de, da, dos...), exige duas palavras (ou uma depois de título),
   só letras com inicial maiúscula (apóstrofo e hífen valem) e não aceita mistura de palavras em
   maiúsculas com palavras normais. Derrubou os falsos positivos de 29 para 4 no acervo, sem
   perder nenhum nome.
4. **Falsos positivos restantes aceitos por enquanto:** nomes de empresa ("Padaria Pão de Ouro
   Ltda", "Mendes Prado Advocacia"), cargos e órgãos ("Juíza de Direito", "Turma Recursal") e
   títulos de seção ("RECOMENDAÇÕES PREVENTIVAS"). Esconder esses trechos a mais atrapalha pouco
   a resposta e não vaza dado. Não haverá, por ora, lista de palavras que nunca são nome.
5. **BERT LeNER-Br fica fora da produção.** Empatou com o lg + lista + filtro (25/26 e 10/10,
   88% de precisão), mas foi ~7 vezes mais lento, não declara licença e usa pickle. Ele serviu
   ao seu papel: mostrar que o modelo local está no nível de um modelo jurídico.

## Consequências

- (+) Todos os nomes do acervo e das frases difíceis cobertos, com 87% de precisão no acervo.
- (+) Roda localmente, sem enviar texto a terceiros, em ~1,5 s para os 30 documentos.
- (+) O experimento é reproduzível: `uv run --group experimento --group bert python -m
  scripts.experimentos.experimento_nomes`.
- (−) O modelo lg ocupa ~600 MB em disco e precisa ser baixado na instalação (por URL, no
  `[tool.uv.sources]`, porque os modelos do spaCy não estão no PyPI).
- (−) Licença do modelo: CC BY-SA 4.0 (atribuição; versão modificada do modelo com a mesma
  licença). Revisar antes de distribuir o modelo junto com o produto.
- (−) Limites conhecidos do filtro: recusa nomes com inicial abreviada ("José R. Tavares") e
  deixa passar cargos e títulos de seção de duas palavras.
- (−) Amostra pequena e fictícia: 26 nomes no acervo e 10 nas frases difíceis. Os números servem
  para escolher entre os candidatos, não para prometer uma taxa de acerto em documentos reais.

## Quando revisitar

- Na Fase 8, com documentos anotados mais parecidos com os reais: se a cobertura de nomes ficar
  abaixo de 100% dos nomes anotados, ou se os falsos positivos atrapalharem as respostas.
- Se surgir uma nova versão dos modelos do spaCy (que exige o spaCy correspondente), ou um modelo
  jurídico em português com licença clara e formato seguro (safetensors).
- Se o escritório decidir distribuir o modelo junto com o produto (revisar a licença).
