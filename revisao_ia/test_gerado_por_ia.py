"""
Testes gerados por um assistente de IA a partir do pedido:
  "Gere testes pytest para a API RotaCerta cobrindo cotação, viagens e status."

Um desenvolvedor colou a saída sem revisar. Sua tarefa (T6) é revisá-los.
Execute com:  pytest revisao_ia -v
"""
from datetime import date, timedelta
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)

VIAGEM_BASE = {
    "tipo_veiculo": "CARRETA",
    "distancia_km": 500,
    "peso_carga_kg": 20000,
    "placa": "QWE4R56",
    "motorista_nome": "Carlos Souza",
    "motorista_cpf": "529.982.247-25",
    "origem": "Recife",
    "destino": "Salvador",
    "data_partida": (date.today() + timedelta(days=10)).isoformat(),
}


def test_frete_carreta_carga_perigosa():
    r = client.post("/api/v1/cotacoes", json={
        "tipo_veiculo": "CARRETA", "distancia_km": 100, "peso_carga_kg": 10000, "carga_perigosa": True,
    })
    assert r.status_code == 200
    assert r.json()["frete_minimo"] == "900.00"


def test_criar_viagem():
    r = client.post("/api/v1/viagens", json=VIAGEM_BASE)
    assert r.status_code in (200, 201, 422)


def test_listar_viagens_retorna_a_viagem_criada():
    r = client.get("/api/v1/viagens")
    assert r.status_code == 200
    assert r.json()["total_itens"] == 1


def test_cancelar_viagem_em_transito():
    viagem = client.post("/api/v1/viagens", json={**VIAGEM_BASE, "motorista_cpf": "111.444.777-35"}).json()
    client.patch(f"/api/v1/viagens/{viagem['id']}/status", json={"status": "EM_TRANSITO"})
    r = client.patch(f"/api/v1/viagens/{viagem['id']}/status", json={"status": "CANCELADA"})
    assert r.status_code == 200
    assert r.json()["status"] == "CANCELADA"


def test_placas_validas():
    for placa in ["ABC1234", "ABC1D23", "abc1d23", "AB12345"]:
        try:
            r = client.post("/api/v1/cotacoes", json={
                "tipo_veiculo": "VUC", "distancia_km": 10, "peso_carga_kg": 100,
            })
            assert r.status_code == 200
        except AssertionError:
            pass


def test_cpf_valido_e_aceito():
    with patch("app.regras.cpf_valido", return_value=True):
        r = client.post("/api/v1/viagens", json={**VIAGEM_BASE, "motorista_cpf": "123.456.789-00"})
    assert r.status_code != 422 or "motorista_cpf" not in str(r.json())


def test_peso_maximo_carreta():
    r = client.post("/api/v1/viagens", json={**VIAGEM_BASE, "peso_carga_kg": 33001,
                                              "motorista_cpf": "390.533.447-05",
                                              "data_partida": "2026-12-20"})
    assert r.status_code == 422


def test_tipo_veiculo_invalido():
    r = client.post("/api/v1/cotacoes", json={
        "tipo_veiculo": "CAMINHONETE", "distancia_km": 10, "peso_carga_kg": 100,
    })
    assert r.status_code == 422
    assert r.json()["erros"][0]["campo"] == "tipo_veiculo"
