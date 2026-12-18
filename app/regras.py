"""Regras de negócio: validação de cotações e viagens, transições de status."""
from decimal import Decimal

from app import config, relogio, repositorio
from app.modelos import CotacaoEntrada, StatusViagem, ViagemEntrada
from app.validacoes import cpf_valido, normalizar_cpf, placa_valida

TRANSICOES = {
    StatusViagem.AGENDADA: {StatusViagem.EM_TRANSITO, StatusViagem.CANCELADA},
    StatusViagem.EM_TRANSITO: {StatusViagem.ENTREGUE, StatusViagem.CANCELADA},
    StatusViagem.ENTREGUE: set(),
    StatusViagem.CANCELADA: set(),
}

STATUS_ATIVOS = {StatusViagem.AGENDADA}


def _erro(campo: str, mensagem: str) -> dict:
    return {"campo": campo, "mensagem": mensagem}


def validar_cotacao(dados: CotacaoEntrada) -> list[dict]:
    erros = []
    tipo = config.TIPOS_VEICULO.get(dados.tipo_veiculo)
    if tipo is None:
        erros.append(_erro("tipo_veiculo", f"Tipo de veículo inválido. Use um de: {', '.join(config.TIPOS_VEICULO)}"))

    d = dados.distancia_km
    if d != d.quantize(Decimal("0.1")):
        erros.append(_erro("distancia_km", "A distância deve ter no máximo uma casa decimal"))
    elif not (config.DISTANCIA_MIN_KM <= d <= config.DISTANCIA_MAX_KM):
        erros.append(_erro("distancia_km", f"A distância deve estar entre {config.DISTANCIA_MIN_KM} e {config.DISTANCIA_MAX_KM} km"))

    if dados.peso_carga_kg <= 0:
        erros.append(_erro("peso_carga_kg", "O peso da carga deve ser maior que zero"))
    elif tipo is not None and dados.peso_carga_kg >= tipo["carga_max_kg"]:
        erros.append(_erro("peso_carga_kg", f"Peso acima do máximo de {tipo['carga_max_kg']} kg para {dados.tipo_veiculo}"))

    if not (0 <= dados.pracas_pedagio <= config.MAX_PRACAS_PEDAGIO):
        erros.append(_erro("pracas_pedagio", f"O número de praças deve estar entre 0 e {config.MAX_PRACAS_PEDAGIO}"))
    return erros


def validar_viagem(dados: ViagemEntrada) -> list[dict]:
    erros = validar_cotacao(dados)

    if not placa_valida(dados.placa):
        erros.append(_erro("placa", "Placa inválida"))
    if not cpf_valido(dados.motorista_cpf):
        erros.append(_erro("motorista_cpf", "CPF inválido"))
    nome = dados.motorista_nome.strip()
    if not nome or len(nome) > 100:
        erros.append(_erro("motorista_nome", "O nome deve ter entre 1 e 100 caracteres"))

    origem, destino = dados.origem.strip(), dados.destino.strip()
    if not origem:
        erros.append(_erro("origem", "A origem é obrigatória"))
    if not destino:
        erros.append(_erro("destino", "O destino é obrigatório"))
    if origem and destino and origem.casefold() == destino.casefold():
        erros.append(_erro("destino", "Origem e destino devem ser diferentes"))

    hoje = relogio.agora_utc().date()
    if dados.data_partida < hoje:
        erros.append(_erro("data_partida", "A data de partida não pode estar no passado"))
    elif (dados.data_partida - hoje).days >= config.JANELA_AGENDAMENTO_DIAS:
        erros.append(_erro("data_partida", f"A partida deve ocorrer em até {config.JANELA_AGENDAMENTO_DIAS} dias"))

    if dados.carga_perigosa and dados.motorista_mopp is False:
        erros.append(_erro("motorista_mopp", "Carga perigosa exige motorista com curso MOPP"))
    return erros


def motorista_ocupado(cpf: str, data_partida) -> bool:
    cpf = normalizar_cpf(cpf)
    return any(
        v["motorista_cpf"] == cpf and v["data_partida"] == data_partida and v["status"] in STATUS_ATIVOS
        for v in repositorio.todas()
    )


def transicao_permitida(atual: StatusViagem, novo: StatusViagem) -> bool:
    return novo in TRANSICOES[atual]
