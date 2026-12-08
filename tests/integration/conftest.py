"""Infraestrutura dos testes de integração: um banco PostgreSQL + pgvector REAL e limpo.

De onde vem o servidor de banco:
1. Se a variável TESTE_DATABASE_URL_ADMIN existir, usa esse servidor (superusuário).
   Útil no CI ou se você já tem um Postgres com pgvector rodando.
2. Senão, sobe um container Docker descartável com `testcontainers`
   (imagem pgvector/pgvector, a mesma do compose.yaml).
Se nenhum dos dois estiver disponível, os testes de integração são PULADOS (skip), não falham.

Cada teste recebe um BANCO NOVO, criado do zero e apagado no fim. Assim um teste
nunca interfere no outro.
"""

from __future__ import annotations

import os
import uuid
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import Engine, create_engine, make_url, text

RAIZ = Path(__file__).resolve().parents[2]
SQL_PAPEIS = RAIZ / "infra" / "postgres" / "init" / "01-papeis.sql"
IMAGEM = "pgvector/pgvector:0.8.7-pg17"
SENHA_TESTE = "senha-de-teste"


@dataclass
class BancoTeste:
    """URLs de um banco de teste, uma para cada papel."""

    url_admin: str
    url_migracao: str
    url_app: str

    def motor(self, papel: str = "admin") -> Engine:
        url = {"admin": self.url_admin, "migracao": self.url_migracao, "app": self.url_app}[papel]
        return create_engine(url)


@pytest.fixture(scope="session")
def url_servidor() -> Iterator[str]:
    """URL de superusuário de um servidor Postgres com pgvector."""
    url = os.environ.get("TESTE_DATABASE_URL_ADMIN")
    if url:
        yield url
        return
    try:
        from testcontainers.community.postgres import PostgresContainer

        container = PostgresContainer(IMAGEM, driver="psycopg")
        container.start()
    except Exception as erro:  # Docker ausente/desligado
        pytest.skip(f"Sem banco para testes de integração ({erro.__class__.__name__}).")
    try:
        yield container.get_connection_url()
    finally:
        container.stop()


@pytest.fixture
def banco(url_servidor: str) -> Iterator[BancoTeste]:
    """Cria um banco novo, aplica 01-papeis.sql e define senhas de teste."""
    nome = f"teste_{uuid.uuid4().hex[:10]}"
    servidor = make_url(url_servidor)
    admin_servidor = create_engine(servidor, isolation_level="AUTOCOMMIT")
    with admin_servidor.connect() as c:
        c.execute(text(f'CREATE DATABASE "{nome}"'))

    url_admin = servidor.set(database=nome)
    admin = create_engine(url_admin, isolation_level="AUTOCOMMIT")
    with admin.connect() as c:
        # Executa o arquivo como está (sem parâmetros), igual ao psql faria.
        # Pelo SQLAlchemy, o "%I" do SQL seria confundido com marcador de parâmetro.
        c.connection.driver_connection.execute(SQL_PAPEIS.read_text(encoding="utf-8"))  # type: ignore[union-attr]
        c.execute(text(f"ALTER ROLE assistente_migracao LOGIN PASSWORD '{SENHA_TESTE}'"))
        c.execute(text(f"ALTER ROLE assistente_app LOGIN PASSWORD '{SENHA_TESTE}'"))
    admin.dispose()

    def url_de(papel: str) -> str:
        return url_admin.set(username=papel, password=SENHA_TESTE).render_as_string(
            hide_password=False
        )

    yield BancoTeste(
        url_admin=url_admin.render_as_string(hide_password=False),
        url_migracao=url_de("assistente_migracao"),
        url_app=url_de("assistente_app"),
    )

    with admin_servidor.connect() as c:
        c.execute(text(f'DROP DATABASE "{nome}" WITH (FORCE)'))
    admin_servidor.dispose()


def config_alembic(url: str) -> Config:
    """Configuração do Alembic apontando para o banco de teste."""
    cfg = Config(str(RAIZ / "alembic.ini"))
    cfg.attributes["url"] = url
    return cfg


@pytest.fixture
def banco_migrado(banco: BancoTeste) -> BancoTeste:
    """Banco de teste com todas as migrações aplicadas."""
    command.upgrade(config_alembic(banco.url_migracao), "head")
    return banco
