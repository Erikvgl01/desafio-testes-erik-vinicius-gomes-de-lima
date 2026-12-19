"""Testes de validação no agendamento de viagens (RF02, RN01, RN02, RN03, RN08, RN11, Seção 2 e 5)."""
from datetime import datetime, timezone

import pytest

from tests.conftest import assert_erro_padrao, viagem_payload


# ---------------------------------------------------------------------------
# Grupo 1 — Valor-limite: nome do motorista (RN03)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("nome", ["", "   ", "\t\n"])
def test_motorista_nome_vazio_rejeitado(client, relogio_fixo, nome):
    """CT-016 (AVL): nome vazio ou apenas espaços deve retornar 422."""
    r = client.post("/api/v1/viagens", json=viagem_payload(motorista_nome=nome))
    assert_erro_padrao(r, 422, campo_esperado="motorista_nome")


@pytest.mark.parametrize(
    "nome_entrada,nome_esperado",
    [
        (" A ", "A"),
        (" " + "A" * 100 + " ", "A" * 100),
    ],
)
def test_motorista_nome_limites_validos(client, relogio_fixo, nome_entrada, nome_esperado):
    """CT-017 (AVL): nome com 1 e 100 caracteres úteis (desconsiderando espaços nas pontas) é aceito."""
    r = client.post("/api/v1/viagens", json=viagem_payload(motorista_nome=nome_entrada))
    assert r.status_code == 201
    assert r.json()["motorista_nome"] == nome_esperado


def test_motorista_nome_acima_limite_rejeitado(client, relogio_fixo):
    """CT-018 (AVL): nome com 101 caracteres úteis deve retornar 422."""
    r = client.post("/api/v1/viagens", json=viagem_payload(motorista_nome="A" * 101))
    assert_erro_padrao(r, 422, campo_esperado="motorista_nome")


# ---------------------------------------------------------------------------
# Grupo 1 — Valor-limite: data de partida e fuso America/Recife (RN08, Seção 2)
# ---------------------------------------------------------------------------


def test_data_partida_passado_rejeitada(client, relogio_fixo):
    """CT-019 (AVL): data anterior a hoje (2026-06-14) deve retornar 422."""
    r = client.post("/api/v1/viagens", json=viagem_payload(data_partida="2026-06-14"))
    assert_erro_padrao(r, 422, campo_esperado="data_partida")


def test_data_partida_hoje_aceita(client, relogio_fixo):
    """CT-020 (AVL): data igual a hoje (2026-06-15) deve ser aceita."""
    r = client.post("/api/v1/viagens", json=viagem_payload(data_partida="2026-06-15"))
    assert r.status_code == 201
    assert r.json()["data_partida"] == "2026-06-15"


@pytest.mark.xfail(reason="DEF-11: data de partida exatamente a 90 dias de hoje é rejeitada com 422 (RN08)")
def test_data_partida_exatamente_90_dias_aceita(client, relogio_fixo):
    """CT-021 (AVL): data exatamente a 90 dias de hoje (2026-09-13) deve ser aceita (inclusive)."""
    r = client.post("/api/v1/viagens", json=viagem_payload(data_partida="2026-09-13"))
    assert r.status_code == 201
    assert r.json()["data_partida"] == "2026-09-13"


def test_data_partida_91_dias_rejeitada(client, relogio_fixo):
    """CT-022 (AVL): data a 91 dias de hoje (2026-09-14) deve retornar 422."""
    r = client.post("/api/v1/viagens", json=viagem_payload(data_partida="2026-09-14"))
    assert_erro_padrao(r, 422, campo_esperado="data_partida")


@pytest.mark.xfail(reason="DEF-10: validação de data_partida usa data em UTC em vez de America/Recife (Seção 2/RN08)")
def test_data_partida_fuso_america_recife_hoje(client, relogio_fixo):
    """CT-023 (AVL): às 01:30 UTC de 2026-06-16 ainda é 22:30 de 2026-06-15 em America/Recife."""
    relogio_fixo(datetime(2026, 6, 16, 1, 30, 0, tzinfo=timezone.utc))
    r = client.post("/api/v1/viagens", json=viagem_payload(data_partida="2026-06-15"))
    assert r.status_code == 201
    assert r.json()["data_partida"] == "2026-06-15"


def test_data_partida_fuso_recife_apos_meia_noite_rejeita_ontem(client, relogio_fixo):
    """CT-079 (AVL): às 03:00 UTC de 2026-06-16 já é 00:00 de 2026-06-16 em America/Recife; 2026-06-15 é passado."""
    relogio_fixo(datetime(2026, 6, 16, 3, 0, 0, tzinfo=timezone.utc))
    r = client.post("/api/v1/viagens", json=viagem_payload(data_partida="2026-06-15"))
    assert_erro_padrao(r, 422, campo_esperado="data_partida")


def test_data_partida_fuso_recife_acima_90_dias_rejeitada(client, relogio_fixo):
    """CT-080 (AVL): às 01:30 UTC de 2026-06-16 (hoje=2026-06-15 em Recife), 2026-09-14 está a +91 dias -> 422."""
    relogio_fixo(datetime(2026, 6, 16, 1, 30, 0, tzinfo=timezone.utc))
    r = client.post("/api/v1/viagens", json=viagem_payload(data_partida="2026-09-14"))
    assert_erro_padrao(r, 422, campo_esperado="data_partida")


# ---------------------------------------------------------------------------
# Grupo 2 — Partição de equivalência: placa (RN01)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "placa_entrada,placa_normalizada",
    [
        ("ABC1234", "ABC1234"),
        ("ABC-1234", "ABC1234"),
        ("  ABC-1234  ", "ABC1234"),
        ("ABC1D23", "ABC1D23"),
        ("  QWE4R56  ", "QWE4R56"),
    ],
)
def test_placa_valida_maiuscula_normalizada(client, relogio_fixo, placa_entrada, placa_normalizada):
    """CT-030 (PE): placas válidas (antiga e Mercosul) em maiúsculas são aceitas e normalizadas."""
    r = client.post("/api/v1/viagens", json=viagem_payload(placa=placa_entrada))
    assert r.status_code == 201
    assert r.json()["placa"] == placa_normalizada


@pytest.mark.xfail(reason="DEF-07: normalização de placa não converte letras minúsculas para maiúsculas (RN01)")
@pytest.mark.parametrize(
    "placa_entrada,placa_normalizada",
    [
        ("abc1234", "ABC1234"),
        ("abc-1234", "ABC1234"),
        ("abc1d23", "ABC1D23"),
        ("  AbC-1234  ", "ABC1234"),
    ],
)
def test_placa_minuscula_aceita_e_normalizada(client, relogio_fixo, placa_entrada, placa_normalizada):
    """CT-031 (PE): placas válidas em minúsculas ou caixa mista devem ser aceitas e normalizadas."""
    r = client.post("/api/v1/viagens", json=viagem_payload(placa=placa_entrada))
    assert r.status_code == 201
    assert r.json()["placa"] == placa_normalizada


@pytest.mark.parametrize("placa_invalida", ["AB12345", "ABCD123", "1234567", "ABC123", "", "ABC12D3"])
def test_placa_invalida_rejeitada(client, relogio_fixo, placa_invalida):
    """CT-032 (PE): placas fora dos formatos antigo e Mercosul devem retornar 422."""
    r = client.post("/api/v1/viagens", json=viagem_payload(placa=placa_invalida))
    assert_erro_padrao(r, 422, campo_esperado="placa")


# ---------------------------------------------------------------------------
# Grupo 2 — Partição de equivalência: CPF do motorista (RN02)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "cpf_entrada,cpf_esperado",
    [
        ("529.982.247-25", "52998224725"),
        ("52998224725", "52998224725"),
        ("100.000.000-19", "10000000019"),
    ],
)
def test_cpf_valido_formatos_e_normalizacao(client, relogio_fixo, cpf_entrada, cpf_esperado):
    """CT-033 (PE): CPFs válidos com e sem pontuação são aceitos e armazenados com 11 dígitos."""
    r = client.post("/api/v1/viagens", json=viagem_payload(motorista_cpf=cpf_entrada))
    assert r.status_code == 201
    assert r.json()["motorista_cpf"] == cpf_esperado


@pytest.mark.xfail(reason="DEF-08: validação de CPF rejeita CPFs válidos cujo cálculo de DV resulta em 10 -> 0 (RN02)")
@pytest.mark.parametrize(
    "cpf_entrada,cpf_esperado",
    [
        ("10000000108", "10000000108"),     # d1: (soma*10)%11 == 10 -> 0
        ("100.000.028-10", "10000002810"),  # d2: (soma*10)%11 == 10 -> 0
    ],
)
def test_cpf_valido_com_dv_zero_resto_dez_aceito(client, relogio_fixo, cpf_entrada, cpf_esperado):
    """CT-034 (PE): CPFs válidos pela Receita Federal com DV = 0 (resto 10) devem ser aceitos."""
    r = client.post("/api/v1/viagens", json=viagem_payload(motorista_cpf=cpf_entrada))
    assert r.status_code == 201
    assert r.json()["motorista_cpf"] == cpf_esperado


@pytest.mark.xfail(reason="DEF-09: validação de CPF aceita CPFs com os 11 dígitos iguais (RN02)")
@pytest.mark.parametrize("cpf_repetido", ["111.111.111-11", "00000000000", "222.222.222-22"])
def test_cpf_digitos_iguais_rejeitado(client, relogio_fixo, cpf_repetido):
    """CT-035 (PE): CPFs com os 11 dígitos iguais devem ser rejeitados com 422."""
    r = client.post("/api/v1/viagens", json=viagem_payload(motorista_cpf=cpf_repetido))
    assert_erro_padrao(r, 422, campo_esperado="motorista_cpf")


@pytest.mark.parametrize("cpf_invalido", ["529.982.247-26", "1234567890", "529982247250", ""])
def test_cpf_invalido_rejeitado(client, relogio_fixo, cpf_invalido):
    """CT-036 (PE): CPFs com DV errado ou tamanho incorreto devem retornar 422."""
    r = client.post("/api/v1/viagens", json=viagem_payload(motorista_cpf=cpf_invalido))
    assert_erro_padrao(r, 422, campo_esperado="motorista_cpf")


# ---------------------------------------------------------------------------
# Grupo 2 — Partição de equivalência: origem, destino e múltiplos erros (RN03, Seção 5)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "origem,destino,campo_erro",
    [
        ("", "Salvador", "origem"),
        ("   ", "Salvador", "origem"),
        ("Recife", "", "destino"),
        ("Recife", "   ", "destino"),
        ("Recife", "recife", "destino"),
        ("  Recife ", "RECIFE", "destino"),
    ],
)
def test_origem_e_destino_invalidos(client, relogio_fixo, origem, destino, campo_erro):
    """CT-037 (PE): origem/destino vazios ou iguais (case-insensitive) devem retornar 422 (AMB-04)."""
    r = client.post("/api/v1/viagens", json=viagem_payload(origem=origem, destino=destino))
    assert_erro_padrao(r, 422, campo_esperado=campo_erro)


def test_multiplos_erros_retornados_juntos(client, relogio_fixo):
    """CT-038 (PE): múltiplas violações de RN01-RN08/RN11 devem retornar uma entrada por campo inválido."""
    r = client.post("/api/v1/viagens", json=viagem_payload(
        tipo_veiculo="MOTO",
        placa="INVALIDA",
        motorista_cpf="529.982.247-26",
        origem="Recife",
        destino="recife",
    ))
    erros = assert_erro_padrao(r, 422)
    campos = {e["campo"] for e in erros}
    assert {"tipo_veiculo", "placa", "motorista_cpf", "destino"}.issubset(campos)


# ---------------------------------------------------------------------------
# Grupo 3B — Tabela de decisão: carga perigosa x curso MOPP (RN11, RF02)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "carga_perigosa,incluir_mopp,mopp_valor,mopp_esperado",
    [
        (False, False, None, False),  # CT-055
        (False, True, False, False),  # CT-056
        (False, True, True, True),    # CT-057
        (True, True, True, True),     # CT-058
    ],
)
def test_mopp_tabela_decisao_validos(
    client, relogio_fixo, carga_perigosa, incluir_mopp, mopp_valor, mopp_esperado
):
    """CT-055 a CT-058 (TD): combinações permitidas de carga_perigosa e motorista_mopp."""
    payload = viagem_payload(carga_perigosa=carga_perigosa)
    if incluir_mopp:
        payload["motorista_mopp"] = mopp_valor
    else:
        payload.pop("motorista_mopp", None)
    r = client.post("/api/v1/viagens", json=payload)
    assert r.status_code == 201
    assert r.json()["motorista_mopp"] is mopp_esperado


def test_carga_perigosa_com_mopp_false_rejeitada(client, relogio_fixo):
    """CT-059 (TD): carga_perigosa=True com motorista_mopp=False deve retornar 422."""
    r = client.post("/api/v1/viagens", json=viagem_payload(carga_perigosa=True, motorista_mopp=False))
    assert_erro_padrao(r, 422, campo_esperado="motorista_mopp")


@pytest.mark.xfail(reason="DEF-06: carga_perigosa=True com motorista_mopp omitido é aceita em vez de 422 (RF02/RN11)")
def test_carga_perigosa_com_mopp_omitido_rejeitada(client, relogio_fixo):
    """CT-060 (TD): motorista_mopp omitido assume padrão false; com carga_perigosa=True deve retornar 422."""
    payload = viagem_payload(carga_perigosa=True)
    payload.pop("motorista_mopp", None)
    r = client.post("/api/v1/viagens", json=payload)
    assert_erro_padrao(r, 422, campo_esperado="motorista_mopp")
