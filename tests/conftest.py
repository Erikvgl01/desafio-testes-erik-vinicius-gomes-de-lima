import pytest
from fastapi.testclient import TestClient

from app import repositorio
from app.main import app


@pytest.fixture
def client():
    """Cliente HTTP em processo, com o repositório vazio a cada teste."""
    repositorio.limpar()
    with TestClient(app) as c:
        yield c
    repositorio.limpar()
