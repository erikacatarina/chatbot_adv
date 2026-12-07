# Infraestrutura

- `postgres/init/01-papeis.sql` – cria os papéis de banco com menor privilégio e o esquema
  `assistente`. Roda uma vez, na criação do banco (automático no Docker).
- `postgres/init/02-senhas.sh` – habilita o login dos papéis com as senhas do `.env`.
- O `compose.yaml` fica na raiz do repositório (`docker compose up -d db`).

Imagens Docker sempre com tag de versão fixa (reprodutibilidade). Configurações de implantação e
backup entram nas Fases 9 e 10.
