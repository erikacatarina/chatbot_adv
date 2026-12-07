"""Ponto de entrada do Alembic: diz como conectar e qual é o esquema de referência.

Regras de segurança:
- conecta SEMPRE com o papel de migração (DATABASE_URL_MIGRACAO), nunca com o da aplicação;
- a tabela de controle de versões (alembic_version) fica no esquema do sistema.
"""

from __future__ import annotations

import os
from logging.config import fileConfig

from alembic import context
from dotenv import load_dotenv
from sqlalchemy import create_engine, pool

from assistente_juridico.banco.modelos import ESQUEMA, Base

load_dotenv()  # lê o arquivo .env, se existir

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def _url() -> str:
    # Permite que os testes passem a URL diretamente (config.attributes).
    url = config.attributes.get("url") or os.environ.get("DATABASE_URL_MIGRACAO")
    if not url:
        raise RuntimeError("Defina DATABASE_URL_MIGRACAO (veja .env.example).")
    return str(url)


def _incluir_nome(nome: str | None, tipo: str, _pai: object) -> bool:
    """Só compara objetos do nosso esquema (ignora 'public', onde vive a extensão vector)."""
    if tipo == "schema":
        return nome == ESQUEMA
    return True


def rodar_offline() -> None:
    """Gera o SQL das migrações sem conectar (útil para revisão: alembic upgrade head --sql)."""
    context.configure(
        url=_url(),
        target_metadata=target_metadata,
        literal_binds=True,
        version_table_schema=ESQUEMA,
        include_schemas=True,
        include_name=_incluir_nome,
    )
    with context.begin_transaction():
        context.run_migrations()


def rodar_online() -> None:
    """Conecta no banco e aplica as migrações dentro de uma transação."""
    # search_path=public nesta conexão: as migrações sempre escrevem o esquema por extenso
    # ("assistente.tabela"), e a comparação modelos × banco reconhece o esquema pelo nome.
    motor = create_engine(
        _url(), poolclass=pool.NullPool, connect_args={"options": "-c search_path=public"}
    )
    with motor.connect() as conexao:
        context.configure(
            connection=conexao,
            target_metadata=target_metadata,
            version_table_schema=ESQUEMA,
            include_schemas=True,
            include_name=_incluir_nome,
            compare_server_default=True,
        )
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    rodar_offline()
else:
    rodar_online()
