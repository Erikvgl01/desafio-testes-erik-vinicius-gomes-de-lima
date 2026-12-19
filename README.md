# Suíte de Testes — RotaCerta API (v1.3)

Este repositório contém a análise de qualidade, a estratégia de testes, os casos de teste, a suíte automatizada em `pytest`, os relatórios de defeitos reproduzidos, a revisão dos testes gerados por IA e a pipeline de integração contínua para a **RotaCerta API v1.3**.

> Os diretórios `app/` e `revisao_ia/` permanecem inalterados em relação ao pacote original, conforme as regras do desafio.

---

## Pré-requisitos

- **Python 3.11 ou superior** (testado com Python 3.12)
- **Git**

---

## Como executar a suíte localmente

### 1. Criar e ativar o ambiente virtual

**Linux / macOS:**
```bash
python3 -m venv .venv
source .venv/bin/activate
```

**Windows (PowerShell):**
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```
*(Caso o PowerShell bloqueie a execução de scripts, você pode invocar diretamente `.\.venv\Scripts\pip` e `.\.venv\Scripts\pytest` sem ativar o ambiente.)*

### 2. Instalar as dependências

```bash
pip install -r requirements.txt
```

### 3. Executar a suíte principal (sem precisar subir servidor)

Na raiz do repositório:
```bash
pytest
```

Para saída detalhada teste a teste:
```bash
pytest -v
```

### 4. Executar com relatório de cobertura do pacote `app`

```bash
pytest --cov=app --cov-report=term-missing
```

Para gerar também o relatório navegável em HTML (`htmlcov/index.html`):
```bash
pytest --cov=app --cov-report=term-missing --cov-report=html
```

### 5. Executar apenas um arquivo ou a suíte de revisão (T6)

```bash
# Exemplo: apenas testes de cotação
pytest tests/test_cotacoes.py -v

# Arquivo original auditado na tarefa T6 (não faz parte da suíte principal)
pytest revisao_ia -v
```

### 6. (Opcional) Subir a API localmente para testes manuais / `curl`

```bash
uvicorn app.main:app --reload
# Documentação interativa (Swagger UI): http://127.0.0.1:8000/docs
```

---

## Resultado esperado na versão 1.3

- A suíte principal executa **151 casos automatizados** em processo via `fastapi.testclient.TestClient`, com isolamento total entre testes (fixture `client`) e controle determinístico de data/hora (`app.relogio.agora_utc()`).
- **`pytest`** finaliza com código de saída **`0`**: **`116 passed, 35 xfailed`** (zero `FAILED`, zero `ERROR`, zero `XPASS`).
- **Convenção `xfail` (`xfail_strict = true` em `pytest.ini`):** os 35 cenários marcados com `@pytest.mark.xfail(reason="DEF-NN: ...")` verificam o comportamento especificado em `docs/ESPECIFICACAO.md` e detectam os **18 defeitos confirmados (`DEF-01` a `DEF-18`)** na v1.3. Quando os defeitos forem corrigidos em `app/`, esses testes passarão a ser aprovados automaticamente (`151 passed`).
- **Cobertura de código do pacote `app`:** **99%** (100% em todos os módulos de regra, cálculo, validação, modelos, rotas e repositório).

---

## Integração contínua (CI)

A pipeline em `.github/workflows/testes.yml` executa automaticamente a cada `push` e `pull_request` no GitHub Actions:
1. Instala as dependências de `requirements.txt` em Python 3.12;
2. Executa `pytest -v` com cobertura de `app` (`term-missing`, `coverage.xml`, `htmlcov/` e `junit.xml`);
3. Publica o resumo diretamente no **Job Summary** do GitHub Actions e disponibiliza os relatórios como artefato (`relatorio-testes-e-cobertura`).

---

## Estrutura das entregas

| Caminho | Tarefa | Conteúdo |
|---|---|---|
| `entrega/01_analise_especificacao.md` | T1 | Ambiguidades, lacunas, perguntas ao time e premissas (`AMB-01`–`AMB-17`) |
| `entrega/02_plano_de_testes.md` | T2 | Escopo, análise de riscos (`R01`–`R08`), *charters* exploratórios, critérios e cronograma |
| `entrega/03_casos_de_teste.md` | T3 | 84 casos de teste (`CT-001`–`CT-084` por AVL, PE, TD e TE) + tabelas formais e rastreabilidade |
| `tests/` | T4 | Suíte automatizada completa em `pytest` (151 execuções, 99% de cobertura) |
| `entrega/04_defeitos.md` | T5 | Relatório dos 18 defeitos reproduzidos (`DEF-01`–`DEF-18`) com evidências |
| `entrega/05_revisao_testes_ia.md` | T6 | Revisão estilo PR dos 8 testes em `revisao_ia/test_gerado_por_ia.py` |
| `.github/workflows/testes.yml` e `README.md` | T7 | Pipeline de CI no GitHub Actions e instruções de execução local |
| `entrega/06_relatorio_final.md` | T8 | Relatório executivo para o gerente de produto com recomendação de release |
| `entrega/07_uso_de_ia.md` | T8 | Declaração transparente e crítica do uso de ferramentas de IA |
