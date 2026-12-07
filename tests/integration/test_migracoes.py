"""Migrações: sobem e descem num banco limpo, e batem com os modelos Python."""

from __future__ import annotations

import pytest
from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from sqlalchemy import create_engine, inspect, text

from assistente_juridico.banco.modelos import ESQUEMA, Base
from tests.integration.conftest import BancoTeste, config_alembic

pytestmark = pytest.mark.integracao

TABELAS = {
    "perfis",
    "niveis_sigilo",
    "regras_sigilo",
    "areas_direito",
    "clientes",
    "processos",
    "usuarios",
    "permissoes",
    "documentos",
    "chunks",
    "consultas_log",
}


def _tabelas(banco: BancoTeste) -> set[str]:
    nomes = inspect(banco.motor()).get_table_names(schema=ESQUEMA)
    return set(nomes) - {"alembic_version"}


def test_sobe_desce_e_sobe_de_novo_sem_erro(banco: BancoTeste) -> None:
    cfg = config_alembic(banco.url_migracao)

    command.upgrade(cfg, "head")
    assert _tabelas(banco) == TABELAS

    command.downgrade(cfg, "base")
    assert _tabelas(banco) == set(), "o downgrade deve remover tudo o que o upgrade criou"

    command.upgrade(cfg, "head")
    assert _tabelas(banco) == TABELAS


def test_cada_migracao_desce_um_passo(banco: BancoTeste) -> None:
    """Desce uma migração por vez, para garantir que cada downgrade funciona isoladamente."""
    cfg = config_alembic(banco.url_migracao)
    command.upgrade(cfg, "head")
    for _ in range(3):
        command.downgrade(cfg, "-1")
    assert _tabelas(banco) == set()


def test_modelos_python_e_migracoes_estao_sincronizados(banco_migrado: BancoTeste) -> None:
    """Se alguém mudar um modelo e esquecer de criar a migração (ou o contrário), falha aqui."""
    motor = create_engine(
        banco_migrado.url_migracao, connect_args={"options": "-c search_path=public"}
    )
    with motor.connect() as conexao:
        contexto = MigrationContext.configure(
            conexao,
            opts={
                "include_schemas": True,
                # compara só o nosso esquema e ignora a tabela de controle do próprio Alembic
                "include_name": lambda nome, tipo, _: (
                    (tipo != "schema" or nome == ESQUEMA)
                    and not (tipo == "table" and nome == "alembic_version")
                ),
                "compare_server_default": True,
            },
        )
        diferencas = compare_metadata(contexto, Base.metadata)
    assert diferencas == []


def test_dados_de_referencia_carregados(banco_migrado: BancoTeste) -> None:
    with banco_migrado.motor().connect() as c:
        regras = set(c.execute(text("SELECT perfil, nivel_sigilo FROM assistente.regras_sigilo")))
    assert ("estagiario", "interno") in regras
    assert ("estagiario", "confidencial") not in regras, (
        "ADR-0007: estagiário nunca vê confidencial"
    )
    assert len(regras) == 7


def test_indices_vetorial_e_textual_existem(banco_migrado: BancoTeste) -> None:
    with banco_migrado.motor().connect() as c:
        indices = dict(
            c.execute(
                text(
                    "SELECT indexname, indexdef FROM pg_indexes "
                    "WHERE schemaname = 'assistente' AND tablename = 'chunks'"
                )
            ).all()
        )
    assert "USING hnsw (embedding vector_cosine_ops)" in indices["ix_chunks_embedding_hnsw"]
    assert "USING gin (texto_busca)" in indices["ix_chunks_texto_busca"]
