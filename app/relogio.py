"""Fonte única de data/hora do sistema.

Os testes podem substituir `agora_utc` (por exemplo, com monkeypatch) para
simular qualquer instante.
"""
from datetime import datetime, timezone


def agora_utc() -> datetime:
    """Instante atual, com fuso horário UTC."""
    return datetime.now(timezone.utc)
