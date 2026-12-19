"""Testes de cotação de frete (RF01, RN04, RN05, RN06, RN07, Seção 5)."""
import re

import pytest
from fastapi.testclient import TestClient

from app.main import app
from tests.conftest import assert_erro_padrao

PADRAO_MONETARIO = re.compile(r"^\d+\.\d{2}$")


# ---------------------------------------------------------------------------
# Grupo 1 — Valor-limite: capacidade / peso (RN04)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("peso", [0, -1, -500])
def test_peso_abaixo_do_minimo_rejeitado(client, peso):
    """CT-001 (AVL): peso menor ou igual a zero deve retornar 422."""
    r = client.post("/api/v1/cotacoes", json={
        "tipo_veiculo": "VUC",
        "distancia_km": 10,
        "peso_carga_kg": peso,
    })
    assert_erro_padrao(r, 422, campo_esperado="peso_carga_kg")


def test_peso_minimo_valido_aceito(client):
    """CT-002 (AVL): peso igual a 1 kg deve ser aceito."""
    r = client.post("/api/v1/cotacoes", json={
        "tipo_veiculo": "VUC",
        "distancia_km": 10,
        "peso_carga_kg": 1,
    })
    assert r.status_code == 200
    corpo = r.json()
    # VUC: 2.10 * 10 + 80.00 = 101.00
    assert corpo["frete_minimo"] == "101.00"
    assert corpo["pedagio"] == "0.00"
    assert corpo["valor_total"] == "101.00"


@pytest.mark.xfail(reason="DEF-05: peso igual à carga máxima do veículo é rejeitado com 422 (RN04)")
@pytest.mark.parametrize(
    "tipo_veiculo,carga_max",
    [
        ("VUC", 3000),
        ("TOCO", 6000),
        ("TRUCK", 14000),
        ("CARRETA", 33000),
        ("BITREM", 45000),
    ],
)
def test_peso_igual_carga_maxima_aceito(client, tipo_veiculo, carga_max):
    """CT-003 (AVL): peso exatamente igual à carga máxima deve ser aceito (<= carga_max)."""
    r = client.post("/api/v1/cotacoes", json={
        "tipo_veiculo": tipo_veiculo,
        "distancia_km": 10,
        "peso_carga_kg": carga_max,
    })
    assert r.status_code == 200


@pytest.mark.parametrize(
    "tipo_veiculo,peso_acima",
    [
        ("VUC", 3001),
        ("TOCO", 6001),
        ("TRUCK", 14001),
        ("CARRETA", 33001),
        ("BITREM", 45001),
    ],
)
def test_peso_acima_carga_maxima_rejeitado(client, tipo_veiculo, peso_acima):
    """CT-004 (AVL): peso 1 kg acima da carga máxima deve retornar 422."""
    r = client.post("/api/v1/cotacoes", json={
        "tipo_veiculo": tipo_veiculo,
        "distancia_km": 10,
        "peso_carga_kg": peso_acima,
    })
    assert_erro_padrao(r, 422, campo_esperado="peso_carga_kg")


# ---------------------------------------------------------------------------
# Grupo 1 — Valor-limite: distância (RN05, RN06)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("distancia", [0.9, 0, -10])
def test_distancia_abaixo_minimo_rejeitada(client, distancia):
    """CT-005 (AVL): distância menor que 1 km deve retornar 422."""
    r = client.post("/api/v1/cotacoes", json={
        "tipo_veiculo": "VUC",
        "distancia_km": distancia,
        "peso_carga_kg": 100,
    })
    assert_erro_padrao(r, 422, campo_esperado="distancia_km")


def test_distancia_minima_valida(client):
    """CT-006 (AVL): distância igual a 1 km deve ser aceita."""
    r = client.post("/api/v1/cotacoes", json={
        "tipo_veiculo": "VUC",
        "distancia_km": 1,
        "peso_carga_kg": 100,
    })
    assert r.status_code == 200
    corpo = r.json()
    # VUC: 2.10 * 1 + 80.00 = 82.10
    assert corpo["frete_minimo"] == "82.10"
    assert corpo["pedagio"] == "0.00"
    assert corpo["valor_total"] == "82.10"


def test_distancia_uma_casa_decimal_valida(client):
    """CT-077 (AVL): distância fracionária com 1 casa decimal (1.5 km) é aceita (RN05, AMB-11)."""
    r = client.post("/api/v1/cotacoes", json={
        "tipo_veiculo": "VUC",
        "distancia_km": 1.5,
        "peso_carga_kg": 100,
    })
    assert r.status_code == 200
    corpo = r.json()
    # VUC: 2.10 * 1.5 + 80.00 = 3.15 + 80.00 = 83.15
    assert corpo["distancia_km"] == 1.5
    assert corpo["frete_minimo"] == "83.15"
    assert corpo["pedagio"] == "0.00"
    assert corpo["valor_total"] == "83.15"


def test_distancia_999_9_sem_desconto(client):
    """CT-007 (AVL): distância 999.9 km não recebe desconto de longa distância."""
    r = client.post("/api/v1/cotacoes", json={
        "tipo_veiculo": "CARRETA",
        "distancia_km": 999.9,
        "peso_carga_kg": 1000,
    })
    assert r.status_code == 200
    corpo = r.json()
    # 4.90 * 999.9 + 260.00 = 4899.51 + 260.00 = 5159.51
    assert corpo["frete_minimo"] == "5159.51"
    assert corpo["valor_total"] == "5159.51"


@pytest.mark.xfail(reason="DEF-02: desconto de 10% não é aplicado exatamente em 1000 km (RN06)")
def test_distancia_1000_recebe_desconto(client):
    """CT-008 (AVL): viagens a partir de 1000 km (inclusive) recebem 10% de desconto."""
    r = client.post("/api/v1/cotacoes", json={
        "tipo_veiculo": "VUC",
        "distancia_km": 1000,
        "peso_carga_kg": 100,
    })
    assert r.status_code == 200
    corpo = r.json()
    # (2.10 * 1000 + 80.00) * 0.90 = 2180.00 * 0.90 = 1962.00
    assert corpo["frete_minimo"] == "1962.00"
    assert corpo["valor_total"] == "1962.00"


def test_distancia_1000_1_recebe_desconto(client):
    """CT-009 (AVL): distância 1000.1 km recebe 10% de desconto."""
    r = client.post("/api/v1/cotacoes", json={
        "tipo_veiculo": "CARRETA",
        "distancia_km": 1000.1,
        "peso_carga_kg": 1000,
    })
    assert r.status_code == 200
    corpo = r.json()
    # (4.90 * 1000.1 + 260.00) * 0.90 = 5160.49 * 0.90 = 4644.441 -> 4644.44
    assert corpo["frete_minimo"] == "4644.44"
    assert corpo["valor_total"] == "4644.44"


def test_distancia_maxima_valida(client):
    """CT-010 (AVL): distância igual a 3000 km deve ser aceita com desconto de 10%."""
    r = client.post("/api/v1/cotacoes", json={
        "tipo_veiculo": "VUC",
        "distancia_km": 3000,
        "peso_carga_kg": 100,
    })
    assert r.status_code == 200
    corpo = r.json()
    # (2.10 * 3000 + 80.00) * 0.90 = 6380.00 * 0.90 = 5742.00
    assert corpo["frete_minimo"] == "5742.00"
    assert corpo["valor_total"] == "5742.00"


def test_distancia_acima_maximo_rejeitada(client):
    """CT-011 (AVL): distância 3000.1 km deve retornar 422."""
    r = client.post("/api/v1/cotacoes", json={
        "tipo_veiculo": "VUC",
        "distancia_km": 3000.1,
        "peso_carga_kg": 100,
    })
    assert_erro_padrao(r, 422, campo_esperado="distancia_km")


@pytest.mark.xfail(
    reason="DEF-18: distancia_km acima de 28 dígitos gera HTTP 500 (InvalidOperation em quantize) em vez de 422 (RN05/Seção 5)"
)
def test_distancia_extrema_acima_precisao_decimal_rejeitada_422(client):
    """CT-078 (AVL): número acima de 28 dígitos (> 3000 km) deve retornar 422, nunca HTTP 500."""
    with TestClient(app, raise_server_exceptions=False) as c_no_raise:
        r = c_no_raise.post("/api/v1/cotacoes", json={
            "tipo_veiculo": "VUC",
            "distancia_km": 10**29,
            "peso_carga_kg": 100,
        })
    assert_erro_padrao(r, 422, campo_esperado="distancia_km")


@pytest.mark.parametrize("distancia", [10.25, 1.01, 100.123])
def test_distancia_mais_de_uma_casa_decimal_rejeitada(client, distancia):
    """CT-012 (AVL): distância com mais de 1 casa decimal deve retornar 422."""
    r = client.post("/api/v1/cotacoes", json={
        "tipo_veiculo": "VUC",
        "distancia_km": distancia,
        "peso_carga_kg": 100,
    })
    assert_erro_padrao(r, 422, campo_esperado="distancia_km")


# ---------------------------------------------------------------------------
# Grupo 1 — Valor-limite: praças de pedágio (RF01, RN07)
# ---------------------------------------------------------------------------


def test_pracas_pedagio_negativo_rejeitado(client):
    """CT-013 (AVL): número negativo de praças de pedágio deve retornar 422."""
    r = client.post("/api/v1/cotacoes", json={
        "tipo_veiculo": "VUC",
        "distancia_km": 10,
        "peso_carga_kg": 100,
        "pracas_pedagio": -1,
    })
    assert_erro_padrao(r, 422, campo_esperado="pracas_pedagio")


@pytest.mark.parametrize("pracas,pedagio_esperado", [(0, "0.00"), (50, "740.00")])
def test_pracas_pedagio_limites_validos(client, pracas, pedagio_esperado):
    """CT-014 (AVL): limites 0 e 50 praças de pedágio devem ser aceitos."""
    r = client.post("/api/v1/cotacoes", json={
        "tipo_veiculo": "VUC",
        "distancia_km": 10,
        "peso_carga_kg": 100,
        "pracas_pedagio": pracas,
    })
    assert r.status_code == 200
    # VUC: 2 eixos -> 7.40 * 2 * 50 = 740.00
    assert r.json()["pedagio"] == pedagio_esperado


def test_pracas_pedagio_acima_maximo_rejeitado(client):
    """CT-015 (AVL): 51 praças de pedágio deve retornar 422."""
    r = client.post("/api/v1/cotacoes", json={
        "tipo_veiculo": "VUC",
        "distancia_km": 10,
        "peso_carga_kg": 100,
        "pracas_pedagio": 51,
    })
    assert_erro_padrao(r, 422, campo_esperado="pracas_pedagio")


# ---------------------------------------------------------------------------
# Grupo 2 — Partição de equivalência: veículo, contrato, schema (RF01, Seção 5)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("tipo_invalido", ["MOTO", "truck", "", "CAMINHONETE"])
def test_tipo_veiculo_invalido(client, tipo_invalido):
    """CT-027 (PE): tipos de veículo fora da tabela RN04 retornam 422 (AMB-01)."""
    r = client.post("/api/v1/cotacoes", json={
        "tipo_veiculo": tipo_invalido,
        "distancia_km": 10,
        "peso_carga_kg": 100,
    })
    assert_erro_padrao(r, 422, campo_esperado="tipo_veiculo")


def test_cotacao_contrato_e_nao_persiste(client):
    """CT-028 (PE): resposta 200 contém os 7 campos, formato monetário e não cria viagem (AMB-05)."""
    r = client.post("/api/v1/cotacoes", json={
        "tipo_veiculo": "TOCO",
        "distancia_km": 50,
        "peso_carga_kg": 1000,
    })
    assert r.status_code == 200
    corpo = r.json()
    campos_esperados = {
        "tipo_veiculo",
        "distancia_km",
        "carga_perigosa",
        "pracas_pedagio",
        "frete_minimo",
        "pedagio",
        "valor_total",
    }
    assert set(corpo.keys()) == campos_esperados
    assert corpo["carga_perigosa"] is False
    assert corpo["pracas_pedagio"] == 0
    for campo_valor in ("frete_minimo", "pedagio", "valor_total"):
        assert isinstance(corpo[campo_valor], str)
        assert PADRAO_MONETARIO.match(corpo[campo_valor])

    # Cotação não deve persistir viagem
    listagem = client.get("/api/v1/viagens")
    assert listagem.status_code == 200
    assert listagem.json()["total_itens"] == 0


@pytest.mark.parametrize(
    "payload,campo",
    [
        ({"distancia_km": 10, "peso_carga_kg": 100}, "tipo_veiculo"),
        ({"tipo_veiculo": "VUC", "peso_carga_kg": 100}, "distancia_km"),
        ({"tipo_veiculo": "VUC", "distancia_km": 10}, "peso_carga_kg"),
        ({"tipo_veiculo": "VUC", "distancia_km": "cem", "peso_carga_kg": 100}, "distancia_km"),
        ({"tipo_veiculo": "VUC", "distancia_km": 10, "peso_carga_kg": "mil"}, "peso_carga_kg"),
    ],
)
def test_cotacao_campos_ausentes_ou_tipo_invalido(client, payload, campo):
    """CT-029 (PE): campos obrigatórios ausentes ou tipos incompatíveis retornam 422 padrão."""
    r = client.post("/api/v1/cotacoes", json=payload)
    assert_erro_padrao(r, 422, campo_esperado=campo)


# ---------------------------------------------------------------------------
# Grupo 3 — Tabela de decisão: cálculo financeiro (RN04, RN06, RN07)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "tipo,distancia,pracas,frete_esp,pedagio_esp,total_esp",
    [
        ("VUC", 100, 0, "290.00", "0.00", "290.00"),          # CT-047
        ("TOCO", 100, 1, "400.00", "14.80", "414.80"),        # CT-048
        ("TRUCK", 100, 2, "530.00", "44.40", "574.40"),       # CT-049
        ("CARRETA", 100, 2, "750.00", "74.00", "824.00"),     # CT-050
    ],
)
def test_calculo_basico_por_veiculo(client, tipo, distancia, pracas, frete_esp, pedagio_esp, total_esp):
    """CT-047 a CT-050 (TD): cálculo de frete mínimo, pedágio e total sem adicionais/descontos."""
    r = client.post("/api/v1/cotacoes", json={
        "tipo_veiculo": tipo,
        "distancia_km": distancia,
        "peso_carga_kg": 1000,
        "carga_perigosa": False,
        "pracas_pedagio": pracas,
    })
    assert r.status_code == 200
    corpo = r.json()
    assert corpo["frete_minimo"] == frete_esp
    assert corpo["pedagio"] == pedagio_esp
    assert corpo["valor_total"] == total_esp


@pytest.mark.xfail(reason="DEF-04: pedágio do BITREM cobra 6 eixos em vez de 7 (RN04/RN07)")
def test_pedagio_bitrem_sete_eixos(client):
    """CT-051 (TD): BITREM possui 7 eixos (7.40 x 7 x 3 = 155.40)."""
    r = client.post("/api/v1/cotacoes", json={
        "tipo_veiculo": "BITREM",
        "distancia_km": 100,
        "peso_carga_kg": 10000,
        "carga_perigosa": False,
        "pracas_pedagio": 3,
    })
    assert r.status_code == 200
    corpo = r.json()
    # Frete: 6.20 * 100 + 340.00 = 960.00 | Pedágio: 7.40 * 7 * 3 = 155.40 | Total: 1115.40
    assert corpo["frete_minimo"] == "960.00"
    assert corpo["pedagio"] == "155.40"
    assert corpo["valor_total"] == "1115.40"


@pytest.mark.xfail(reason="DEF-01: acréscimo de 20% de carga perigosa incide sobre o frete total em vez de só distância (RN06)")
def test_calculo_carga_perigosa_incide_apenas_sobre_distancia(client):
    """CT-052 (TD): adicional de 20% incide apenas sobre o componente de distância."""
    r = client.post("/api/v1/cotacoes", json={
        "tipo_veiculo": "CARRETA",
        "distancia_km": 100,
        "peso_carga_kg": 10000,
        "carga_perigosa": True,
        "pracas_pedagio": 0,
    })
    assert r.status_code == 200
    corpo = r.json()
    # comp = 4.90 * 100 * 1.20 = 588.00 | frete = 588.00 + 260.00 = 848.00
    assert corpo["frete_minimo"] == "848.00"
    assert corpo["pedagio"] == "0.00"
    assert corpo["valor_total"] == "848.00"


@pytest.mark.xfail(reason="DEF-01 e DEF-02: combinação de carga perigosa (+20% só distância) com desconto de 10% em 1000 km (RN06)")
def test_calculo_carga_perigosa_e_desconto_1000km(client):
    """CT-053 (TD): carga perigosa + desconto de longa distância exatamente em 1000 km."""
    r = client.post("/api/v1/cotacoes", json={
        "tipo_veiculo": "CARRETA",
        "distancia_km": 1000,
        "peso_carga_kg": 10000,
        "carga_perigosa": True,
        "pracas_pedagio": 2,
    })
    assert r.status_code == 200
    corpo = r.json()
    # comp = 4.90 * 1000 * 1.20 = 5880.00
    # frete = (5880.00 + 260.00) * 0.90 = 6140.00 * 0.90 = 5526.00
    # pedagio = 7.40 * 5 * 2 = 74.00 | total = 5600.00
    assert corpo["frete_minimo"] == "5526.00"
    assert corpo["pedagio"] == "74.00"
    assert corpo["valor_total"] == "5600.00"


@pytest.mark.xfail(
    reason="DEF-03: cálculo usa float (perda de precisão binária) e round() (half-to-even) em vez de Decimal ROUND_HALF_UP (RN06)"
)
@pytest.mark.parametrize(
    "distancia,frete_esperado",
    [
        # 1000.3 km: decimal exato 3312.945, mas em float binário vira 3312.9449999999997 -> "3312.94"
        (1000.3, "3312.95"),
        # 1007.5 km: binário exato 3335.625 (26685/8), mas round() usa half-to-even -> "3335.62"
        (1007.5, "3335.63"),
    ],
)
def test_arredondamento_meio_para_cima(client, distancia, frete_esperado):
    """CT-054 (TD): empates .xx5 (inexato em float e exato em binário) devem arredondar meio para cima."""
    r = client.post("/api/v1/cotacoes", json={
        "tipo_veiculo": "TRUCK",
        "distancia_km": distancia,
        "peso_carga_kg": 5000,
        "carga_perigosa": False,
        "pracas_pedagio": 0,
    })
    assert r.status_code == 200
    corpo = r.json()
    assert corpo["frete_minimo"] == frete_esperado
    assert corpo["valor_total"] == frete_esperado
