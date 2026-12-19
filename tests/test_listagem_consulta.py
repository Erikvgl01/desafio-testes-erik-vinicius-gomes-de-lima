"""Testes de consulta e listagem de viagens (RF03, RF04, Seção 2)."""
import pytest

from tests.conftest import CPFS_VALIDOS, assert_erro_padrao, viagem_payload


# ---------------------------------------------------------------------------
# RF03 — Consulta por ID
# ---------------------------------------------------------------------------


@pytest.mark.xfail(reason="DEF-15: resposta 404 retorna {'detail': ...} em vez do formato padrão {'erros': [...]} (Seção 2)")
def test_consultar_viagem_inexistente_404_formato_padrao(client):
    """CT-040 (PE): GET /api/v1/viagens/{id} inexistente deve retornar 404 no formato padrão (AMB-08)."""
    r = client.get("/api/v1/viagens/999")
    assert_erro_padrao(r, 404)


# ---------------------------------------------------------------------------
# RF04 — Limites de paginação (AVL)
# ---------------------------------------------------------------------------


def test_listar_pagina_zero_rejeitada(client):
    """CT-024 (AVL): pagina=0 deve retornar 422 no formato padrão."""
    r = client.get("/api/v1/viagens", params={"pagina": 0})
    assert_erro_padrao(r, 422, campo_esperado="pagina")


@pytest.mark.parametrize("tamanho", [0, 51])
def test_listar_tamanho_fora_limites_rejeitado(client, tamanho):
    """CT-025 (AVL): tamanho fora do intervalo [1, 50] deve retornar 422."""
    r = client.get("/api/v1/viagens", params={"tamanho": tamanho})
    assert_erro_padrao(r, 422, campo_esperado="tamanho")


def test_listar_limites_validos_paginacao(client, relogio_fixo):
    """CT-026 (AVL): limites pagina=1 com tamanho=1 e tamanho=50 são aceitos."""
    assert client.post("/api/v1/viagens", json=viagem_payload()).status_code == 201

    r1 = client.get("/api/v1/viagens", params={"pagina": 1, "tamanho": 1})
    assert r1.status_code == 200
    c1 = r1.json()
    assert c1["pagina"] == 1
    assert c1["tamanho"] == 1
    assert c1["total_itens"] == 1
    assert c1["total_paginas"] == 1
    assert len(c1["itens"]) == 1

    r50 = client.get("/api/v1/viagens", params={"pagina": 1, "tamanho": 50})
    assert r50.status_code == 200
    c50 = r50.json()
    assert c50["pagina"] == 1
    assert c50["tamanho"] == 50
    assert c50["total_itens"] == 1
    assert len(c50["itens"]) == 1


# ---------------------------------------------------------------------------
# RF04 — Listagem vazia, ordenação, filtros e paginação (PE)
# ---------------------------------------------------------------------------


def test_listar_vazio(client):
    """CT-041 (PE): listagem sem viagens retorna total_itens=0 e total_paginas=0."""
    r = client.get("/api/v1/viagens")
    assert r.status_code == 200
    assert r.json() == {
        "itens": [],
        "pagina": 1,
        "tamanho": 10,
        "total_itens": 0,
        "total_paginas": 0,
    }


def test_listar_ordenacao_data_e_desempate_id(client, relogio_fixo):
    """CT-042 (PE): ordenação por data_partida crescente e desempate por id crescente."""
    v_tarde = client.post("/api/v1/viagens", json=viagem_payload(
        motorista_cpf=CPFS_VALIDOS[0], data_partida="2026-06-25"
    )).json()
    v_empate_1 = client.post("/api/v1/viagens", json=viagem_payload(
        motorista_cpf=CPFS_VALIDOS[1], data_partida="2026-06-18"
    )).json()
    v_empate_2 = client.post("/api/v1/viagens", json=viagem_payload(
        motorista_cpf=CPFS_VALIDOS[2], data_partida="2026-06-18"
    )).json()

    r = client.get("/api/v1/viagens")
    assert r.status_code == 200
    ids = [item["id"] for item in r.json()["itens"]]
    assert ids == [v_empate_1["id"], v_empate_2["id"], v_tarde["id"]]


def test_listar_filtro_status(client, relogio_fixo):
    """CT-043 (PE): filtro por status válido retorna apenas correspondentes; status inválido retorna 422."""
    v1 = client.post("/api/v1/viagens", json=viagem_payload(motorista_cpf=CPFS_VALIDOS[0])).json()
    v2 = client.post("/api/v1/viagens", json=viagem_payload(motorista_cpf=CPFS_VALIDOS[1])).json()
    assert client.patch(f"/api/v1/viagens/{v2['id']}/status", json={"status": "EM_TRANSITO"}).status_code == 200

    r_ok = client.get("/api/v1/viagens", params={"status": "EM_TRANSITO"})
    assert r_ok.status_code == 200
    assert [i["id"] for i in r_ok.json()["itens"]] == [v2["id"]]
    assert r_ok.json()["total_itens"] == 1
    assert v1["id"] not in [i["id"] for i in r_ok.json()["itens"]]

    r_inv = client.get("/api/v1/viagens", params={"status": "INEXISTENTE"})
    assert_erro_padrao(r_inv, 422, campo_esperado="status")


def test_listar_filtro_placa_exata(client, relogio_fixo):
    """CT-044 (PE): filtro por placa já normalizada retorna apenas as viagens daquela placa (RF04)."""
    v1 = client.post("/api/v1/viagens", json=viagem_payload(placa="ABC-1234", motorista_cpf=CPFS_VALIDOS[0])).json()
    client.post("/api/v1/viagens", json=viagem_payload(placa="QWE4R56", motorista_cpf=CPFS_VALIDOS[1]))

    r = client.get("/api/v1/viagens", params={"placa": "ABC1234"})
    assert r.status_code == 200
    assert [i["id"] for i in r.json()["itens"]] == [v1["id"]]


def test_listar_filtros_combinados_status_e_placa(client, relogio_fixo):
    """CT-084 (PE): filtros status e placa combinados aplicam interseção correta (RF04)."""
    client.post("/api/v1/viagens", json=viagem_payload(placa="ABC1234", motorista_cpf=CPFS_VALIDOS[0]))
    v_alvo = client.post("/api/v1/viagens", json=viagem_payload(placa="ABC1234", motorista_cpf=CPFS_VALIDOS[1])).json()
    v_outra_placa = client.post("/api/v1/viagens", json=viagem_payload(placa="QWE4R56", motorista_cpf=CPFS_VALIDOS[2])).json()

    assert client.patch(f"/api/v1/viagens/{v_alvo['id']}/status", json={"status": "EM_TRANSITO"}).status_code == 200
    assert client.patch(f"/api/v1/viagens/{v_outra_placa['id']}/status", json={"status": "EM_TRANSITO"}).status_code == 200

    r = client.get("/api/v1/viagens", params={"status": "EM_TRANSITO", "placa": "ABC1234"})
    assert r.status_code == 200
    corpo = r.json()
    assert corpo["total_itens"] == 1
    assert [i["id"] for i in corpo["itens"]] == [v_alvo["id"]]


@pytest.mark.xfail(reason="DEF-16: filtro placa em GET /api/v1/viagens não normaliza a placa (RF04/RN01)")
@pytest.mark.parametrize("placa_filtro", ["ABC-1234", "abc1234", "abc-1234", "  ABC-1234  "])
def test_listar_filtro_placa_normalizada(client, relogio_fixo, placa_filtro):
    """CT-044 (PE): filtro placa deve normalizar hífen, caixa e espaços conforme RN01."""
    v1 = client.post("/api/v1/viagens", json=viagem_payload(placa="ABC-1234", motorista_cpf=CPFS_VALIDOS[0])).json()

    r = client.get("/api/v1/viagens", params={"placa": placa_filtro})
    assert r.status_code == 200
    assert r.json()["total_itens"] == 1
    assert r.json()["itens"][0]["id"] == v1["id"]


@pytest.mark.xfail(reason="DEF-17: total_paginas usa divisão inteira truncada (total // tamanho) em vez de teto (RF04)")
def test_listar_paginacao_total_paginas_teto(client, relogio_fixo):
    """CT-045 (PE): total_paginas deve arredondar para cima quando total_itens não é múltiplo de tamanho."""
    for i in range(3):
        assert client.post(
            "/api/v1/viagens",
            json=viagem_payload(motorista_cpf=CPFS_VALIDOS[i], data_partida="2026-06-20"),
        ).status_code == 201

    r_3 = client.get("/api/v1/viagens", params={"pagina": 1, "tamanho": 10})
    assert r_3.status_code == 200
    assert r_3.json()["total_itens"] == 3
    assert r_3.json()["total_paginas"] == 1

    for i in range(3, 11):
        assert client.post(
            "/api/v1/viagens",
            json=viagem_payload(motorista_cpf=CPFS_VALIDOS[i], data_partida="2026-06-20"),
        ).status_code == 201

    r_p1 = client.get("/api/v1/viagens", params={"pagina": 1, "tamanho": 10})
    assert r_p1.status_code == 200
    assert r_p1.json()["total_itens"] == 11
    assert r_p1.json()["total_paginas"] == 2
    assert len(r_p1.json()["itens"]) == 10

    r_p2 = client.get("/api/v1/viagens", params={"pagina": 2, "tamanho": 10})
    assert r_p2.status_code == 200
    assert len(r_p2.json()["itens"]) == 1
    assert r_p2.json()["total_paginas"] == 2

    r_p3 = client.get("/api/v1/viagens", params={"pagina": 3, "tamanho": 10})
    assert r_p3.status_code == 200
    assert r_p3.json()["itens"] == []
    assert r_p3.json()["total_itens"] == 11
    assert r_p3.json()["total_paginas"] == 2


def test_listar_pagina_alem_do_total(client, relogio_fixo):
    """CT-083 (PE): página além de total_paginas retorna 200 com itens vazios e total_itens preservado (AMB-07)."""
    for i in range(2):
        assert client.post(
            "/api/v1/viagens",
            json=viagem_payload(motorista_cpf=CPFS_VALIDOS[i], data_partida="2026-06-20"),
        ).status_code == 201

    r = client.get("/api/v1/viagens", params={"pagina": 2, "tamanho": 2})
    assert r.status_code == 200
    corpo = r.json()
    assert corpo["itens"] == []
    assert corpo["total_itens"] == 2
    assert corpo["total_paginas"] == 1
