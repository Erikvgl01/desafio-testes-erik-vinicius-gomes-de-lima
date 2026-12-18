"""Parâmetros de negócio da RotaCerta (valores fictícios, apenas para o desafio)."""
from decimal import Decimal

TIPOS_VEICULO = {
    "VUC": {"eixos": 2, "carga_max_kg": 3000, "custo_km": Decimal("2.10"), "carga_descarga": Decimal("80.00")},
    "TOCO": {"eixos": 2, "carga_max_kg": 6000, "custo_km": Decimal("2.80"), "carga_descarga": Decimal("120.00")},
    "TRUCK": {"eixos": 3, "carga_max_kg": 14000, "custo_km": Decimal("3.50"), "carga_descarga": Decimal("180.00")},
    "CARRETA": {"eixos": 5, "carga_max_kg": 33000, "custo_km": Decimal("4.90"), "carga_descarga": Decimal("260.00")},
    "BITREM": {"eixos": 7, "carga_max_kg": 45000, "custo_km": Decimal("6.20"), "carga_descarga": Decimal("340.00")},
}

# Eixos cobrados nas praças de pedágio
EIXOS_PEDAGIO = {"VUC": 2, "TOCO": 2, "TRUCK": 3, "CARRETA": 5, "BITREM": 6}

TARIFA_PEDAGIO_POR_EIXO = Decimal("7.40")
ADICIONAL_CARGA_PERIGOSA = Decimal("0.20")
DESCONTO_LONGA_DISTANCIA = Decimal("0.10")
DISTANCIA_DESCONTO_KM = 1000

DISTANCIA_MIN_KM = 1
DISTANCIA_MAX_KM = 3000
MAX_PRACAS_PEDAGIO = 50
JANELA_AGENDAMENTO_DIAS = 90
FUSO_HORARIO = "America/Recife"

TAMANHO_PAGINA_PADRAO = 10
TAMANHO_PAGINA_MAX = 50
