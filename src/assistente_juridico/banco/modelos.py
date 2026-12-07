"""Modelos das tabelas do banco (SQLAlchemy 2.0, ORM).

Um "modelo" é uma classe Python que descreve uma tabela: cada atributo é uma coluna.
Estes modelos são a referência para:
- o código da aplicação ler e gravar dados (fases seguintes);
- o teste que confere se as migrações (Alembic) criam exatamente estas tabelas.

Regra do projeto: as tabelas NUNCA são criadas a partir daqui com `create_all()`.
Quem cria e altera tabelas são as migrações versionadas em `migracoes/versions/`.

Veja a explicação de cada tabela em docs/modelo-de-dados.md.
"""

from __future__ import annotations

import datetime as dt
from decimal import Decimal
from typing import Any

from pgvector.sqlalchemy import Vector
from sqlalchemy import (
    ARRAY,
    BigInteger,
    Boolean,
    CheckConstraint,
    Computed,
    Date,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Identity,
    Index,
    Integer,
    MetaData,
    Numeric,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB, TSVECTOR
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

ESQUEMA = "assistente"
DIMENSAO_EMBEDDING = 1024  # BAAI/bge-m3 (ADR-0004). Trocar de modelo pode exigir migração.

# Convenção de nomes para restrições: assim toda migração gera os mesmos nomes
# (ex.: "fk_documentos_cliente_id_clientes"), o que facilita alterar ou remover depois.
CONVENCAO_NOMES = {
    "ix": "ix_%(table_name)s_%(column_0_N_name)s",
    "uq": "uq_%(table_name)s_%(column_0_N_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    """Classe-mãe de todos os modelos; define o esquema e a convenção de nomes."""

    metadata = MetaData(schema=ESQUEMA, naming_convention=CONVENCAO_NOMES)


def _id() -> Any:
    """Chave primária numérica gerada pelo banco (GENERATED ALWAYS AS IDENTITY)."""
    return mapped_column(BigInteger, Identity(always=True), primary_key=True)


def _agora() -> Any:
    return mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)


# --------------------------------------------------------------------------- referência
# Tabelas pequenas, preenchidas pelas próprias migrações. A aplicação só pode LER.


class Perfil(Base):
    """Perfis de usuário: socio, advogado, estagiario."""

    __tablename__ = "perfis"
    codigo: Mapped[str] = mapped_column(String(20), primary_key=True)
    descricao: Mapped[str] = mapped_column(Text)


class NivelSigilo(Base):
    """Níveis de sigilo dos documentos: interno, restrito, confidencial."""

    __tablename__ = "niveis_sigilo"
    codigo: Mapped[str] = mapped_column(String(20), primary_key=True)
    descricao: Mapped[str] = mapped_column(Text)
    ordem: Mapped[int] = mapped_column(SmallInteger, unique=True)
    # True = além do perfil, exige permissão no PROCESSO do documento (não basta no cliente)
    exige_vinculo_no_processo: Mapped[bool] = mapped_column(Boolean)


class RegraSigilo(Base):
    """Quais perfis podem ver quais níveis de sigilo (ADR-0007)."""

    __tablename__ = "regras_sigilo"
    perfil: Mapped[str] = mapped_column(ForeignKey("perfis.codigo"), primary_key=True)
    nivel_sigilo: Mapped[str] = mapped_column(ForeignKey("niveis_sigilo.codigo"), primary_key=True)


class AreaDireito(Base):
    """Áreas do direito: civel, trabalhista, tributario, contratos..."""

    __tablename__ = "areas_direito"
    codigo: Mapped[str] = mapped_column(String(30), primary_key=True)
    descricao: Mapped[str] = mapped_column(Text)


# --------------------------------------------------------------------------- clientes e processos


class Cliente(Base):
    """Cliente do escritório. Não guarda CPF/CNPJ: a busca não precisa (minimização, LGPD)."""

    __tablename__ = "clientes"
    __table_args__ = (CheckConstraint("tipo_pessoa IN ('PF', 'PJ')", name="tipo_pessoa"),)

    id: Mapped[int] = _id()
    codigo: Mapped[str] = mapped_column(String(20), unique=True)
    nome: Mapped[str] = mapped_column(String(200))
    tipo_pessoa: Mapped[str] = mapped_column(String(2))
    ativo: Mapped[bool] = mapped_column(Boolean, server_default=text("true"))
    criado_em: Mapped[dt.datetime] = _agora()


class Processo(Base):
    """Processo judicial ou administrativo, sempre ligado a um cliente."""

    __tablename__ = "processos"
    __table_args__ = (
        # permite que documentos referenciem (processo, cliente) juntos -> ver Documento
        UniqueConstraint("id", "cliente_id"),
        CheckConstraint(
            r"numero_cnj ~ '^\d{7}-\d{2}\.\d{4}\.\d\.\d{2}\.\d{4}$'", name="formato_cnj"
        ),
    )

    id: Mapped[int] = _id()
    codigo: Mapped[str] = mapped_column(String(20), unique=True)
    numero_cnj: Mapped[str | None] = mapped_column(String(25), unique=True)
    cliente_id: Mapped[int] = mapped_column(ForeignKey("clientes.id"), index=True)
    area: Mapped[str] = mapped_column(ForeignKey("areas_direito.codigo"))
    tribunal: Mapped[str | None] = mapped_column(String(30))
    vara: Mapped[str | None] = mapped_column(String(200))
    assunto: Mapped[str | None] = mapped_column(Text)
    ativo: Mapped[bool] = mapped_column(Boolean, server_default=text("true"))
    criado_em: Mapped[dt.datetime] = _agora()


# --------------------------------------------------------------------------- usuários e permissões


class Usuario(Base):
    """Integrante do escritório que usa o sistema. Autenticação entra na Fase 6."""

    __tablename__ = "usuarios"
    __table_args__ = (CheckConstraint("email = lower(email)", name="email_minusculo"),)

    id: Mapped[int] = _id()
    email: Mapped[str] = mapped_column(String(254), unique=True)
    nome: Mapped[str] = mapped_column(String(200))
    perfil: Mapped[str] = mapped_column(ForeignKey("perfis.codigo"))
    ativo: Mapped[bool] = mapped_column(Boolean, server_default=text("true"))
    criado_em: Mapped[dt.datetime] = _agora()
    desativado_em: Mapped[dt.datetime | None] = mapped_column(DateTime(timezone=True))


class Permissao(Base):
    """Vínculo usuário ↔ cliente OU usuário ↔ processo.

    Permissões não são apagadas: são revogadas (revogada_em), para manter o histórico
    de quem teve acesso a quê e quando (auditoria).
    """

    __tablename__ = "permissoes"
    __table_args__ = (
        CheckConstraint("num_nonnulls(cliente_id, processo_id) = 1", name="cliente_xor_processo"),
        CheckConstraint(
            "revogada_em IS NULL OR revogada_em >= concedida_em", name="revogacao_apos_concessao"
        ),
        # no máximo uma permissão ATIVA por usuário e cliente / usuário e processo
        Index(
            "uq_permissoes_ativa_cliente",
            "usuario_id",
            "cliente_id",
            unique=True,
            postgresql_where=text("revogada_em IS NULL AND cliente_id IS NOT NULL"),
        ),
        Index(
            "uq_permissoes_ativa_processo",
            "usuario_id",
            "processo_id",
            unique=True,
            postgresql_where=text("revogada_em IS NULL AND processo_id IS NOT NULL"),
        ),
    )

    id: Mapped[int] = _id()
    usuario_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id"))
    cliente_id: Mapped[int | None] = mapped_column(ForeignKey("clientes.id"))
    processo_id: Mapped[int | None] = mapped_column(ForeignKey("processos.id"))
    concedida_por_id: Mapped[int | None] = mapped_column(ForeignKey("usuarios.id"))
    concedida_em: Mapped[dt.datetime] = _agora()
    revogada_em: Mapped[dt.datetime | None] = mapped_column(DateTime(timezone=True))
    motivo: Mapped[str | None] = mapped_column(Text)


# --------------------------------------------------------------------------- documentos e chunks


class Documento(Base):
    """Metadados de um arquivo ingerido. O conteúdo pesquisável fica em `chunks`."""

    __tablename__ = "documentos"
    __table_args__ = (
        # Se o documento aponta para um processo, esse processo TEM de ser do mesmo cliente.
        ForeignKeyConstraint(
            ["processo_id", "cliente_id"],
            ["processos.id", "processos.cliente_id"],
            name="fk_documentos_processo_do_mesmo_cliente",
        ),
        CheckConstraint(
            "processo_id IS NULL OR cliente_id IS NOT NULL", name="processo_exige_cliente"
        ),
        CheckConstraint(
            "origem IN ('escritorio', 'parte_contraria', 'tribunal', 'terceiro')", name="origem"
        ),
        CheckConstraint(
            "resultado IS NULL OR resultado IN ('favoravel', 'desfavoravel', 'parcial')",
            name="resultado",
        ),
        CheckConstraint("formato IN ('pdf', 'docx', 'txt')", name="formato"),
        CheckConstraint(
            "status_ingestao IN ('pendente', 'processado', 'erro')", name="status_ingestao"
        ),
        CheckConstraint("versao >= 1", name="versao_positiva"),
        CheckConstraint("sha256 ~ '^[0-9a-f]{64}$'", name="sha256_hex"),
        # Só uma versão vigente por "linhagem" (documento original + suas revisões).
        Index(
            "uq_documentos_uma_versao_vigente",
            func.coalesce(text("documento_original_id"), text("id")),
            unique=True,
            postgresql_where=text("vigente"),
        ),
        # Índices para os filtros de metadados da busca (Fase 4).
        Index("ix_documentos_filtros", "area", "tipo_documento", "data_documento"),
    )

    id: Mapped[int] = _id()
    cliente_id: Mapped[int | None] = mapped_column(ForeignKey("clientes.id"), index=True)
    processo_id: Mapped[int | None] = mapped_column(BigInteger, index=True)
    titulo: Mapped[str] = mapped_column(String(300))
    tipo_documento: Mapped[str] = mapped_column(String(40))
    area: Mapped[str] = mapped_column(ForeignKey("areas_direito.codigo"))
    nivel_sigilo: Mapped[str] = mapped_column(ForeignKey("niveis_sigilo.codigo"))
    data_documento: Mapped[dt.date | None] = mapped_column(Date)
    origem: Mapped[str] = mapped_column(String(20))
    resultado: Mapped[str | None] = mapped_column(String(20))
    nome_arquivo: Mapped[str] = mapped_column(String(255))
    formato: Mapped[str] = mapped_column(String(10))
    escaneado: Mapped[bool] = mapped_column(Boolean, server_default=text("false"))
    sha256: Mapped[str] = mapped_column(String(64), unique=True)  # idempotência
    tamanho_bytes: Mapped[int] = mapped_column(BigInteger)
    versao: Mapped[int] = mapped_column(Integer, server_default=text("1"))
    documento_original_id: Mapped[int | None] = mapped_column(ForeignKey("documentos.id"))
    vigente: Mapped[bool] = mapped_column(Boolean, server_default=text("true"))
    contem_dados_pessoais: Mapped[bool] = mapped_column(Boolean, server_default=text("false"))
    status_ingestao: Mapped[str] = mapped_column(String(20), server_default=text("'pendente'"))
    criado_em: Mapped[dt.datetime] = _agora()
    atualizado_em: Mapped[dt.datetime] = _agora()


class Chunk(Base):
    """Trecho de um documento: unidade de busca e de citação."""

    __tablename__ = "chunks"
    __table_args__ = (
        UniqueConstraint("documento_id", "modelo_embedding", "ordem"),
        CheckConstraint("pagina_final >= pagina_inicial", name="paginas_em_ordem"),
        CheckConstraint("posicao_final > posicao_inicial", name="posicoes_em_ordem"),
        # Índice vetorial HNSW: busca aproximada por similaridade de cosseno.
        Index(
            "ix_chunks_embedding_hnsw",
            "embedding",
            postgresql_using="hnsw",
            postgresql_with={"m": 16, "ef_construction": 64},
            postgresql_ops={"embedding": "vector_cosine_ops"},
        ),
        # Índice de texto (GIN) para a busca por palavras-chave.
        Index("ix_chunks_texto_busca", "texto_busca", postgresql_using="gin"),
    )

    id: Mapped[int] = _id()
    documento_id: Mapped[int] = mapped_column(ForeignKey("documentos.id", ondelete="CASCADE"))
    ordem: Mapped[int] = mapped_column(Integer)
    texto: Mapped[str] = mapped_column(Text)
    caminho_estrutural: Mapped[str | None] = mapped_column(Text)  # ex.: "Contestação > III – ..."
    pagina_inicial: Mapped[int | None] = mapped_column(Integer)
    pagina_final: Mapped[int | None] = mapped_column(Integer)
    posicao_inicial: Mapped[int] = mapped_column(Integer)  # caractere no texto extraído
    posicao_final: Mapped[int] = mapped_column(Integer)
    n_tokens: Mapped[int | None] = mapped_column(Integer)
    modelo_embedding: Mapped[str] = mapped_column(String(100))
    versao_modelo_embedding: Mapped[str] = mapped_column(String(64))
    embedding: Mapped[Any] = mapped_column(Vector(DIMENSAO_EMBEDDING), nullable=True)
    texto_busca: Mapped[Any] = mapped_column(
        TSVECTOR,
        Computed(
            "to_tsvector('portuguese'::regconfig, "
            "coalesce(caminho_estrutural, '') || ' ' || texto)",
            persisted=True,
        ),
    )
    criado_em: Mapped[dt.datetime] = _agora()


# --------------------------------------------------------------------------- auditoria


class ConsultaLog(Base):
    """Trilha de auditoria: uma linha por pergunta respondida (ou recusada).

    Para a aplicação, a tabela é "somente acréscimo": ela pode inserir e ler, e só pode
    alterar as colunas de feedback. Não pode apagar nem reescrever respostas.
    """

    __tablename__ = "consultas_log"
    __table_args__ = (
        CheckConstraint("status IN ('respondida', 'sem_base', 'bloqueada', 'erro')", name="status"),
        CheckConstraint(
            "feedback IS NULL OR feedback IN ('util', 'nao_util', 'citacao_errada')",
            name="feedback",
        ),
        CheckConstraint("latencia_ms IS NULL OR latencia_ms >= 0", name="latencia_positiva"),
        Index("ix_consultas_log_usuario_id_criado_em", "usuario_id", "criado_em"),
    )

    id: Mapped[int] = _id()
    usuario_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id"))
    criado_em: Mapped[dt.datetime] = _agora()
    pergunta: Mapped[str] = mapped_column(Text)  # gravada já pseudonimizada (Fase 6)
    pergunta_pseudonimizada: Mapped[bool] = mapped_column(Boolean, server_default=text("false"))
    filtros: Mapped[dict[str, Any]] = mapped_column(JSONB, server_default=text("'{}'::jsonb"))
    # Sem chave estrangeira de propósito: o log precisa sobreviver à reindexação dos chunks.
    chunk_ids: Mapped[list[int]] = mapped_column(
        ARRAY(BigInteger), server_default=text("'{}'::bigint[]")
    )
    documento_ids: Mapped[list[int]] = mapped_column(
        ARRAY(BigInteger), server_default=text("'{}'::bigint[]")
    )
    resposta: Mapped[str | None] = mapped_column(Text)
    citacoes: Mapped[list[Any]] = mapped_column(JSONB, server_default=text("'[]'::jsonb"))
    status: Mapped[str] = mapped_column(String(20))
    provedor_llm: Mapped[str | None] = mapped_column(String(50))
    modelo_llm: Mapped[str | None] = mapped_column(String(100))
    versao_prompt: Mapped[str | None] = mapped_column(String(20))
    modelo_embedding: Mapped[str | None] = mapped_column(String(100))
    latencia_ms: Mapped[int | None] = mapped_column(Integer)
    tokens_entrada: Mapped[int | None] = mapped_column(Integer)
    tokens_saida: Mapped[int | None] = mapped_column(Integer)
    custo_estimado: Mapped[Decimal | None] = mapped_column(Numeric(12, 6))
    feedback: Mapped[str | None] = mapped_column(String(20))
    feedback_comentario: Mapped[str | None] = mapped_column(Text)
    feedback_em: Mapped[dt.datetime | None] = mapped_column(DateTime(timezone=True))
