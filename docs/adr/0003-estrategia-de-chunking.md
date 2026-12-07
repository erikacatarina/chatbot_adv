# ADR-0003: Chunking por estrutura do documento, com limite de tamanho

- Status: **Proposto** (confirmar com medição na Fase 3)
- Data: 2026-11-18

## Contexto

**Chunking** é dividir cada documento em trechos menores (os *chunks*). É sobre eles que a busca
funciona e é deles que vêm as citações. Trechos grandes demais diluem o assunto e tornam a citação
vaga. Trechos pequenos demais perdem o contexto: um inciso sozinho não diz de que artigo é.

Os textos jurídicos são muito estruturados:
- **peças e decisões** têm seções ("DOS FATOS", "DO DIREITO", "Fundamentação", "Dispositivo");
- **contratos** têm cláusulas;
- **leis** têm artigos, parágrafos e incisos, organizados em títulos e capítulos.

## Opções consideradas

1. **Tamanho fixo com sobreposição:** por exemplo, 400 tokens, repetindo 60 entre trechos
   vizinhos. Simples e previsível, mas corta cláusulas e artigos no meio.
2. **Por estrutura:** um trecho por seção, cláusula ou artigo. Respeita as unidades de sentido do
   Direito e gera citações naturais ("Cláusula 4ª", "art. 445, § 1º"), mas os tamanhos variam
   muito.

## Decisão (proposta)

**Opção 2, com limite de tamanho:**
- divide por seção, cláusula ou artigo, usando os títulos detectados na ingestão;
- se uma unidade passar de ~500 tokens, é subdividida por parágrafos, com sobreposição;
- unidades muito curtas (menos de ~50 tokens) são unidas à vizinha da mesma seção;
- todo chunk carrega o **caminho estrutural**, por exemplo
  `CLT > Título III > Capítulo I > art. 235-C, § 8º` ou `Contestação > III – TEMPO DE ESPERA`.
  Esse caminho entra também no início do texto que vira embedding, para não perder o contexto.

**Validação na Fase 3:** comparar as opções 1 e 2 no conjunto-ouro (recall@k e MRR). Se a diferença
for pequena, ficamos com a mais simples.

## Consequências

- (+) Citações precisas, no formato que o advogado já usa.
- (+) Leis: a pergunta "o que diz o art. 445 do CC?" cai exatamente num chunk.
- (−) Depende de detectar bem os títulos. Documentos escaneados ou mal formatados caem
  automaticamente no modo de tamanho fixo.
- Toda mudança de estratégia exige **reindexar** (o comando para isso entra na Fase 3).
