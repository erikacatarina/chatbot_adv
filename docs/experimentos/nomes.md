# Experimento: detector de nomes de pessoas (tarefa 4b, ADR-09)

- Data: 15/12/2026
- Ambiente: Python 3.12.16 (Windows); spacy 3.8.21, transformers 5.27.1, torch 2.15.0
- Acervo: 30 documentos; frases difíceis: 12
- Como reproduzir: `uv run --group experimento --group bert python -m scripts.experimentos.experimento_nomes`

## Resultado

| Candidato | Acervo: nomes cobertos | Acervo: falsos positivos | Acervo: precisão | Difíceis: nomes cobertos | Difíceis: falsos positivos | Tempo (s) |
|---|---|---|---|---|---|---|
| lista do cadastro | 20/26 | 0 | 100% | 3/10 | 0 | 0.0 |
| spaCy md | 25/26 | 40 | 38% | 8/10 | 5 | 1.4 |
| spaCy md + lista | 26/26 | 40 | 39% | 9/10 | 5 | 1.4 |
| spaCy md + lista + filtro | 26/26 | 6 | 81% | 9/10 | 1 | 1.5 |
| spaCy lg | 26/26 | 29 | 47% | 9/10 | 5 | 1.5 |
| spaCy lg + lista | 26/26 | 29 | 47% | 10/10 | 5 | 1.5 |
| spaCy lg + lista + filtro | 26/26 | 4 | 87% | 10/10 | 2 | 1.4 |
| BERT LeNER-Br (referência) | 25/26 | 5 | 88% | 10/10 | 0 | 9.9 |

Nome coberto: todas as letras do nome ficaram dentro de um trecho marcado.
Falso positivo: trecho marcado como pessoa que não é nome de pessoa.

## Detalhes por candidato

### lista do cadastro

- Nomes perdidos: D001: Marcos Vinícius Albuquerque; D006: José Ricardo Tavares; D007: José Ricardo Tavares; D008: José Ricardo Tavares; D010: Antônio Carlos Ribeiro Neto; D011: Antônio Carlos Ribeiro Neto; difícil 1: JOSÉ RICARDO TAVARES; difícil 5: Marcos Vinícius Albuquerque; difícil 7: Antônio Carlos Ribeiro Neto; difícil 7: Ana Paula dos Santos Lima; difícil 8: Tavares; difícil 11: Helena Vasconcelos Prado; difícil 12: Ana Paula D'Ávila Rocha
- Falsos positivos mais comuns: nenhum

### spaCy md

- Nomes perdidos: D012: Camila Teixeira Brandão; difícil 1: JOSÉ RICARDO TAVARES; difícil 2: MARIA APARECIDA FONTES
- Falsos positivos mais comuns: CPC (9x); § 8º (3x); PEDIDO (3x); CPF 794.026.542-32 (3x); RAZÃO SOCIAL (3x); Mendes Prado Advocacia (2x); CPF (2x); Presentes (2x); CNPJ (2x); Brasa Forte (1x)

### spaCy md + lista

- Nomes perdidos: difícil 1: JOSÉ RICARDO TAVARES
- Falsos positivos mais comuns: CPC (9x); § 8º (3x); PEDIDO (3x); CPF 794.026.542-32 (3x); RAZÃO SOCIAL (3x); Mendes Prado Advocacia (2x); CPF (2x); Presentes (2x); CNPJ (2x); Brasa Forte (1x)

### spaCy md + lista + filtro

- Nomes perdidos: difícil 1: JOSÉ RICARDO TAVARES
- Falsos positivos mais comuns: RAZÃO SOCIAL (3x); Mendes Prado Advocacia (2x); Brasa Forte (1x); SENHOR DOUTOR (1x)

### spaCy lg

- Nomes perdidos: difícil 2: MARIA APARECIDA FONTES
- Falsos positivos mais comuns: CPC (9x); VALOR (3x); CPF (2x); DANOS (1x); Padaria Pão de Ouro Ltda (1x); Assistente da Ré PARECER DO ASSISTENTE TÉCNICO DA RÉ Processo (1x); Objeto Avaliar (1x); Reclamante (1x); Intervalo (1x); Presentes (1x)

### spaCy lg + lista

- Nomes perdidos: nenhum
- Falsos positivos mais comuns: CPC (9x); VALOR (3x); CPF (2x); DANOS (1x); Padaria Pão de Ouro Ltda (1x); Assistente da Ré PARECER DO ASSISTENTE TÉCNICO DA RÉ Processo (1x); Objeto Avaliar (1x); Reclamante (1x); Intervalo (1x); Presentes (1x)

### spaCy lg + lista + filtro

- Nomes perdidos: nenhum
- Falsos positivos mais comuns: Padaria Pão de Ouro Ltda (1x); Objeto Avaliar (1x); Turma Recursal (1x); RECOMENDAÇÕES PREVENTIVAS (1x); Mendes Prado Advocacia (1x); Juíza de Direito (1x)

### BERT LeNER-Br (referência)

- Nomes perdidos: D023: Érika Santa Catarina
- Falsos positivos mais comuns: Lopes & Freitas (1x); jo (1x); se.tavares.ficticio (1x); mari (1x); a.fontes.ficticia (1x)
