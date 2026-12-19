"""Testes de agendamento, disponibilidade do motorista e rotas de apoio (RF02, RF03, RF06, RN10)."""
from datetime import datetime

import pytest

from tests.conftest import DATA_HORA_PADRAO_UTC, assert_erro_padrao, viagem_payload

CAMPOS_RESPOSTA_VIAGEM = {
    "id",
    "placa",
    "motorista_nome",
    "motorista_cpf",
    "motorista_mopp",
    "tipo_veiculo",
    "peso_carga_kg",
    "distancia_km",
    "carga_perigosa",
    "pracas_pedagio",
    "origem",
    "destino",
    "data_partida",
    "status",
    "frete_minimo",
    "pedagio",
    "valor_total",
    "criada_em",
}


def test_criar_e_consultar_viagem_sucesso(client, relogio_fixo):
    """CT-039 (PE): cria viagem (201), verifica normalização, valores financeiros e consulta (200)."""
    payload = viagem_payload(
        tipo_veiculo="TRUCK",
        distancia_km=100,
        peso_carga_kg=8000,
        carga_perigosa=False,
        pracas_pedagio=2,
        placa="  ABC-1234  ",
        motorista_nome="  Carlos Souza  ",
        motorista_cpf="529.982.247-25",
        origem="  Recife ",
        destino=" Salvador  ",
        data_partida="2026-06-20",
    )
    cotacao = client.post("/api/v1/cotacoes", json={
        "tipo_veiculo": payload["tipo_veiculo"],
        "distancia_km": payload["distancia_km"],
        "peso_carga_kg": payload["peso_carga_kg"],
        "carga_perigosa": payload["carga_perigosa"],
        "pracas_pedagio": payload["pracas_pedagio"],
    }).json()

    r = client.post("/api/v1/viagens", json=payload)
    assert r.status_code == 201
    viagem = r.json()

    assert set(viagem.keys()) == CAMPOS_RESPOSTA_VIAGEM
    assert isinstance(viagem["id"], int) and viagem["id"] >= 1
    assert viagem["status"] == "AGENDADA"
    assert viagem["placa"] == "ABC1234"
    assert viagem["motorista_nome"] == "Carlos Souza"
    assert viagem["motorista_cpf"] == "52998224725"
    assert viagem["motorista_mopp"] is False
    assert viagem["tipo_veiculo"] == "TRUCK"
    assert viagem["peso_carga_kg"] == 8000
    assert viagem["distancia_km"] == 100
    assert viagem["carga_perigosa"] is False
    assert viagem["pracas_pedagio"] == 2
    assert viagem["origem"] == "Recife"
    assert viagem["destino"] == "Salvador"
    assert viagem["data_partida"] == "2026-06-20"
    assert viagem["frete_minimo"] == cotacao["frete_minimo"] == "530.00"
    assert viagem["pedagio"] == cotacao["pedagio"] == "44.40"
    assert viagem["valor_total"] == cotacao["valor_total"] == "574.40"

    # Valida que criada_em é timestamp ISO 8601 com fuso e corresponde exatamente ao relógio simulado (AMB-06)
    criada_em = datetime.fromisoformat(viagem["criada_em"])
    assert criada_em.tzinfo is not None
    assert criada_em == DATA_HORA_PADRAO_UTC

    # RF03: consulta por ID retorna exatamente a viagem criada
    r_get = client.get(f"/api/v1/viagens/{viagem['id']}")
    assert r_get.status_code == 200
    assert r_get.json() == viagem


def test_ids_sequenciais(client, relogio_fixo):
    """CT-081 (PE): viagens criadas recebem IDs inteiros sequenciais crescentes (RF02, AMB-13)."""
    v1 = client.post("/api/v1/viagens", json=viagem_payload(data_partida="2026-06-20")).json()
    v2 = client.post("/api/v1/viagens", json=viagem_payload(data_partida="2026-06-21")).json()
    assert v2["id"] == v1["id"] + 1


@pytest.mark.xfail(
    reason="DEF-01: cálculo financeiro no agendamento com carga perigosa aplica +20% sobre frete total em vez de só distância (RF02/RN06)"
)
def test_viagem_carga_perigosa_usa_mesma_regra_financeira_da_cotacao(client, relogio_fixo):
    """CT-082 (TD): agendamento com carga_perigosa=True calcula frete pelas mesmas regras da cotação (RF02, RN06)."""
    r = client.post("/api/v1/viagens", json=viagem_payload(
        tipo_veiculo="CARRETA",
        distancia_km=100,
        peso_carga_kg=10000,
        carga_perigosa=True,
        motorista_mopp=True,
        pracas_pedagio=0,
    ))
    assert r.status_code == 201
    viagem = r.json()
    # RN06: 4.90 * 100 * 1.20 + 260.00 = 588.00 + 260.00 = 848.00
    assert viagem["frete_minimo"] == "848.00"
    assert viagem["pedagio"] == "0.00"
    assert viagem["valor_total"] == "848.00"


def test_rotas_de_apoio_health_e_reset(client, relogio_fixo):
    """CT-046 (PE): GET /health e POST /api/v1/_teste/reset funcionam conforme RF06 (AMB-17)."""
    r_health = client.get("/health")
    assert r_health.status_code == 200
    corpo_health = r_health.json()
    assert corpo_health["status"] == "ok"
    assert isinstance(corpo_health["versao"], str) and corpo_health["versao"].startswith("1.3")

    r_create = client.post("/api/v1/viagens", json=viagem_payload())
    assert r_create.status_code == 201
    assert client.get("/api/v1/viagens").json()["total_itens"] == 1

    r_reset = client.post("/api/v1/_teste/reset")
    assert r_reset.status_code == 204
    assert client.get("/api/v1/viagens").json()["total_itens"] == 0


# ---------------------------------------------------------------------------
# Grupo 3C — Tabela de decisão: disponibilidade do motorista (RN10)
# ---------------------------------------------------------------------------


def test_rn10_conflito_com_viagem_agendada(client, relogio_fixo):
    """CT-061 (TD): mesmo CPF (mesmo com formatação diferente) na mesma data com viagem AGENDADA -> 409."""
    r1 = client.post("/api/v1/viagens", json=viagem_payload(
        motorista_cpf="529.982.247-25",
        data_partida="2026-06-20",
    ))
    assert r1.status_code == 201

    r2 = client.post("/api/v1/viagens", json=viagem_payload(
        motorista_cpf="52998224725",
        data_partida="2026-06-20",
        placa="QWE4R56",
    ))
    assert_erro_padrao(r2, 409, campo_esperado="motorista_cpf")


@pytest.mark.xfail(reason="DEF-13: RN10 ignora viagens EM_TRANSITO ao verificar disponibilidade do motorista")
def test_rn10_conflito_com_viagem_em_transito(client, relogio_fixo):
    """CT-062 (TD): motorista com viagem EM_TRANSITO na mesma data não pode agendar outra -> 409."""
    v1 = client.post("/api/v1/viagens", json=viagem_payload(
        motorista_cpf="529.982.247-25",
        data_partida="2026-06-20",
    )).json()
    r_patch = client.patch(f"/api/v1/viagens/{v1['id']}/status", json={"status": "EM_TRANSITO"})
    assert r_patch.status_code == 200

    r2 = client.post("/api/v1/viagens", json=viagem_payload(
        motorista_cpf="529.982.247-25",
        data_partida="2026-06-20",
    ))
    assert_erro_padrao(r2, 409, campo_esperado="motorista_cpf")


def test_rn10_permite_apos_cancelada(client, relogio_fixo):
    """CT-063 (TD): viagem CANCELADA libera o motorista para novo agendamento na mesma data."""
    v1 = client.post("/api/v1/viagens", json=viagem_payload(data_partida="2026-06-20")).json()
    assert client.patch(f"/api/v1/viagens/{v1['id']}/status", json={"status": "CANCELADA"}).status_code == 200

    r2 = client.post("/api/v1/viagens", json=viagem_payload(data_partida="2026-06-20"))
    assert r2.status_code == 201


def test_rn10_permite_apos_entregue(client, relogio_fixo):
    """CT-064 (TD): viagem ENTREGUE libera o motorista para novo agendamento na mesma data."""
    v1 = client.post("/api/v1/viagens", json=viagem_payload(data_partida="2026-06-20")).json()
    assert client.patch(f"/api/v1/viagens/{v1['id']}/status", json={"status": "EM_TRANSITO"}).status_code == 200
    assert client.patch(f"/api/v1/viagens/{v1['id']}/status", json={"status": "ENTREGUE"}).status_code == 200

    r2 = client.post("/api/v1/viagens", json=viagem_payload(data_partida="2026-06-20"))
    assert r2.status_code == 201


def test_rn10_permite_outra_data_ou_outro_motorista(client, relogio_fixo):
    """CT-065 (TD): mesmo motorista em data diferente e outro motorista na mesma data são aceitos."""
    r1 = client.post("/api/v1/viagens", json=viagem_payload(
        motorista_cpf="529.982.247-25",
        data_partida="2026-06-20",
    ))
    assert r1.status_code == 201

    r2 = client.post("/api/v1/viagens", json=viagem_payload(
        motorista_cpf="529.982.247-25",
        data_partida="2026-06-21",
    ))
    assert r2.status_code == 201

    r3 = client.post("/api/v1/viagens", json=viagem_payload(
        motorista_cpf="100.000.000-19",
        data_partida="2026-06-20",
    ))
    assert r3.status_code == 201


def test_rn10_precedencia_validacoes_sobre_conflito(client, relogio_fixo):
    """CT-066 (TD): violações de RN01-RN08/RN11 devem retornar 422 antes da verificação de RN10 (409)."""
    r1 = client.post("/api/v1/viagens", json=viagem_payload(
        motorista_cpf="529.982.247-25",
        data_partida="2026-06-20",
    ))
    assert r1.status_code == 201

    # Mesmo CPF e mesma data (conflito RN10), mas também viola RN03 e RN11 -> deve dar 422
    r2 = client.post("/api/v1/viagens", json=viagem_payload(
        motorista_cpf="529.982.247-25",
        data_partida="2026-06-20",
        origem="Recife",
        destino="Recife",
        carga_perigosa=True,
        motorista_mopp=False,
    ))
    erros = assert_erro_padrao(r2, 422)
    campos = {e["campo"] for e in erros}
    assert {"destino", "motorista_mopp"}.issubset(campos)
