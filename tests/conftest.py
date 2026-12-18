"""Fixtures e utilitários compartilhados pela suíte de testes da RotaCerta API."""
from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient

from app import relogio, repositorio
from app.main import app

# Instante padrão determinístico: 2026-06-15 15:00 UTC = 2026-06-15 12:00 America/Recife.
DATA_HORA_PADRAO_UTC = datetime(2026, 6, 15, 15, 0, 0, tzinfo=timezone.utc)
HOJE_PADRAO = "2026-06-15"

# CPFs puramente fictícios com dígitos verificadores matematicamente válidos (Receita Federal).
CPFS_VALIDOS = [
    "10000000019",
    "10000000280",
    "10000000361",
    "10000000442",
    "10000000523",
    "10000000604",
    "10000000795",
    "10000000876",
    "10000000957",
    "10000001171",
    "10000001252",
    "10000001333",
]


@pytest.fixture
def client():
    """Cliente HTTP em processo, com o repositório vazio a cada teste."""
    repositorio.limpar()
    with TestClient(app) as c:
        yield c
    repositorio.limpar()


@pytest.fixture
def relogio_fixo(monkeypatch):
    """Fixa app.relogio.agora_utc() em um instante determinístico e permite alterá-lo no teste."""
    instante = {"atual": DATA_HORA_PADRAO_UTC}

    def _agora():
        return instante["atual"]

    monkeypatch.setattr(relogio, "agora_utc", _agora)

    def _definir(novo_instante_utc: datetime):
        instante["atual"] = novo_instante_utc

    return _definir


def viagem_payload(**overrides) -> dict:
    """Retorna um payload válido padrão para POST /api/v1/viagens, permitindo sobrescritas."""
    base = {
        "tipo_veiculo": "TRUCK",
        "distancia_km": 100,
        "peso_carga_kg": 8000,
        "carga_perigosa": False,
        "pracas_pedagio": 2,
        "placa": "ABC1234",
        "motorista_nome": "Carlos Souza",
        "motorista_cpf": "529.982.247-25",
        "motorista_mopp": False,
        "origem": "Recife",
        "destino": "Salvador",
        "data_partida": "2026-06-20",
    }
    base.update(overrides)
    return base


def assert_erro_padrao(resp, status_esperado: int, campo_esperado: str | None = None) -> list[dict]:
    """Verifica status HTTP e o contrato padrão de erro da Seção 2 da especificação."""
    assert resp.status_code == status_esperado, f"Esperado {status_esperado}, obtido {resp.status_code}: {resp.text}"
    corpo = resp.json()
    assert isinstance(corpo, dict), f"Corpo deve ser objeto JSON, obtido: {corpo!r}"
    assert "erros" in corpo, f"Chave 'erros' ausente no corpo: {corpo!r}"
    erros = corpo["erros"]
    assert isinstance(erros, list) and len(erros) >= 1, f"Lista 'erros' deve ser não vazia: {corpo!r}"
    for item in erros:
        assert isinstance(item, dict)
        assert isinstance(item.get("campo"), str)
        assert isinstance(item.get("mensagem"), str) and item["mensagem"].strip() != ""
    if campo_esperado is not None:
        campos = [e["campo"] for e in erros]
        assert campo_esperado in campos, f"Campo {campo_esperado!r} não encontrado em {campos}"
    return erros
