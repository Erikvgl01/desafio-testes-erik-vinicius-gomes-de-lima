# Revisão de Testes Gerados por IA — `revisao_ia/test_gerado_por_ia.py`

> **Veredito do Pull Request:** **Solicitar alterações (*Request Changes*) — NÃO aprovar para merge.**
> Embora `pytest revisao_ia -v` termine com **8 passed**, a suíte gera um **"verde enganoso"**: consagra dois defeitos críticos da v1.3 como se fossem corretos (`DEF-01` e `DEF-12`), contém um teste-fantasma que nunca chama o endpoint certo e engole falhas com `try/except`, mocka a própria função sob teste, viola isolamento de estado e depende do relógio da máquina e de data fixa no código.

---

## 1. Resumo das decisões por teste

| # | Teste | Linhas | Decisão | Problemas principais | Defeito ocultado / impacto | Versão corrigida em `tests/` |
|---|---|---:|---|---|---|---|
| 1 | `test_frete_carreta_carga_perigosa` | 30–35 | **Mudar** | Oráculo errado, asserções incompletas, isolamento | Consagra **DEF-01** (`"900.00"` em vez de `"848.00"`) | `tests/test_cotacoes.py::test_calculo_carga_perigosa_incide_apenas_sobre_distancia` |
| 2 | `test_criar_viagem` | 38–40 | **Mudar** | Asserção permissiva demais, isolamento, determinismo | Aceita até `422` ou `200` num teste de criação (`201`) | `tests/test_viagens.py::test_criar_e_consultar_viagem_sucesso` |
| 3 | `test_listar_viagens_retorna_a_viagem_criada` | 43–46 | **Mudar** | Isolamento (acoplamento de ordem), asserções incompletas | Quebra ao rodar isolado (`0 == 1`); ignora **DEF-17** | `tests/test_listagem_consulta.py::test_listar_paginacao_total_paginas_teto` |
| 4 | `test_cancelar_viagem_em_transito` | 49–54 | **Mudar** | Oráculo invertido, isolamento, determinismo, *Arrange* sem check | Consagra **DEF-12** (`200/CANCELADA` em vez de `409`) | `tests/test_status.py::test_em_transito_para_cancelada_rejeitada` |
| 5 | `test_placas_validas` | 57–65 | **Remover** | Endpoint/payload errados, oráculo errado, `except AssertionError: pass` | Nunca envia placa; mistura placa inválida (`AB12345`); oculta **DEF-07** | `tests/test_validacoes_viagem.py::test_placa_*` |
| 6 | `test_cpf_valido_e_aceito` | 68–71 | **Remover** | Mock da função sob teste, CPF inválido, asserção fraca | Anula validação de CPF; oculta **DEF-08** e **DEF-09** | `tests/test_validacoes_viagem.py::test_cpf_valido_*` |
| 7 | `test_peso_maximo_carreta` | 74–78 | **Mudar** | Determinismo (data fixa `2026-12-20`), asserção parcial, limite errado | Fica obsoleto após 20/12/2026; oculta **DEF-05** (`33000`) | `tests/test_cotacoes.py::test_peso_igual_carga_maxima_aceito` e `test_peso_acima_carga_maxima_rejeitado` |
| 8 | `test_tipo_veiculo_invalido` | 81–86 | **Mudar** | Isolamento (`client` global), asserção acoplada a índice `[0]` | Baixo risco, mas duplica `test_exemplo.py` e não valida contrato completo | `tests/test_cotacoes.py::test_tipo_veiculo_invalido` |

---

## 2. Problemas estruturais do arquivo (nível de módulo)

Antes mesmo da análise individual, há **dois problemas estruturais** nas linhas 15–27 que contaminam quase todos os testes:

1. **Ausência de isolamento (`client = TestClient(app)` no escopo do módulo, linha 15):**
   - Não utiliza a fixture `client` de `tests/conftest.py` (que executa `repositorio.limpar()` antes e depois de cada teste).
   - Como o repositório da RotaCerta é em memória, viagens criadas em um teste vazam para os testes seguintes — forçando inclusive troca manual de CPF nos testes 4 e 7 para fugir de 409 e criando dependência fatal de ordem no teste 3.
2. **Falta de determinismo temporal (`date.today() + timedelta(days=10)`, linha 26):**
   - `VIAGEM_BASE` é calculado no momento de importação do módulo usando `date.today()` do sistema operacional, ignorando `app.relogio.agora_utc()` e o fuso `America/Recife` (Seção 2 da especificação). Testes de data/hora devem fixar o relógio explicitamente via `monkeypatch`.

---

## 3. Revisão detalhada teste a teste

### Teste 1 — `test_frete_carreta_carga_perigosa` (linhas 30–35)
- **Decisão:** **Mudar**
- **Problemas encontrados:**
  - **Oráculo incorreto (viés de implementação):** afirma `assert r.json()["frete_minimo"] == "900.00"`. Esse valor é exatamente o resultado **bugado** da v1.3 (`(4.90 × 100 + 260.00) × 1.20 = 900.00`), onde o adicional de 20% incide sobre a carga/descarga. Pela **RN06**, o acréscimo de 20% incide **apenas sobre o componente de distância**:
    `4.90 × 100 × 1.20 + 260.00 = 588.00 + 260.00 = "848.00"`.
    Do jeito que está, o teste **protege o defeito `DEF-01`** e quebrará quando o bug for corrigido.
  - **Asserções incompletas:** não confere `pedagio` (`"0.00"`) nem `valor_total` (`"848.00"`).
  - **Isolamento:** usa `client` global.
- **Como deveria ficar:**
```python
@pytest.mark.xfail(reason="DEF-01: acréscimo de 20% de carga perigosa incide sobre o frete total em vez de só distância (RN06)")
def test_frete_carreta_carga_perigosa(client):
    r = client.post("/api/v1/cotacoes", json={
        "tipo_veiculo": "CARRETA",
        "distancia_km": 100,
        "peso_carga_kg": 10000,
        "carga_perigosa": True,
        "pracas_pedagio": 0,
    })
    assert r.status_code == 200
    corpo = r.json()
    # RN06: (4.90 * 100 * 1.20) + 260.00 = 588.00 + 260.00 = 848.00
    assert corpo["frete_minimo"] == "848.00"
    assert corpo["pedagio"] == "0.00"
    assert corpo["valor_total"] == "848.00"
```

---

### Teste 2 — `test_criar_viagem` (linhas 38–40)
- **Decisão:** **Mudar**
- **Problemas encontrados:**
  - **Asserção permissiva demais:** `assert r.status_code in (200, 201, 422)` permite que a criação falhe com erro de validação (`422`) ou responda com código HTTP errado (`200`) e o teste continue verde! Por **RF02**, o único código válido é **`201`**.
  - **Asserções ausentes sobre o corpo:** não verifica `id`, `status == "AGENDADA"`, normalização de `placa` e `motorista_cpf` (`"52998224725"`), valores financeiros calculados nem `criada_em`.
  - **Isolamento e determinismo:** usa `client` global (deixa sujeira no repositório para o teste seguinte) e `date.today()`.
- **Como deveria ficar:**
```python
def test_criar_viagem(client, relogio_fixo):
    r = client.post("/api/v1/viagens", json=viagem_payload(
        tipo_veiculo="CARRETA",
        distancia_km=500,
        peso_carga_kg=20000,
        placa="QWE4R56",
        motorista_cpf="529.982.247-25",
        pracas_pedagio=0,
        data_partida="2026-06-25",
    ))
    assert r.status_code == 201
    viagem = r.json()
    assert isinstance(viagem["id"], int) and viagem["id"] >= 1
    assert viagem["status"] == "AGENDADA"
    assert viagem["placa"] == "QWE4R56"
    assert viagem["motorista_cpf"] == "52998224725"
    # RN06: 4.90 * 500 + 260.00 = 2710.00
    assert viagem["frete_minimo"] == "2710.00"
    assert viagem["pedagio"] == "0.00"
    assert viagem["valor_total"] == "2710.00"
```

---

### Teste 3 — `test_listar_viagens_retorna_a_viagem_criada` (linhas 43–46)
- **Decisão:** **Mudar**
- **Problemas encontrados:**
  - **Quebra grave de isolamento (dependência implícita de ordem):** o teste não cria nenhuma viagem; presume que `test_criar_viagem` rodou antes e deixou 1 item no repositório global. Ao executá-lo isoladamente, falha imediatamente:
    ```text
    $ pytest revisao_ia -v -k test_listar_viagens_retorna_a_viagem_criada
    FAILED revisao_ia/test_gerado_por_ia.py::test_listar_viagens_retorna_a_viagem_criada
    > assert r.json()["total_itens"] == 1
    E assert 0 == 1
    ```
  - **Asserções incompletas:** checa apenas `total_itens == 1`, sem verificar se o item retornado em `itens` é de fato a viagem criada, nem os metadados de paginação (`pagina`, `tamanho`, `total_paginas` — deixando escapar **DEF-17**, pois com 1 item e `tamanho=10` a API devolve `total_paginas = 0`).
- **Como deveria ficar:**
```python
@pytest.mark.xfail(reason="DEF-17: total_paginas retorna 0 para 1 item com tamanho 10 (RF04)")
def test_listar_viagens_retorna_a_viagem_criada(client, relogio_fixo):
    criada = client.post("/api/v1/viagens", json=viagem_payload()).json()

    r = client.get("/api/v1/viagens")
    assert r.status_code == 200
    corpo = r.json()
    assert corpo["total_itens"] == 1
    assert corpo["total_paginas"] == 1
    assert len(corpo["itens"]) == 1
    assert corpo["itens"][0]["id"] == criada["id"]
```
*(Na nossa suíte em `tests/test_listagem_consulta.py`, separamos o comportamento que já passa — listagem/ordenação/filtros — do defeito `DEF-17` em `test_listar_paginacao_total_paginas_teto` para máxima clareza.)*

---

### Teste 4 — `test_cancelar_viagem_em_transito` (linhas 49–54)
- **Decisão:** **Mudar**
- **Problemas encontrados:**
  - **Oráculo invertido (consagra defeito crítico `DEF-12`):** exige `status_code == 200` e `status == "CANCELADA"` após a viagem já estar `EM_TRANSITO`. Pela **RN09**, **"Só viagens `AGENDADA` podem ser canceladas. Qualquer outra transição é rejeitada com 409"**. O teste codifica exatamente o comportamento bugado do sistema atual.
  - **Pré-condições não verificadas:** não valida que o `POST` retornou `201` nem que o primeiro `PATCH` para `EM_TRANSITO` retornou `200`.
  - **Isolamento e determinismo:** usa `client` global (tanto que precisou trocar o CPF manualmente para `111.444.777-35` para evitar 409 com o teste 2!) e `date.today()`.
- **Como deveria ficar:**
```python
@pytest.mark.xfail(reason="DEF-12: transição EM_TRANSITO -> CANCELADA é aceita com 200 em vez de 409 (RN09)")
def test_cancelar_viagem_em_transito_e_rejeitado(client, relogio_fixo):
    r_cria = client.post("/api/v1/viagens", json=viagem_payload())
    assert r_cria.status_code == 201
    vid = r_cria.json()["id"]

    r_transito = client.patch(f"/api/v1/viagens/{vid}/status", json={"status": "EM_TRANSITO"})
    assert r_transito.status_code == 200

    r_cancelar = client.patch(f"/api/v1/viagens/{vid}/status", json={"status": "CANCELADA"})
    assert_erro_padrao(r_cancelar, 409, campo_esperado="status")
```

---

### Teste 5 — `test_placas_validas` (linhas 57–65)
- **Decisão:** **Remover** (e substituir por testes reais de placa em `/api/v1/viagens`)
- **Problemas encontrados (múltiplos — "teste fantasma"):**
  - **Não testa o que declara:** itera `for placa in [...]`, mas chama `POST /api/v1/cotacoes` (que **não aceita campo `placa`**!) e **nunca passa `placa` na requisição**.
  - **Oráculo / massa de dados incorreta:** coloca `"AB12345"` na lista de "placas válidas", mas pela **RN01** tanto o formato antigo (`AAA9999`) quanto o Mercosul (`AAA9A99`) exigem **3 letras no início** — logo `"AB12345"` é **inválida**! Também mistura `"abc1d23"` (minúscula), que deveria revelar **DEF-07**.
  - **Supressão silenciosa de falhas:** envolve o `assert` em `try: ... except AssertionError: pass`, tornando matematicamente impossível que o teste falhe por asserção!
- **Como deveria ficar:** remover este teste e substituí-lo por três testes parametrizados e isolados contra `POST /api/v1/viagens` (já implementados em `tests/test_validacoes_viagem.py`):
```python
@pytest.mark.parametrize("placa_in,placa_out", [("ABC1234", "ABC1234"), ("ABC-1234", "ABC1234"), ("ABC1D23", "ABC1D23")])
def test_placas_validas_maiusculas(client, relogio_fixo, placa_in, placa_out):
    r = client.post("/api/v1/viagens", json=viagem_payload(placa=placa_in))
    assert r.status_code == 201
    assert r.json()["placa"] == placa_out


@pytest.mark.xfail(reason="DEF-07: normalização de placa não converte letras minúsculas para maiúsculas (RN01)")
def test_placa_minuscula_normalizada(client, relogio_fixo):
    r = client.post("/api/v1/viagens", json=viagem_payload(placa="abc1d23"))
    assert r.status_code == 201
    assert r.json()["placa"] == "ABC1D23"


def test_placa_invalida_ab12345_rejeitada(client, relogio_fixo):
    r = client.post("/api/v1/viagens", json=viagem_payload(placa="AB12345"))
    assert_erro_padrao(r, 422, campo_esperado="placa")
```

---

### Teste 6 — `test_cpf_valido_e_aceito` (linhas 68–71)
- **Decisão:** **Remover** (e reescrever sem mockar a regra sob teste)
- **Problemas encontrados:**
  - **Mock da própria função sob teste:** usa `patch("app.regras.cpf_valido", return_value=True)`. Ao substituir o validador real por `True`, o teste deixa de exercitar a validação de CPF — mascarando tanto regressões quanto os bugs reais **DEF-08** e **DEF-09**.
  - **Dado de teste inválido:** envia `"123.456.789-00"`, cujo CPF **não é válido** (os dígitos verificadores corretos para `123456789` são `09`).
  - **Asserção fraca e negativa:** `assert r.status_code != 422 or "motorista_cpf" not in str(r.json())` aceita `500`, `409` ou até `422` em qualquer outro campo, e não confirma `201` nem a normalização para 11 dígitos sem pontuação.
  - **Isolamento e determinismo:** `client` global e `date.today()`.
- **Como deveria ficar:**
```python
@pytest.mark.parametrize("cpf_in,cpf_out", [("529.982.247-25", "52998224725"), ("52998224725", "52998224725")])
def test_cpf_valido_e_aceito_e_normalizado(client, relogio_fixo, cpf_in, cpf_out):
    r = client.post("/api/v1/viagens", json=viagem_payload(motorista_cpf=cpf_in))
    assert r.status_code == 201
    assert r.json()["motorista_cpf"] == cpf_out
```
*(Complementado pelos testes de **DEF-08** para DV resto 10 → `0` e **DEF-09** para 11 dígitos iguais em `tests/test_validacoes_viagem.py`.)*

---

### Teste 7 — `test_peso_maximo_carreta` (linhas 74–78)
- **Decisão:** **Mudar**
- **Problemas encontrados:**
  - **Determinismo temporal quebrado (bomba-relógio):** fixa `"data_partida": "2026-12-20"` sem controlar `app.relogio.agora_utc()`. Em 18/12/2026 essa data está no futuro, mas **a partir de 21/12/2026 passa a ser rejeitada por estar no passado** — e o teste continuará "passando" pelo motivo errado!
  - **Asserção incompleta:** verifica apenas `assert r.status_code == 422`, sem checar se o campo apontado em `erros` é `"peso_carga_kg"`. Qualquer outro erro 422 (como `data_partida` vencida) gera um falso positivo.
  - **Cobertura de fronteira incompleta (nome enganoso):** chama-se `test_peso_maximo_carreta`, mas só testa `33001` (acima do máximo), deixando de testar o valor-limite exato `33000` (que revelaria **DEF-05**).
  - **Isolamento:** `client` global.
- **Como deveria ficar:**
```python
@pytest.mark.xfail(reason="DEF-05: peso igual à carga máxima do veículo é rejeitado com 422 (RN04)")
def test_peso_igual_maximo_carreta_e_aceito(client, relogio_fixo):
    r = client.post("/api/v1/viagens", json=viagem_payload(
        tipo_veiculo="CARRETA", peso_carga_kg=33000, data_partida="2026-06-20"
    ))
    assert r.status_code == 201


def test_peso_acima_maximo_carreta_e_rejeitado(client, relogio_fixo):
    r = client.post("/api/v1/viagens", json=viagem_payload(
        tipo_veiculo="CARRETA", peso_carga_kg=33001, data_partida="2026-06-20"
    ))
    assert_erro_padrao(r, 422, campo_esperado="peso_carga_kg")
```

---

### Teste 8 — `test_tipo_veiculo_invalido` (linhas 81–86)
- **Decisão:** **Mudar** *(é o único teste do arquivo com intenção e oráculo corretos, mas precisa de ajustes de isolamento e robustez)*
- **Problemas encontrados:**
  - **Isolamento:** usa `client` global em vez da fixture `client`.
  - **Asserção frágil e parcial:** `assert r.json()["erros"][0]["campo"] == "tipo_veiculo"` acopla à posição `[0]` da lista e não valida o contrato completo da Seção 2 (`mensagem` presente e não vazia).
  - **Redundância:** sobrepõe-se a `tests/test_exemplo.py::test_tipo_de_veiculo_inexistente`; convém consolidar em um teste parametrizado cobrindo múltiplas partições inválidas (`"MOTO"`, `"CAMINHONETE"`, `"truck"`, `""`).
- **Como deveria ficar:**
```python
@pytest.mark.parametrize("tipo_invalido", ["MOTO", "CAMINHONETE", "truck", ""])
def test_tipo_veiculo_invalido(client, tipo_invalido):
    r = client.post("/api/v1/cotacoes", json={
        "tipo_veiculo": tipo_invalido,
        "distancia_km": 10,
        "peso_carga_kg": 100,
    })
    assert_erro_padrao(r, 422, campo_esperado="tipo_veiculo")
```

---

## 4. Lições aprendidas para uso de IA em testes

1. **Nunca derivar o oráculo da resposta da API atual:** a IA tende a reproduzir o comportamento implementado (`"900.00"` e `EM_TRANSITO → CANCELADA`), transformando defeitos críticos em regressões protegidas. Em uma verificação prática contra uma cópia de referência com as regras da especificação corrigidas, `pytest revisao_ia -v` falha exatamente nesses dois testes (`test_frete_carreta_carga_perigosa`: `"848.00" != "900.00"` e `test_cancelar_viagem_em_transito`: `409 != 200`), comprovando que eles bloqueiam a correção dos bugs em vez de detectá-los.
2. **Testes que "passam" não provam qualidade:** `try/except AssertionError: pass`, `status_code in (200, 201, 422)`, mocks da própria regra sob teste e chamadas ao endpoint errado passam verde sem oferecer nenhuma proteção real.
3. **Executar testes em ordem aleatória e isoladamente** (como feito com `-k test_listar_viagens_retorna_a_viagem_criada`) detecta imediatamente vazamento de estado e falta de fixture.
4. **Datas sempre determinísticas:** toda suíte sensível a tempo deve injetar o relógio (`app.relogio.agora_utc()`), nunca depender de `date.today()` ou datas fixas no calendário.
