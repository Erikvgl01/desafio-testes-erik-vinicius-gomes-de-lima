"""Armazenamento em memória das viagens (não há banco de dados)."""
from threading import Lock

_viagens: dict[int, dict] = {}
_proximo_id = 1
_lock = Lock()


def limpar() -> None:
    global _proximo_id
    with _lock:
        _viagens.clear()
        _proximo_id = 1


def inserir(viagem: dict) -> dict:
    global _proximo_id
    with _lock:
        viagem = {"id": _proximo_id, **viagem}
        _viagens[_proximo_id] = viagem
        _proximo_id += 1
        return viagem


def obter(viagem_id: int) -> dict | None:
    return _viagens.get(viagem_id)


def atualizar(viagem_id: int, **campos) -> dict:
    with _lock:
        _viagens[viagem_id] = {**_viagens[viagem_id], **campos}
        return _viagens[viagem_id]


def todas() -> list[dict]:
    return list(_viagens.values())
