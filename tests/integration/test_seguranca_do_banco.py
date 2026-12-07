"""Menor privilégio e regras de integridade que protegem os dados.

Cada teste tenta fazer algo PROIBIDO e confere que o banco recusa.
"""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from sqlalchemy import Connection, text
from sqlalchemy.exc import DBAPIError, IntegrityError, ProgrammingError

from tests.integration.conftest import BancoTeste

pytestmark = pytest.mark.integracao

SHA_A = "a" * 64
SHA_B = "b" * 64


@pytest.fixture
def admin(banco_migrado: BancoTeste) -> Iterator[Connection]:
    """Conexão de superusuário com dois clientes, um processo de cada e um usuário."""
    with banco_migrado.motor().connect() as c:
        c.execute(
            text("""
            INSERT INTO assistente.clientes (codigo, nome, tipo_pessoa) VALUES
                ('C001', 'Cliente Fictício A', 'PJ'), ('C002', 'Cliente Fictício B', 'PJ');
            INSERT INTO assistente.processos (codigo, numero_cnj, cliente_id, area) VALUES
                ('P001', '0000001-00.2024.8.26.0100', 1, 'civel'),
                ('P002', '0000002-00.2024.8.26.0100', 2, 'civel');
            INSERT INTO assistente.usuarios (email, nome, perfil) VALUES
                ('adv@exemplo.com.br', 'Advogada Fictícia', 'advogado');
            """)
        )
        c.commit()
        yield c


def _inserir_documento(
    c: Connection, *, cliente: int | None, processo: int | None, sha: str
) -> int:
    return int(
        c.execute(
            text("""
            INSERT INTO assistente.documentos
                (cliente_id, processo_id, titulo, tipo_documento, area, nivel_sigilo, origem,
                 nome_arquivo, formato, sha256, tamanho_bytes)
            VALUES (:cli, :proc, 'Doc', 'peticao_inicial', 'civel', 'restrito', 'escritorio',
                    'doc.pdf', 'pdf', :sha, 100)
            RETURNING id
            """),
            {"cli": cliente, "proc": processo, "sha": sha},
        ).scalar_one()
    )


# --------------------------------------------------------------------------- menor privilégio


def test_app_nao_pode_criar_tabela(banco_migrado: BancoTeste) -> None:
    with (
        banco_migrado.motor("app").connect() as c,
        pytest.raises(ProgrammingError, match="permission"),
    ):
        c.execute(text("CREATE TABLE assistente.invasora (id int)"))


def test_app_nao_pode_alterar_nem_apagar_tabela(banco_migrado: BancoTeste) -> None:
    with banco_migrado.motor("app").connect() as c:
        with pytest.raises(ProgrammingError, match="owner"):
            c.execute(text("ALTER TABLE assistente.documentos ADD COLUMN x int"))
        c.rollback()
        with pytest.raises(ProgrammingError, match="owner"):
            c.execute(text("DROP TABLE assistente.consultas_log"))


def test_app_nao_altera_regras_de_sigilo(banco_migrado: BancoTeste) -> None:
    with banco_migrado.motor("app").connect() as c:
        assert c.execute(text("SELECT count(*) FROM assistente.regras_sigilo")).scalar() == 7
        with pytest.raises(ProgrammingError, match="permission"):
            c.execute(
                text("INSERT INTO assistente.regras_sigilo VALUES ('estagiario', 'confidencial')")
            )


def test_app_registra_log_mas_nao_apaga_nem_reescreve(
    banco_migrado: BancoTeste, admin: Connection
) -> None:
    with banco_migrado.motor("app").connect() as c:
        log_id = c.execute(
            text("""
            INSERT INTO assistente.consultas_log (usuario_id, pergunta, status)
            VALUES (1, 'pergunta de teste', 'respondida') RETURNING id
            """)
        ).scalar_one()
        # pode registrar feedback (privilégio por coluna)...
        c.execute(
            text(
                "UPDATE assistente.consultas_log SET feedback = 'util', feedback_em = now() "
                "WHERE id = :i"
            ),
            {"i": log_id},
        )
        c.commit()
        # ...mas não pode reescrever a resposta...
        with pytest.raises(ProgrammingError, match="permission"):
            c.execute(text("UPDATE assistente.consultas_log SET resposta = 'adulterada'"))
        c.rollback()
        # ...nem apagar o histórico.
        with pytest.raises(ProgrammingError, match="permission"):
            c.execute(text("DELETE FROM assistente.consultas_log"))


# --------------------------------------------------------------------------- integridade


def test_documento_nao_pode_apontar_processo_de_outro_cliente(admin: Connection) -> None:
    """Cliente 1 + processo do cliente 2 = combinação impossível (FK composta)."""
    with pytest.raises(IntegrityError, match="fk_documentos_processo_do_mesmo_cliente"):
        _inserir_documento(admin, cliente=1, processo=2, sha=SHA_A)


def test_documento_com_processo_exige_cliente(admin: Connection) -> None:
    with pytest.raises(IntegrityError, match="processo_exige_cliente"):
        _inserir_documento(admin, cliente=None, processo=1, sha=SHA_A)


def test_mesmo_arquivo_nao_entra_duas_vezes(admin: Connection) -> None:
    """Idempotência: o hash SHA-256 é único."""
    _inserir_documento(admin, cliente=1, processo=1, sha=SHA_A)
    with pytest.raises(IntegrityError, match="uq_documentos_sha256"):
        _inserir_documento(admin, cliente=1, processo=1, sha=SHA_A)


def test_so_uma_versao_vigente_por_documento(admin: Connection) -> None:
    original = _inserir_documento(admin, cliente=1, processo=1, sha=SHA_A)
    nova = _inserir_documento(admin, cliente=1, processo=1, sha=SHA_B)
    with pytest.raises(IntegrityError, match="uq_documentos_uma_versao_vigente"):
        admin.execute(
            text(
                "UPDATE assistente.documentos SET documento_original_id = :o, versao = 2 "
                "WHERE id = :n"
            ),
            {"o": original, "n": nova},
        )
    admin.rollback()
    # O jeito certo: a versão antiga deixa de ser vigente na mesma transação.
    original = _inserir_documento(admin, cliente=1, processo=1, sha=SHA_A)
    nova = _inserir_documento(admin, cliente=1, processo=1, sha=SHA_B)
    admin.execute(
        text("UPDATE assistente.documentos SET vigente = false WHERE id = :o"), {"o": original}
    )
    admin.execute(
        text(
            "UPDATE assistente.documentos SET documento_original_id = :o, versao = 2 WHERE id = :n"
        ),
        {"o": original, "n": nova},
    )


def test_permissao_e_para_cliente_ou_processo_nunca_ambos(admin: Connection) -> None:
    with pytest.raises(IntegrityError, match="cliente_xor_processo"):
        admin.execute(
            text(
                "INSERT INTO assistente.permissoes (usuario_id, cliente_id, processo_id) "
                "VALUES (1, 1, 1)"
            )
        )
    admin.rollback()
    with pytest.raises(IntegrityError, match="cliente_xor_processo"):
        admin.execute(text("INSERT INTO assistente.permissoes (usuario_id) VALUES (1)"))


def test_permissao_ativa_nao_duplica_mas_pode_ser_reconcedida_apos_revogar(
    admin: Connection,
) -> None:
    sql = "INSERT INTO assistente.permissoes (usuario_id, cliente_id) VALUES (1, 1)"
    admin.execute(text(sql))
    with pytest.raises(IntegrityError, match="uq_permissoes_ativa_cliente"):
        admin.execute(text(sql))
    admin.rollback()
    admin.execute(text(sql))
    admin.execute(text("UPDATE assistente.permissoes SET revogada_em = now()"))
    admin.execute(text(sql))  # histórico preservado + nova permissão ativa
    total = admin.execute(text("SELECT count(*) FROM assistente.permissoes")).scalar()
    assert total == 2


def test_numero_de_processo_fora_do_padrao_cnj_e_recusado(admin: Connection) -> None:
    with pytest.raises(IntegrityError, match="formato_cnj"):
        admin.execute(
            text("""INSERT INTO assistente.processos (codigo, numero_cnj, cliente_id, area)
                    VALUES ('P9', '123456', 1, 'civel')""")
        )


def test_embedding_com_dimensao_errada_e_recusado(admin: Connection) -> None:
    doc = _inserir_documento(admin, cliente=1, processo=1, sha=SHA_A)
    with pytest.raises(DBAPIError, match="1024"):
        admin.execute(
            text("""INSERT INTO assistente.chunks
                    (documento_id, ordem, texto, posicao_inicial, posicao_final,
                     modelo_embedding, versao_modelo_embedding, embedding)
                    VALUES (:d, 0, 'x', 0, 1, 'm', 'v', '[1,2,3]')"""),
            {"d": doc},
        )


def test_apagar_documento_apaga_seus_chunks(admin: Connection) -> None:
    """Eliminação (LGPD, art. 18): nenhum trecho órfão sobra no índice."""
    doc = _inserir_documento(admin, cliente=1, processo=1, sha=SHA_A)
    admin.execute(
        text("""INSERT INTO assistente.chunks
                (documento_id, ordem, texto, posicao_inicial, posicao_final,
                 modelo_embedding, versao_modelo_embedding)
                VALUES (:d, 0, 'trecho', 0, 6, 'm', 'v'), (:d, 1, 'outro', 6, 11, 'm', 'v')"""),
        {"d": doc},
    )
    admin.execute(text("DELETE FROM assistente.documentos WHERE id = :d"), {"d": doc})
    assert admin.execute(text("SELECT count(*) FROM assistente.chunks")).scalar() == 0


def test_busca_textual_entende_portugues(admin: Connection) -> None:
    """'contratos' encontra 'contrato' (radical), e o caminho estrutural também é pesquisável."""
    doc = _inserir_documento(admin, cliente=1, processo=1, sha=SHA_A)
    admin.execute(
        text("""INSERT INTO assistente.chunks
                (documento_id, ordem, texto, caminho_estrutural, posicao_inicial, posicao_final,
                 modelo_embedding, versao_modelo_embedding)
                VALUES (:d, 0, 'Rescisão do contrato por vício redibitório.',
                        'Petição inicial > II – DO DIREITO', 0, 40, 'm', 'v')"""),
        {"d": doc},
    )
    achou = admin.execute(
        text("""SELECT count(*) FROM assistente.chunks
                WHERE texto_busca @@ plainto_tsquery('portuguese', :q)"""),
        {"q": "contratos direito"},
    ).scalar()
    assert achou == 1
