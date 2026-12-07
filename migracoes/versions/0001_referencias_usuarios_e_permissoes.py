"""Tabelas de referência, clientes, processos, usuários e permissões.

Revision ID: 0001
Revises: (nenhuma — é a primeira)
Create Date: 2026-11-21
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

S = "assistente"  # esquema
APP = "assistente_app"  # papel da aplicação
AGORA = sa.text("now()")
TZ = sa.DateTime(timezone=True)


def _id() -> sa.Column:  # type: ignore[type-arg]
    return sa.Column("id", sa.BigInteger, sa.Identity(always=True), nullable=False)


def upgrade() -> None:
    # ---------------------------------------------------------------- referência
    perfis = op.create_table(
        "perfis",
        sa.Column("codigo", sa.String(20), nullable=False),
        sa.Column("descricao", sa.Text, nullable=False),
        sa.PrimaryKeyConstraint("codigo", name="pk_perfis"),
        schema=S,
    )
    niveis = op.create_table(
        "niveis_sigilo",
        sa.Column("codigo", sa.String(20), nullable=False),
        sa.Column("descricao", sa.Text, nullable=False),
        sa.Column("ordem", sa.SmallInteger, nullable=False),
        sa.Column("exige_vinculo_no_processo", sa.Boolean, nullable=False),
        sa.PrimaryKeyConstraint("codigo", name="pk_niveis_sigilo"),
        sa.UniqueConstraint("ordem", name="uq_niveis_sigilo_ordem"),
        schema=S,
    )
    regras = op.create_table(
        "regras_sigilo",
        sa.Column("perfil", sa.String(20), nullable=False),
        sa.Column("nivel_sigilo", sa.String(20), nullable=False),
        sa.PrimaryKeyConstraint("perfil", "nivel_sigilo", name="pk_regras_sigilo"),
        sa.ForeignKeyConstraint(
            ["perfil"], [f"{S}.perfis.codigo"], name="fk_regras_sigilo_perfil_perfis"
        ),
        sa.ForeignKeyConstraint(
            ["nivel_sigilo"],
            [f"{S}.niveis_sigilo.codigo"],
            name="fk_regras_sigilo_nivel_sigilo_niveis_sigilo",
        ),
        schema=S,
    )
    areas = op.create_table(
        "areas_direito",
        sa.Column("codigo", sa.String(30), nullable=False),
        sa.Column("descricao", sa.Text, nullable=False),
        sa.PrimaryKeyConstraint("codigo", name="pk_areas_direito"),
        schema=S,
    )

    # Dados de referência (fazem parte do esquema, por isso entram pela migração).
    op.bulk_insert(
        perfis,
        [
            {"codigo": "socio", "descricao": "Sócio(a) do escritório"},
            {"codigo": "advogado", "descricao": "Advogado(a) associado(a)"},
            {"codigo": "estagiario", "descricao": "Estagiário(a) de Direito"},
        ],
    )
    op.bulk_insert(
        niveis,
        [
            {
                "codigo": "interno",
                "ordem": 1,
                "exige_vinculo_no_processo": False,
                "descricao": (
                    "Qualquer perfil com vínculo no cliente/processo (ou documento sem cliente)."
                ),
            },
            {
                "codigo": "restrito",
                "ordem": 2,
                "exige_vinculo_no_processo": False,
                "descricao": "Sócios e advogados com vínculo no cliente ou no processo.",
            },
            {
                "codigo": "confidencial",
                "ordem": 3,
                "exige_vinculo_no_processo": True,
                "descricao": (
                    "Sócios e advogados com vínculo no PROCESSO (equipe); estagiário nunca."
                ),
            },
        ],
    )
    op.bulk_insert(
        regras,
        [  # ADR-0007
            {"perfil": "socio", "nivel_sigilo": "interno"},
            {"perfil": "socio", "nivel_sigilo": "restrito"},
            {"perfil": "socio", "nivel_sigilo": "confidencial"},
            {"perfil": "advogado", "nivel_sigilo": "interno"},
            {"perfil": "advogado", "nivel_sigilo": "restrito"},
            {"perfil": "advogado", "nivel_sigilo": "confidencial"},
            {"perfil": "estagiario", "nivel_sigilo": "interno"},
        ],
    )
    op.bulk_insert(
        areas,
        [
            {"codigo": "civel", "descricao": "Direito civil e do consumidor"},
            {"codigo": "trabalhista", "descricao": "Direito do trabalho"},
            {"codigo": "tributario", "descricao": "Direito tributário"},
            {"codigo": "contratos", "descricao": "Contratos e consultivo empresarial"},
        ],
    )

    # A aplicação só LÊ as tabelas de referência: mudar regra de acesso exige migração.
    for tabela in ("perfis", "niveis_sigilo", "regras_sigilo", "areas_direito"):
        op.execute(f"REVOKE INSERT, UPDATE, DELETE ON {S}.{tabela} FROM {APP}")

    # ---------------------------------------------------------------- clientes e processos
    op.create_table(
        "clientes",
        _id(),
        sa.Column("codigo", sa.String(20), nullable=False),
        sa.Column("nome", sa.String(200), nullable=False),
        sa.Column("tipo_pessoa", sa.String(2), nullable=False),
        sa.Column("ativo", sa.Boolean, server_default=sa.text("true"), nullable=False),
        sa.Column("criado_em", TZ, server_default=AGORA, nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_clientes"),
        sa.UniqueConstraint("codigo", name="uq_clientes_codigo"),
        sa.CheckConstraint("tipo_pessoa IN ('PF', 'PJ')", name="ck_clientes_tipo_pessoa"),
        schema=S,
    )
    op.create_table(
        "processos",
        _id(),
        sa.Column("codigo", sa.String(20), nullable=False),
        sa.Column("numero_cnj", sa.String(25), nullable=True),
        sa.Column("cliente_id", sa.BigInteger, nullable=False),
        sa.Column("area", sa.String(30), nullable=False),
        sa.Column("tribunal", sa.String(30), nullable=True),
        sa.Column("vara", sa.String(200), nullable=True),
        sa.Column("assunto", sa.Text, nullable=True),
        sa.Column("ativo", sa.Boolean, server_default=sa.text("true"), nullable=False),
        sa.Column("criado_em", TZ, server_default=AGORA, nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_processos"),
        sa.UniqueConstraint("codigo", name="uq_processos_codigo"),
        sa.UniqueConstraint("numero_cnj", name="uq_processos_numero_cnj"),
        sa.UniqueConstraint("id", "cliente_id", name="uq_processos_id_cliente_id"),
        sa.ForeignKeyConstraint(
            ["cliente_id"], [f"{S}.clientes.id"], name="fk_processos_cliente_id_clientes"
        ),
        sa.ForeignKeyConstraint(
            ["area"], [f"{S}.areas_direito.codigo"], name="fk_processos_area_areas_direito"
        ),
        sa.CheckConstraint(
            r"numero_cnj ~ '^\d{7}-\d{2}\.\d{4}\.\d\.\d{2}\.\d{4}$'",
            name="ck_processos_formato_cnj",
        ),
        schema=S,
    )
    op.create_index("ix_processos_cliente_id", "processos", ["cliente_id"], schema=S)

    # ---------------------------------------------------------------- usuários e permissões
    op.create_table(
        "usuarios",
        _id(),
        sa.Column("email", sa.String(254), nullable=False),
        sa.Column("nome", sa.String(200), nullable=False),
        sa.Column("perfil", sa.String(20), nullable=False),
        sa.Column("ativo", sa.Boolean, server_default=sa.text("true"), nullable=False),
        sa.Column("criado_em", TZ, server_default=AGORA, nullable=False),
        sa.Column("desativado_em", TZ, nullable=True),
        sa.PrimaryKeyConstraint("id", name="pk_usuarios"),
        sa.UniqueConstraint("email", name="uq_usuarios_email"),
        sa.ForeignKeyConstraint(
            ["perfil"], [f"{S}.perfis.codigo"], name="fk_usuarios_perfil_perfis"
        ),
        sa.CheckConstraint("email = lower(email)", name="ck_usuarios_email_minusculo"),
        schema=S,
    )
    op.create_table(
        "permissoes",
        _id(),
        sa.Column("usuario_id", sa.BigInteger, nullable=False),
        sa.Column("cliente_id", sa.BigInteger, nullable=True),
        sa.Column("processo_id", sa.BigInteger, nullable=True),
        sa.Column("concedida_por_id", sa.BigInteger, nullable=True),
        sa.Column("concedida_em", TZ, server_default=AGORA, nullable=False),
        sa.Column("revogada_em", TZ, nullable=True),
        sa.Column("motivo", sa.Text, nullable=True),
        sa.PrimaryKeyConstraint("id", name="pk_permissoes"),
        sa.ForeignKeyConstraint(
            ["usuario_id"], [f"{S}.usuarios.id"], name="fk_permissoes_usuario_id_usuarios"
        ),
        sa.ForeignKeyConstraint(
            ["cliente_id"], [f"{S}.clientes.id"], name="fk_permissoes_cliente_id_clientes"
        ),
        sa.ForeignKeyConstraint(
            ["processo_id"], [f"{S}.processos.id"], name="fk_permissoes_processo_id_processos"
        ),
        sa.ForeignKeyConstraint(
            ["concedida_por_id"],
            [f"{S}.usuarios.id"],
            name="fk_permissoes_concedida_por_id_usuarios",
        ),
        sa.CheckConstraint(
            "num_nonnulls(cliente_id, processo_id) = 1", name="ck_permissoes_cliente_xor_processo"
        ),
        sa.CheckConstraint(
            "revogada_em IS NULL OR revogada_em >= concedida_em",
            name="ck_permissoes_revogacao_apos_concessao",
        ),
        schema=S,
    )
    # Índices parciais: valem só para permissões ATIVAS. Garantem unicidade e aceleram
    # o filtro de permissão da busca (Fase 4), que sempre procura "usuário X, ativas".
    op.create_index(
        "uq_permissoes_ativa_cliente",
        "permissoes",
        ["usuario_id", "cliente_id"],
        unique=True,
        schema=S,
        postgresql_where=sa.text("revogada_em IS NULL AND cliente_id IS NOT NULL"),
    )
    op.create_index(
        "uq_permissoes_ativa_processo",
        "permissoes",
        ["usuario_id", "processo_id"],
        unique=True,
        schema=S,
        postgresql_where=sa.text("revogada_em IS NULL AND processo_id IS NOT NULL"),
    )


def downgrade() -> None:
    for tabela in (
        "permissoes",
        "usuarios",
        "processos",
        "clientes",
        "areas_direito",
        "regras_sigilo",
        "niveis_sigilo",
        "perfis",
    ):
        op.drop_table(tabela, schema=S)
