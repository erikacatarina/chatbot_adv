"""Catálogo do escritório fictício: clientes, processos, pessoas e advogados.

Este catálogo é a "fonte da verdade" dos dados de desenvolvimento.
Os documentos são gerados a partir dele e os metadados (cliente, processo,
área, sigilo) vão alimentar o controle de acesso nas próximas fases.

Todos os nomes de pessoas e empresas são INVENTADOS. Qualquer semelhança com
pessoas ou empresas reais é coincidência.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field

from . import identificadores as ids

SEMENTE = 42

ESCRITORIO = "Santa Catarina Advogados Associados"

# Níveis de sigilo (do menos para o mais restrito).
NIVEIS_SIGILO = {
    "interno": "Qualquer perfil com vínculo no cliente/processo (ou documento sem cliente).",
    "restrito": "Somente sócios e advogados com permissão no cliente/processo.",
    "confidencial": "Somente sócios e advogados da equipe do processo; estagiário nunca.",
}

AREAS = ["civel", "trabalhista", "tributario", "contratos"]


@dataclass
class Cliente:
    id: str
    nome: str
    tipo: str 
    documento: str  # CNPJ ou CPF fictício
    areas: list[str]
    extras: dict[str, str] = field(default_factory=dict)


@dataclass
class Processo:
    id: str
    numero: str
    cliente_id: str
    area: str
    polo: str  # "ativo" (cliente é autor) ou "passivo" (cliente é réu)
    parte_contraria: str
    tribunal: str
    vara: str
    assunto: str
    valor_causa: str
    ano: int


def montar_catalogo() -> dict:
    """Monta o catálogo completo de forma determinística (mesma semente, mesmo resultado)."""
    rng = random.Random(SEMENTE)

    advogados = {
        "socio": {"nome": "Érika Santa Catarina", "oab": "OAB/SP 187.452"},
        "trab": {"nome": "Rafael Moura Siqueira", "oab": "OAB/SP 298.731"},
        "trib": {"nome": "Camila Teixeira Brandão", "oab": "OAB/SP 315.906"},
        "civel": {"nome": "Bruno Lacerda Pimenta", "oab": "OAB/SP 402.118"},
        "estag": {"nome": "Lívia Duarte Campos", "oab": "OAB/SP 512.340-E"},
    }

    clientes = {
        "C001": Cliente("C001", "Padaria Pão de Ouro Ltda.", "PJ", ids.gerar_cnpj(rng), ["civel"]),
        "C002": Cliente(
            "C002", "Transportadora Rota Sul S.A.", "PJ", ids.gerar_cnpj(rng), ["trabalhista"]
        ),
        "C003": Cliente(
            "C003", "Construtora Horizonte Azul Ltda.", "PJ", ids.gerar_cnpj(rng), ["tributario"]
        ),
        "C004": Cliente(
            "C004",
            "Maria Aparecida Fontes",
            "PF",
            ids.gerar_cpf(rng),
            ["civel"],
            extras={
                "rg": ids.gerar_rg(rng),
                "telefone": ids.gerar_telefone(rng),
                "email": "maria.fontes.ficticia@exemplo.com.br",
                "endereco": (
                    "Rua das Acácias Imaginárias, 742, apto. 31, Vila Fictícia, "
                    "São Paulo/SP, CEP 04000-000"
                ),
                "profissao": "professora",
                "estado_civil": "divorciada",
            },
        ),
        "C005": Cliente(
            "C005", "TechNova Sistemas Ltda.", "PJ", ids.gerar_cnpj(rng), ["contratos"]
        ),
    }

    # Pessoas que aparecem nos documentos, mas não são clientes (dados pessoais de terceiros).
    terceiros = {
        "motorista": {
            "nome": "José Ricardo Tavares",
            "cpf": ids.gerar_cpf(rng),
            "telefone": ids.gerar_telefone(rng),
            "email": "jose.tavares.ficticio@exemplo.com.br",
            "ctps": f"{rng.randint(1000000, 9999999)} série {rng.randint(100, 999)}-SP",
        },
        "conferente": {"nome": "Antônio Carlos Ribeiro Neto", "cpf": ids.gerar_cpf(rng)},
        "perito": {"nome": "Eng. Marcos Vinícius Albuquerque", "crea": "CREA-SP 5.061.234.567"},
        "fornecedor": {"nome": "Fornos Industriais Brasa Forte Ltda.", "cnpj": ids.gerar_cnpj(rng)},
        "banco": {"nome": "Banco Horizonte Digital S.A.", "cnpj": ids.gerar_cnpj(rng)},
    }

    processos = {
        "P001": Processo(
            "P001",
            ids.gerar_numero_cnj(rng, 2024, 8, "26", "0100"),
            "C001",
            "civel",
            "ativo",
            terceiros["fornecedor"]["nome"],
            "TJSP",
            "3ª Vara Cível do Foro Central de São Paulo",
            "Rescisão contratual e indenização por vício em equipamento (forno industrial)",
            "R$ 186.400,00",
            2024,
        ),
        "P002": Processo(
            "P002",
            ids.gerar_numero_cnj(rng, 2024, 5, "02", "0061"),
            "C002",
            "trabalhista",
            "passivo",
            terceiros["motorista"]["nome"],
            "TRT-2",
            "61ª Vara do Trabalho de São Paulo",
            "Horas extras e tempo de espera de motorista profissional",
            "R$ 248.750,00",
            2024,
        ),
        "P003": Processo(
            "P003",
            ids.gerar_numero_cnj(rng, 2023, 5, "02", "0383"),
            "C002",
            "trabalhista",
            "passivo",
            terceiros["conferente"]["nome"],
            "TRT-2",
            "3ª Vara do Trabalho de Osasco",
            "Acúmulo de função (conferente e operador de empilhadeira)",
            "R$ 92.300,00",
            2023,
        ),
        "P004": Processo(
            "P004",
            ids.gerar_numero_cnj(rng, 2025, 8, "26", "0053"),
            "C003",
            "tributario",
            "ativo",
            "Município de São Paulo",
            "TJSP",
            "5ª Vara da Fazenda Pública da Capital",
            "Anulação de auto de infração de ISS – dedução de materiais na construção civil",
            "R$ 1.274.890,00",
            2025,
        ),
        "P005": Processo(
            "P005",
            ids.gerar_numero_cnj(rng, 2023, 4, "03", "6182"),
            "C003",
            "tributario",
            "passivo",
            "União (Fazenda Nacional)",
            "TRF-3",
            "4ª Vara de Execuções Fiscais de São Paulo",
            "Embargos à execução fiscal de PIS/COFINS – decadência e prescrição",
            "R$ 863.512,47",
            2023,
        ),
        "P006": Processo(
            "P006",
            ids.gerar_numero_cnj(rng, 2025, 8, "26", "0002"),
            "C004",
            "civel",
            "ativo",
            terceiros["banco"]["nome"],
            "TJSP",
            "2ª Vara do Juizado Especial Cível de Santo Amaro",
            "Inscrição indevida em cadastro de inadimplentes – dano moral",
            "R$ 30.000,00",
            2025,
        ),
    }

    return {
        "escritorio": ESCRITORIO,
        "advogados": advogados,
        "clientes": clientes,
        "terceiros": terceiros,
        "processos": processos,
    }
