"""Documentos e chunks, com índices vetorial (HNSW), textual (GIN) e de filtros.

Revision ID: 0002
Revises: 0001
Create Date: 2026-11-21
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from pgvector.sqlalchemy import Vector
from sqlalchemy.dialects.postgresql import TSVECTOR

revision: str = "0002"
down_revision: str | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

S = "assistente"
AGORA = sa.text("now()")
TZ = sa.DateTime(timezone=True)
DIMENSAO_EMBEDDING = 1024  # BAAI/bge-m3 (ADR-0004)


def upgrade() -> None:
    op.create_table(
        "documentos",
        sa.Column("id", sa.BigInteger, sa.Identity(always=True), nullable=False),
        sa.Column("cliente_id", sa.BigInteger, nullable=True),
        sa.Column("processo_id", sa.BigInteger, nullable=True),
        sa.Column("titulo", sa.String(300), nullable=False),
        sa.Column("tipo_documento", sa.String(40), nullable=False),
        sa.Column("area", sa.String(30), nullable=False),
        sa.Column("nivel_sigilo", sa.String(20), nullable=False),
        sa.Column("data_documento", sa.Date, nullable=True),
        sa.Column("origem", sa.String(20), nullable=False),
        sa.Column("resultado", sa.String(20), nullable=True),
        sa.Column("nome_arquivo", sa.String(255), nullable=False),
        sa.Column("formato", sa.String(10), nullable=False),
        sa.Column("escaneado", sa.Boolean, server_default=sa.text("false"), nullable=False),
        sa.Column("sha256", sa.String(64), nullable=False),
        sa.Column("tamanho_bytes", sa.BigInteger, nullable=False),
        sa.Column("versao", sa.Integer, server_default=sa.text("1"), nullable=False),
        sa.Column("documento_original_id", sa.BigInteger, nullable=True),
        sa.Column("vigente", sa.Boolean, server_default=sa.text("true"), nullable=False),
        sa.Column(
            "contem_dados_pessoais", sa.Boolean, server_default=sa.text("false"), nullable=False
        ),
        sa.Column(
            "status_ingestao", sa.String(20), server_default=sa.text("'pendente'"), nullable=False
        ),
        sa.Column("criado_em", TZ, server_default=AGORA, nullable=False),
        sa.Column("atualizado_em", TZ, server_default=AGORA, nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_documentos"),
        sa.UniqueConstraint("sha256", name="uq_documentos_sha256"),  # idempotência (Fase 2)
        sa.ForeignKeyConstraint(
            ["cliente_id"], [f"{S}.clientes.id"], name="fk_documentos_cliente_id_clientes"
        ),
        # O par (processo, cliente) precisa existir junto em `processos`:
        # impede ligar um documento do cliente A a um processo do cliente B.
        sa.ForeignKeyConstraint(
            ["processo_id", "cliente_id"],
            [f"{S}.processos.id", f"{S}.processos.cliente_id"],
            name="fk_documentos_processo_do_mesmo_cliente",
        ),
        sa.ForeignKeyConstraint(
            ["area"], [f"{S}.areas_direito.codigo"], name="fk_documentos_area_areas_direito"
        ),
        sa.ForeignKeyConstraint(
            ["nivel_sigilo"],
            [f"{S}.niveis_sigilo.codigo"],
            name="fk_documentos_nivel_sigilo_niveis_sigilo",
        ),
        sa.ForeignKeyConstraint(
            ["documento_original_id"],
            [f"{S}.documentos.id"],
            name="fk_documentos_documento_original_id_documentos",
        ),
        sa.CheckConstraint(
            "processo_id IS NULL OR cliente_id IS NOT NULL",
            name="ck_documentos_processo_exige_cliente",
        ),
        sa.CheckConstraint(
            "origem IN ('escritorio', 'parte_contraria', 'tribunal', 'terceiro')",
            name="ck_documentos_origem",
        ),
        sa.CheckConstraint(
            "resultado IS NULL OR resultado IN ('favoravel', 'desfavoravel', 'parcial')",
            name="ck_documentos_resultado",
        ),
        sa.CheckConstraint("formato IN ('pdf', 'docx', 'txt')", name="ck_documentos_formato"),
        sa.CheckConstraint(
            "status_ingestao IN ('pendente', 'processado', 'erro')",
            name="ck_documentos_status_ingestao",
        ),
        sa.CheckConstraint("versao >= 1", name="ck_documentos_versao_positiva"),
        sa.CheckConstraint("sha256 ~ '^[0-9a-f]{64}$'", name="ck_documentos_sha256_hex"),
        schema=S,
    )
    op.create_index("ix_documentos_cliente_id", "documentos", ["cliente_id"], schema=S)
    op.create_index("ix_documentos_processo_id", "documentos", ["processo_id"], schema=S)
    op.create_index(
        "ix_documentos_filtros",
        "documentos",
        ["area", "tipo_documento", "data_documento"],
        schema=S,
    )
    # Só uma versão vigente por linhagem (original + revisões).
    op.create_index(
        "uq_documentos_uma_versao_vigente",
        "documentos",
        [sa.text("coalesce(documento_original_id, id)")],
        unique=True,
        schema=S,
        postgresql_where=sa.text("vigente"),
    )

    op.create_table(
        "chunks",
        sa.Column("id", sa.BigInteger, sa.Identity(always=True), nullable=False),
        sa.Column("documento_id", sa.BigInteger, nullable=False),
        sa.Column("ordem", sa.Integer, nullable=False),
        sa.Column("texto", sa.Text, nullable=False),
        sa.Column("caminho_estrutural", sa.Text, nullable=True),
        sa.Column("pagina_inicial", sa.Integer, nullable=True),
        sa.Column("pagina_final", sa.Integer, nullable=True),
        sa.Column("posicao_inicial", sa.Integer, nullable=False),
        sa.Column("posicao_final", sa.Integer, nullable=False),
        sa.Column("n_tokens", sa.Integer, nullable=True),
        sa.Column("modelo_embedding", sa.String(100), nullable=False),
        sa.Column("versao_modelo_embedding", sa.String(64), nullable=False),
        sa.Column("embedding", Vector(DIMENSAO_EMBEDDING), nullable=True),
        sa.Column(
            "texto_busca",
            TSVECTOR,
            sa.Computed(
                "to_tsvector('portuguese'::regconfig, "
                "coalesce(caminho_estrutural, '') || ' ' || texto)",
                persisted=True,
            ),
            nullable=False,
        ),
        sa.Column("criado_em", TZ, server_default=AGORA, nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_chunks"),
        sa.UniqueConstraint(
            "documento_id",
            "modelo_embedding",
            "ordem",
            name="uq_chunks_documento_id_modelo_embedding_ordem",
        ),
        # ON DELETE CASCADE: apagar o documento apaga seus chunks na mesma transação
        # (eliminação a pedido do titular, LGPD art. 18).
        sa.ForeignKeyConstraint(
            ["documento_id"],
            [f"{S}.documentos.id"],
            ondelete="CASCADE",
            name="fk_chunks_documento_id_documentos",
        ),
        sa.CheckConstraint("pagina_final >= pagina_inicial", name="ck_chunks_paginas_em_ordem"),
        sa.CheckConstraint("posicao_final > posicao_inicial", name="ck_chunks_posicoes_em_ordem"),
        schema=S,
    )
    # HNSW: índice vetorial aproximado. m = vizinhos por nó; ef_construction = esforço na
    # construção. Valores padrão do pgvector; ajustar só com medição (Fase 4).
    op.create_index(
        "ix_chunks_embedding_hnsw",
        "chunks",
        ["embedding"],
        schema=S,
        postgresql_using="hnsw",
        postgresql_with={"m": 16, "ef_construction": 64},
        postgresql_ops={"embedding": "vector_cosine_ops"},
    )
    # GIN: índice invertido para a busca por palavras (full-text) em português.
    op.create_index(
        "ix_chunks_texto_busca", "chunks", ["texto_busca"], schema=S, postgresql_using="gin"
    )


def downgrade() -> None:
    op.drop_table("chunks", schema=S)
    op.drop_table("documentos", schema=S)
