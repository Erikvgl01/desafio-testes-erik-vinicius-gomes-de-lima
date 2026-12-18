"""Testes de exemplo. Servem como ponto de partida; amplie ou substitua à vontade."""


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_cotacao_truck_sem_adicionais(client):
    r = client.post("/api/v1/cotacoes", json={
        "tipo_veiculo": "TRUCK",
        "distancia_km": 100,
        "peso_carga_kg": 8000,
        "pracas_pedagio": 2,
    })
    assert r.status_code == 200
    corpo = r.json()
    # RN05: 3,50 x 100 + 180,00 = 530,00 | RN07: 7,40 x 3 eixos x 2 praças = 44,40
    assert corpo["frete_minimo"] == "530.00"
    assert corpo["pedagio"] == "44.40"
    assert corpo["valor_total"] == "574.40"


def test_tipo_de_veiculo_inexistente(client):
    r = client.post("/api/v1/cotacoes", json={
        "tipo_veiculo": "MOTO",
        "distancia_km": 10,
        "peso_carga_kg": 50,
    })
    assert r.status_code == 422
    assert any(e["campo"] == "tipo_veiculo" for e in r.json()["erros"])
