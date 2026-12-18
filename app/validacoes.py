"""Validações de placa e CPF."""
import re

_PLACA_ANTIGA = re.compile(r"^[A-Z]{3}[0-9]{4}$")
_PLACA_MERCOSUL = re.compile(r"^[A-Z]{3}[0-9][A-Z][0-9]{2}$")


def normalizar_placa(placa: str) -> str:
    return placa.strip().replace("-", "")


def placa_valida(placa: str) -> bool:
    p = normalizar_placa(placa)
    return bool(_PLACA_ANTIGA.match(p) or _PLACA_MERCOSUL.match(p))


def normalizar_cpf(cpf: str) -> str:
    return re.sub(r"\D", "", cpf)


def _digito(base: str) -> int:
    peso_inicial = len(base) + 1
    soma = sum(int(d) * (peso_inicial - i) for i, d in enumerate(base))
    return (soma * 10) % 11


def cpf_valido(cpf: str) -> bool:
    c = normalizar_cpf(cpf)
    if len(c) != 11:
        return False
    d1 = _digito(c[:9])
    d2 = _digito(c[:9] + str(d1))
    return c[-2:] == f"{d1}{d2}"
