# ADR-0008: Ingestão – pypdf, OCR com Tesseract e texto por página no banco

- Status: Aceito
- Data: 2026-12-07

## Contexto da Fase 2

A Fase 2 precisa transformar os arquivos do escritório (PDF com texto, PDF escaneado, DOCX e
TXT) em texto limpo, registrado no banco, para que a Fase 3 divida esse texto em chunks com a
página de origem (é isso que permite citar "documento, página").

Restrições: tudo roda localmente (os documentos não saem do ambiente), as ferramentas precisam
ter licença que permita uso comercial e o processo precisa ser repetível: ler o mesmo arquivo
duas vezes não pode duplicar nada (idempotência pelo SHA-256, ADR-0006 e Fase 1).

## Opções consideradas

### 1. Biblioteca para ler PDF
1. **pypdf**: feita só em Python, instala sem complicação no Windows, licença BSD (permissiva).
   Um pouco mais lenta, o que não pesa no volume atual de dados.
2. **PyMuPDF**: mais rápida e precisa, mas com licença AGPL. Oferecer o sistema a terceiros
   pode obrigar a abrir todo o código. Risco jurídico desnecessário.

### 2. OCR para PDFs escaneados
1. **Tesseract**: o OCR gratuito mais usado, com modelo de português (`por`), licença Apache 2.0.
   Exige instalar um programa no sistema operacional.
2. Deixar o OCR para depois: os PDFs escaneados ficariam sem texto e geraria complexidade a mais.

### 3. Onde vai ficar guardado o texto extraído dos documentos?
1. **Tabela nova `paginas_documento`**: uma linha por página, com o texto limpo e o método de
   extração (texto ou OCR). A Fase 3 lê do banco, sem repetir a leitura nem o OCR.
2. Não guardar: o texto seria extraído de novo a cada reindexação.

## Decisão

- **pypdf** lê os PDFs com texto e também **extrai a imagem** das páginas escaneadas.
- **Tesseract** (via a biblioteca `pytesseract`, idioma `por`) faz o OCR dessas imagens. Uma
  página é tratada como escaneada quando o pypdf não encontra texto nela.
- O OCR é **opcional**: se o Tesseract não estiver instalado, o documento fica com
  `status_ingestao = 'pendente'` e é processado numa próxima execução. Os testes de OCR são
  pulados (skip), não falham.
- **python-docx** lê os DOCX e a biblioteca padrão do Python lê os TXT.
- Todos os leitores seguem a mesma **interface comum**: recebem um arquivo e devolvem a lista de
  páginas (número, texto, método de extração).
- O texto limpo de cada página vai para a tabela **`paginas_documento`**, criada pela migração
  0004, com `ON DELETE CASCADE` a partir de `documentos` (LGPD, art. 18: apagar o documento
  apaga o texto extraído).

## Consequências

Positivas
- A Fase 3 trabalha só com dados do banco, e reindexar não repete o OCR, que é lento.
- Cada página guarda o método de extração: dá para saber quais textos vieram de OCR e,
  portanto, podem ter erros de leitura.
- Licenças permissivas em todas as ferramentas.

Negativas
- Quem desenvolve precisa instalar o Tesseract para testar o OCR (passo documentado no
  README).
- O texto extraído é uma segunda cópia do conteúdo dos documentos no banco: entra no RIPD
  com as mesmas regras de acesso e retenção dos documentos.
- Revisitar se o volume crescer muito (OCR em lote, em segundo plano) ou se a qualidade do
  Tesseract em documentos reais for insuficiente.