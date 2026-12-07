-- =============================================================================
-- Papéis (usuários) do banco com MENOR PRIVILÉGIO.
-- Executado UMA vez, por um superusuário, quando o banco é criado.
-- (No Docker, roda automaticamente na primeira inicialização do container.)
--
--   assistente_migracao -> dono do esquema; o ÚNICO que cria/altera tabelas (DDL).
--                          Usado só pelo Alembic.
--   assistente_app      -> usado pela API. Lê e grava dados (DML), mas NÃO cria,
--                          altera ou apaga tabelas. Restrições extras por tabela são
--                          aplicadas nas migrações (ex.: consultas_log sem DELETE).
--
-- As senhas NÃO ficam aqui: são definidas por 02-senhas.sh a partir do .env.
-- =============================================================================

-- Papéis valem para o servidor inteiro; só cria se ainda não existirem (idempotente).
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'assistente_migracao') THEN
        CREATE ROLE assistente_migracao NOLOGIN;
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'assistente_app') THEN
        CREATE ROLE assistente_app NOLOGIN;
    END IF;
END
$$;

-- Extensão de vetores: criar extensão exige superusuário.
CREATE EXTENSION IF NOT EXISTS vector;

-- Ninguém além dos papéis do projeto conecta no banco.
DO $$
BEGIN
    EXECUTE format('REVOKE ALL ON DATABASE %I FROM PUBLIC', current_database());
    EXECUTE format('GRANT CONNECT ON DATABASE %I TO assistente_migracao, assistente_app',
                   current_database());
END
$$;

-- Ninguém cria objetos no esquema "public".
REVOKE CREATE ON SCHEMA public FROM PUBLIC;

-- Esquema próprio do sistema, pertencente ao papel de migração.
CREATE SCHEMA assistente AUTHORIZATION assistente_migracao;
GRANT USAGE ON SCHEMA assistente TO assistente_app;

-- Tudo que o papel de migração criar no esquema já nasce com DML liberado para a app.
-- (Exceções por tabela são feitas com REVOKE nas próprias migrações.)
ALTER DEFAULT PRIVILEGES FOR ROLE assistente_migracao IN SCHEMA assistente
    GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO assistente_app;
ALTER DEFAULT PRIVILEGES FOR ROLE assistente_migracao IN SCHEMA assistente
    GRANT USAGE, SELECT ON SEQUENCES TO assistente_app;

-- Os dois papéis enxergam primeiro o esquema do sistema (o tipo "vector" está em public).
ALTER ROLE assistente_migracao SET search_path = assistente, public;
ALTER ROLE assistente_app SET search_path = assistente, public;

-- Uma consulta da aplicação não pode travar o banco por mais de 30 s.
ALTER ROLE assistente_app SET statement_timeout = '30s';
