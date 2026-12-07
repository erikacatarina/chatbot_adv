# Dados de desenvolvimento

> **Nenhum dado real de cliente entra neste repositório.** Tudo em `data/sample/` é inventado,
> e tudo em `data/legislacao/` é legislação pública.

## Como gerar

```bash
uv sync                                    # instala as dependências
uv run python -m scripts.gerar_dados_ficticios   # cria data/sample/ (offline, ~10 s)
uv run python -m scripts.baixar_legislacao       # baixa data/legislacao/ (precisa de internet)
```

O gerador é **determinístico** (seed = 42): rodar de novo produz arquivos idênticos,
com o mesmo hash SHA-256.

## `data/sample/` – escritório fictício "Santa Catarina Advogados Associados"

| Arquivo | Conteúdo |
|---|---|
| `documentos/` | 30 documentos: 13 PDF com texto, 2 PDF escaneados (só imagem), 10 DOCX, 5 TXT |
| `manifesto.csv` | Metadados de cada documento (cliente, processo, área, sigilo, origem, resultado, hash…) |
| `clientes.csv` | 5 clientes fictícios (4 empresas, 1 pessoa física) |
| `processos.csv` | 6 processos fictícios com número no padrão CNJ |

### Clientes e processos

| Cliente | Área | Processos |
|---|---|---|
| C001 Padaria Pão de Ouro | Cível | P001 – vício em forno industrial (autora) |
| C002 Transportadora Rota Sul | Trabalhista | P002 – horas extras/tempo de espera de motorista; P003 – acúmulo de função |
| C003 Construtora Horizonte Azul | Tributário | P004 – anulatória de ISS; P005 – embargos à execução fiscal de PIS/COFINS |
| C004 Maria Aparecida Fontes (PF) | Cível | P006 – negativação indevida (JEC) |
| C005 TechNova Sistemas | Contratos | sem processo – contrato SaaS (v1 e v2) e parecer LGPD |
| (sem cliente) | Todas | contratos-modelo, notas internas e parecer padrão |

### Níveis de sigilo

- `interno` – qualquer perfil com vínculo no cliente/processo (documentos sem cliente: todos)
- `restrito` – sócios e advogados com permissão no cliente/processo
- `confidencial` – sócios e advogados da equipe do processo; estagiário nunca

### Casos de teste embutidos de propósito

| Situação | Onde | Serve para testar |
|---|---|---|
| CPF, RG, CNPJ, telefone, e-mail, nº de processo (formatos válidos, números falsos) | `contem_dados_pessoais = True` | Detector de dados pessoais / pseudonimização |
| Cabeçalho repetido e "Página X de Y" | `cabecalho_repetido = True` | Limpeza na ingestão |
| Palavras quebradas com hífen no fim da linha | `hifenizado = True` | Limpeza na ingestão |
| PDF sem camada de texto | `formato = pdf_escaneado` (D003, D018) | OCR |
| Duas versões do mesmo contrato | D021 → D022 (`documento_anterior`) | Versionamento e idempotência |
| Injeção de prompt escondida | `malicioso = True` (D005, D030) | Guardrails da geração |
| Decisões favoráveis, desfavoráveis e parciais | coluna `resultado` | Filtros e perguntas de avaliação |

Os fatos, nomes e valores são inventados. **Os artigos de lei e súmulas citados são reais**,
para que as perguntas de avaliação possam conferir as respostas com a legislação.

## `data/legislacao/` – legislação federal (Planalto)

CF, CC, CPC, CDC, Lei 9.099 (JEC), CLT, Lei 13.103 (motoristas), CTN, Lei 6.830 (LEF),
LC 116 (ISS), Lei 8.245 (locações) e LGPD. 

Os trechos revogados (texto riscado no site) são removidos. 

O `manifesto_legislacao.csv` registra URL, data do download e hash: se o hash mudar
num novo download, a lei foi alterada e precisa ser reindexada.
