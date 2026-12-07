#!/usr/bin/env bash
# Habilita o login dos papéis com as senhas vindas do .env (nunca escritas no repositório).
# Executado automaticamente pelo container do Postgres, depois de 01-papeis.sql.
set -euo pipefail

: "${DB_SENHA_MIGRACAO:?defina DB_SENHA_MIGRACAO no .env}"
: "${DB_SENHA_APP:?defina DB_SENHA_APP no .env}"

psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" \
     -v senha_migracao="$DB_SENHA_MIGRACAO" -v senha_app="$DB_SENHA_APP" <<'SQL'
ALTER ROLE assistente_migracao LOGIN PASSWORD :'senha_migracao';
ALTER ROLE assistente_app      LOGIN PASSWORD :'senha_app';
SQL
