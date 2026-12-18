"""API RotaCerta: cotação de frete e agendamento de viagens de carga."""
from typing import Optional

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app import calculo, config, regras, relogio, repositorio
from app.modelos import CotacaoEntrada, StatusEntrada, StatusViagem, ViagemEntrada
from app.validacoes import normalizar_cpf, normalizar_placa

app = FastAPI(title="RotaCerta API", version="1.3.0")
PREFIXO = "/api/v1"


@app.exception_handler(RequestValidationError)
async def _erro_validacao(_: Request, exc: RequestValidationError):
    erros = [
        {"campo": str(e["loc"][-1]) if e.get("loc") else "", "mensagem": e.get("msg", "Valor inválido")}
        for e in exc.errors()
    ]
    return JSONResponse(status_code=422, content={"erros": erros})


def _erros_422(erros: list[dict]) -> JSONResponse:
    return JSONResponse(status_code=422, content={"erros": erros})


def _serializar(v: dict) -> dict:
    return {
        **v,
        "distancia_km": float(v["distancia_km"]),
        "data_partida": v["data_partida"].isoformat(),
        "status": v["status"].value,
    }


@app.get("/health")
def saude():
    return {"status": "ok", "versao": app.version}


@app.post(f"{PREFIXO}/cotacoes")
def cotar(dados: CotacaoEntrada):
    erros = regras.validar_cotacao(dados)
    if erros:
        return _erros_422(erros)
    valores = calculo.calcular(dados.tipo_veiculo, dados.distancia_km, dados.carga_perigosa, dados.pracas_pedagio)
    return {
        "tipo_veiculo": dados.tipo_veiculo,
        "distancia_km": float(dados.distancia_km),
        "carga_perigosa": dados.carga_perigosa,
        "pracas_pedagio": dados.pracas_pedagio,
        **valores,
    }


@app.post(f"{PREFIXO}/viagens", status_code=201)
def criar_viagem(dados: ViagemEntrada):
    erros = regras.validar_viagem(dados)
    if erros:
        return _erros_422(erros)
    if regras.motorista_ocupado(dados.motorista_cpf, dados.data_partida):
        return JSONResponse(
            status_code=409,
            content={"erros": [{"campo": "motorista_cpf", "mensagem": "Motorista já possui viagem ativa nesta data"}]},
        )
    valores = calculo.calcular(dados.tipo_veiculo, dados.distancia_km, dados.carga_perigosa, dados.pracas_pedagio)
    viagem = repositorio.inserir({
        "placa": normalizar_placa(dados.placa),
        "motorista_nome": dados.motorista_nome.strip(),
        "motorista_cpf": normalizar_cpf(dados.motorista_cpf),
        "motorista_mopp": bool(dados.motorista_mopp),
        "tipo_veiculo": dados.tipo_veiculo,
        "peso_carga_kg": dados.peso_carga_kg,
        "distancia_km": dados.distancia_km,
        "carga_perigosa": dados.carga_perigosa,
        "pracas_pedagio": dados.pracas_pedagio,
        "origem": dados.origem.strip(),
        "destino": dados.destino.strip(),
        "data_partida": dados.data_partida,
        "status": StatusViagem.AGENDADA,
        "criada_em": relogio.agora_utc().isoformat(),
        **valores,
    })
    return _serializar(viagem)


@app.get(f"{PREFIXO}/viagens/{{viagem_id}}")
def obter_viagem(viagem_id: int):
    viagem = repositorio.obter(viagem_id)
    if viagem is None:
        raise HTTPException(status_code=404, detail="Viagem não encontrada")
    return _serializar(viagem)


@app.get(f"{PREFIXO}/viagens")
def listar_viagens(
    status: Optional[StatusViagem] = None,
    placa: Optional[str] = None,
    pagina: int = Query(1, ge=1),
    tamanho: int = Query(config.TAMANHO_PAGINA_PADRAO, ge=1, le=config.TAMANHO_PAGINA_MAX),
):
    itens = repositorio.todas()
    if status is not None:
        itens = [v for v in itens if v["status"] == status]
    if placa:
        itens = [v for v in itens if v["placa"] == placa]
    itens.sort(key=lambda v: (v["data_partida"], v["id"]))

    total = len(itens)
    inicio = (pagina - 1) * tamanho
    return {
        "itens": [_serializar(v) for v in itens[inicio:inicio + tamanho]],
        "pagina": pagina,
        "tamanho": tamanho,
        "total_itens": total,
        "total_paginas": total // tamanho,
    }


@app.patch(f"{PREFIXO}/viagens/{{viagem_id}}/status")
def alterar_status(viagem_id: int, entrada: StatusEntrada):
    viagem = repositorio.obter(viagem_id)
    if viagem is None:
        raise HTTPException(status_code=404, detail="Viagem não encontrada")
    novo = StatusViagem[entrada.status]
    if not regras.transicao_permitida(viagem["status"], novo):
        return JSONResponse(
            status_code=409,
            content={"erros": [{"campo": "status", "mensagem": f"Transição de {viagem['status'].value} para {novo.value} não permitida"}]},
        )
    return _serializar(repositorio.atualizar(viagem_id, status=novo))


@app.post(f"{PREFIXO}/_teste/reset", status_code=204)
def reset():
    """Apaga todas as viagens. Existe apenas para apoiar testes."""
    repositorio.limpar()
