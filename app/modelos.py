"""Modelos de entrada da API."""
from datetime import date
from decimal import Decimal
from enum import Enum
from typing import Optional

from pydantic import BaseModel


class StatusViagem(str, Enum):
    AGENDADA = "AGENDADA"
    EM_TRANSITO = "EM_TRANSITO"
    ENTREGUE = "ENTREGUE"
    CANCELADA = "CANCELADA"


class CotacaoEntrada(BaseModel):
    tipo_veiculo: str
    distancia_km: Decimal
    peso_carga_kg: int
    carga_perigosa: bool = False
    pracas_pedagio: int = 0


class ViagemEntrada(CotacaoEntrada):
    placa: str
    motorista_nome: str
    motorista_cpf: str
    motorista_mopp: Optional[bool] = None
    origem: str
    destino: str
    data_partida: date


class StatusEntrada(BaseModel):
    status: str
