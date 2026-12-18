"""Testes de máquina de estados e alteração de status (RF05, RN09, Seção 2)."""
import pytest
from fastapi.testclient import TestClient

from app.main import app
from tests.conftest import assert_erro_padrao, viagem_payload


def _criar_viagem_no_estado(client, estado_alvo: str) -> int:
    """Cria uma viagem e a leva até o estado inicial desejado usando transições válidas."""
    r = client.post("/api/v1/viagens", json=viagem_payload())
    assert r.status_code == 201
    vid = r.json()["id"]
    if estado_alvo == "AGENDADA":
        return vid
    if estado_alvo == "CANCELADA":
        assert client.patch(f"/api/v1/viagens/{vid}/status", json={"status": "CANCELADA"}).status_code == 200
        return vid
    if estado_alvo == "EM_TRANSITO":
        assert client.patch(f"/api/v1/viagens/{vid}/status", json={"status": "EM_TRANSITO"}).status_code == 200
        return vid
    if estado_alvo == "ENTREGUE":
        assert client.patch(f"/api/v1/viagens/{vid}/status", json={"status": "EM_TRANSITO"}).status_code == 200
        assert client.patch(f"/api/v1/viagens/{vid}/status", json={"status": "ENTREGUE"}).status_code == 200
        return vid
    raise ValueError(f"Estado desconhecido: {estado_alvo}")


@pytest.mark.parametrize(
    "origem,destino",
    [
        ("AGENDADA", "EM_TRANSITO"),  # CT-067
        ("AGENDADA", "CANCELADA"),    # CT-068
        ("EM_TRANSITO", "ENTREGUE"),  # CT-069
    ],
)
def test_transicoes_validas(client, relogio_fixo, origem, destino):
    """CT-067 a CT-069 (TE): transições permitidas por RN09 retornam 200 com status atualizado."""
    vid = _criar_viagem_no_estado(client, origem)
    r = client.patch(f"/api/v1/viagens/{vid}/status", json={"status": destino})
    assert r.status_code == 200
    assert r.json()["status"] == destino


@pytest.mark.xfail(reason="DEF-12: transição EM_TRANSITO -> CANCELADA é aceita com 200 em vez de 409 (RN09)")
def test_em_transito_para_cancelada_rejeitada(client, relogio_fixo):
    """CT-070 (TE): apenas viagens AGENDADA podem ser canceladas; EM_TRANSITO -> CANCELADA deve dar 409."""
    vid = _criar_viagem_no_estado(client, "EM_TRANSITO")
    r = client.patch(f"/api/v1/viagens/{vid}/status", json={"status": "CANCELADA"})
    assert_erro_padrao(r, 409, campo_esperado="status")


@pytest.mark.parametrize(
    "origem,destino",
    [
        # CT-071: a partir de AGENDADA
        ("AGENDADA", "AGENDADA"),
        ("AGENDADA", "ENTREGUE"),
        # CT-072: a partir de EM_TRANSITO (exceto CANCELADA, testada em CT-070)
        ("EM_TRANSITO", "AGENDADA"),
        ("EM_TRANSITO", "EM_TRANSITO"),
        # CT-073: a partir de ENTREGUE (estado final)
        ("ENTREGUE", "AGENDADA"),
        ("ENTREGUE", "EM_TRANSITO"),
        ("ENTREGUE", "ENTREGUE"),
        ("ENTREGUE", "CANCELADA"),
        # CT-074: a partir de CANCELADA (estado final)
        ("CANCELADA", "AGENDADA"),
        ("CANCELADA", "EM_TRANSITO"),
        ("CANCELADA", "ENTREGUE"),
        ("CANCELADA", "CANCELADA"),
    ],
)
def test_transicoes_proibidas_409(client, relogio_fixo, origem, destino):
    """CT-071 a CT-074 (TE): transições proibidas e auto-transições devem retornar 409 no formato padrão."""
    vid = _criar_viagem_no_estado(client, origem)
    r = client.patch(f"/api/v1/viagens/{vid}/status", json={"status": destino})
    assert_erro_padrao(r, 409, campo_esperado="status")


@pytest.mark.xfail(reason="DEF-14: status inexistente em PATCH /status gera KeyError (500) em vez de 422 (RF05)")
def test_alterar_status_invalido_422(client, relogio_fixo):
    """CT-075 (TE): status fora dos valores existentes deve retornar 422 no formato padrão."""
    vid = _criar_viagem_no_estado(client, "AGENDADA")
    with TestClient(app, raise_server_exceptions=False) as c_no_raise:
        r = c_no_raise.patch(f"/api/v1/viagens/{vid}/status", json={"status": "FINALIZADA"})
    assert_erro_padrao(r, 422, campo_esperado="status")


@pytest.mark.xfail(reason="DEF-15: resposta 404 em PATCH /status retorna {'detail': ...} em vez de {'erros': [...]} (Seção 2)")
def test_alterar_status_viagem_inexistente_404_formato_padrao(client):
    """CT-076 (TE): viagem inexistente em PATCH /status deve retornar 404 no formato padrão (AMB-08)."""
    r = client.patch("/api/v1/viagens/999/status", json={"status": "EM_TRANSITO"})
    assert_erro_padrao(r, 404)
