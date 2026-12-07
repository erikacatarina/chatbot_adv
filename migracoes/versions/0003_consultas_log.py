"""Trilha de auditoria (consultas_log), somente-acréscimo para a aplicação.

Revision ID: 0003
Revises: 0002
Create Date: 2026-11-21
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import ARRAY, JSONB

revision: str = "0003"
down_revision: str | None = "0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

S = "assistente"
APP = "assistente_app"
TZ = sa.DateTime(timezone=True)


def upgrade() -> None:
    op.create_table(
        "consultas_log",
        sa.Column("id", sa.BigInteger, sa.Identity(always=True), nullable=False),
        sa.Column("usuario_id", sa.BigInteger, nullable=False),
        sa.Column("criado_em", TZ, server_default=sa.text("now()"), nullable=False),
        sa.Column("pergunta", sa.Text, nullable=False),
        sa.Column(
            "pergunta_pseudonimizada", sa.Boolean, server_default=sa.text("false"), nullable=False
        ),
        sa.Column("filtros", JSONB, server_default=sa.text("'{}'::jsonb"), nullable=False),
        # Sem FK de propósito: o log sobrevive à reindexação/eliminação dos chunks.
        sa.Column(
            "chunk_ids",
            ARRAY(sa.BigInteger),
            server_default=sa.text("'{}'::bigint[]"),
            nullable=False,
        ),
        sa.Column(
            "documento_ids",
            ARRAY(sa.BigInteger),
            server_default=sa.text("'{}'::bigint[]"),
            nullable=False,
        ),
        sa.Column("resposta", sa.Text, nullable=True),
        sa.Column("citacoes", JSONB, server_default=sa.text("'[]'::jsonb"), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("provedor_llm", sa.String(50), nullable=True),
        sa.Column("modelo_llm", sa.String(100), nullable=True),
        sa.Column("versao_prompt", sa.String(20), nullable=True),
        sa.Column("modelo_embedding", sa.String(100), nullable=True),
        sa.Column("latencia_ms", sa.Integer, nullable=True),
        sa.Column("tokens_entrada", sa.Integer, nullable=True),
        sa.Column("tokens_saida", sa.Integer, nullable=True),
        sa.Column("custo_estimado", sa.Numeric(12, 6), nullable=True),
        sa.Column("feedback", sa.String(20), nullable=True),
        sa.Column("feedback_comentario", sa.Text, nullable=True),
        sa.Column("feedback_em", TZ, nullable=True),
        sa.PrimaryKeyConstraint("id", name="pk_consultas_log"),
        sa.ForeignKeyConstraint(
            ["usuario_id"], [f"{S}.usuarios.id"], name="fk_consultas_log_usuario_id_usuarios"
        ),
        sa.CheckConstraint(
            "status IN ('respondida', 'sem_base', 'bloqueada', 'erro')",
            name="ck_consultas_log_status",
        ),
        sa.CheckConstraint(
            "feedback IS NULL OR feedback IN ('util', 'nao_util', 'citacao_errada')",
            name="ck_consultas_log_feedback",
        ),
        sa.CheckConstraint(
            "latencia_ms IS NULL OR latencia_ms >= 0", name="ck_consultas_log_latencia_positiva"
        ),
        schema=S,
    )
    op.create_index(
        "ix_consultas_log_usuario_id_criado_em",
        "consultas_log",
        ["usuario_id", "criado_em"],
        schema=S,
    )

    # Menor privilégio: a aplicação registra e lê, mas não apaga nem reescreve o histórico.
    # Só pode preencher as colunas de feedback (privilégio por COLUNA).
    op.execute(f"REVOKE UPDATE, DELETE, TRUNCATE ON {S}.consultas_log FROM {APP}")
    op.execute(
        f"GRANT UPDATE (feedback, feedback_comentario, feedback_em) ON {S}.consultas_log TO {APP}"
    )


def downgrade() -> None:
    op.drop_table("consultas_log", schema=S)
