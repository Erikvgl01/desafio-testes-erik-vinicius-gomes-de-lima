"""Cálculo de frete mínimo e pedágio."""
from decimal import Decimal

from app import config


def calcular(tipo_veiculo: str, distancia_km: Decimal, carga_perigosa: bool, pracas_pedagio: int) -> dict:
    tipo = config.TIPOS_VEICULO[tipo_veiculo]
    distancia = float(distancia_km)

    componente_km = float(tipo["custo_km"]) * distancia
    frete = componente_km + float(tipo["carga_descarga"])
    if carga_perigosa:
        frete = frete * (1 + float(config.ADICIONAL_CARGA_PERIGOSA))
    if distancia > config.DISTANCIA_DESCONTO_KM:
        frete = frete * (1 - float(config.DESCONTO_LONGA_DISTANCIA))
    frete = round(frete, 2)

    eixos = config.EIXOS_PEDAGIO[tipo_veiculo]
    pedagio = round(float(config.TARIFA_PEDAGIO_POR_EIXO) * eixos * pracas_pedagio, 2)

    total = round(frete + pedagio, 2)
    return {
        "frete_minimo": f"{frete:.2f}",
        "pedagio": f"{pedagio:.2f}",
        "valor_total": f"{total:.2f}",
    }
