# Relatório de Defeitos — RotaCerta API (v1.3.0)

Todos os **18 defeitos** documentados abaixo foram reproduzidos na versão **1.3.0** sem qualquer alteração em `app/`, a partir de oráculos calculados exclusivamente conforme `docs/ESPECIFICACAO.md`, e possuem testes automatizados correspondentes marcados com `@pytest.mark.xfail` em `tests/`.

> **Nota sobre reprodutibilidade e origem das evidências:**
> - Nos passos com `curl` que criam viagens (`POST /api/v1/viagens`), cada bloco limpa o estado em memória (`POST /api/v1/_teste/reset`) e calcula `DATA_PARTIDA` dinamicamente para **`hoje + 5 dias`** via Python (`python -c ...`), permitindo copiar e colar contra `uvicorn app.main:app` em **qualquer data do calendário** sem esbarrar na rejeição de datas passadas (RN08) nem em resíduos de execuções anteriores.
> - Os blocos JSON em **Evidência** foram coletados de forma determinística via `TestClient` com o repositório limpo e `app.relogio.agora_utc()` fixado em `2026-06-15T15:00:00+00:00` (`data_partida = "2026-06-20"`).

## Resumo por severidade

| Severidade | Quantidade | IDs |
|---|---:|---|
| **Crítica** | 5 | DEF-01, DEF-02, DEF-04, DEF-06, DEF-12 |
| **Alta** | 6 | DEF-05, DEF-08, DEF-10, DEF-13, DEF-14, DEF-17 |
| **Média** | 6 | DEF-03, DEF-07, DEF-09, DEF-11, DEF-15, DEF-16 |
| **Baixa** | 1 | DEF-18 |
| **Total** | **18** | DEF-01 a DEF-18 |

---

## DEF-01 — Acréscimo de carga perigosa (+20%) aplicado sobre o frete total em vez de apenas sobre o componente de distância

| Campo | Valor |
|---|---|
| Regra violada | RN06 (itens 1 a 3), RF01, RF02 |
| Severidade | Crítica |
| Prioridade | Alta |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_cotacoes.py::test_calculo_carga_perigosa_incide_apenas_sobre_distancia` e `tests/test_viagens.py::test_viagem_carga_perigosa_usa_mesma_regra_financeira_da_cotacao` |

**Pré-condições**
API em execução (ou via `TestClient`).

**Passos para reproduzir**
```bash
curl -s -X POST http://127.0.0.1:8000/api/v1/cotacoes \
  -H "Content-Type: application/json" \
  -d '{"tipo_veiculo":"CARRETA","distancia_km":100,"peso_carga_kg":10000,"carga_perigosa":true,"pracas_pedagio":0}'
```

**Resultado esperado**
Pela RN06:
1. Componente de distância = `4,90 × 100 = 490,00`
2. Acréscimo de 20% sobre o componente de distância = `490,00 × 1,20 = 588,00`
3. Frete = `588,00 + 260,00 (carga e descarga) = 848,00`

Resposta 200 com `frete_minimo = "848.00"` e `valor_total = "848.00"`.

**Resultado obtido**
A API aplica 20% também sobre a parcela de carga e descarga (`(490 + 260) × 1,20 = 900,00`), retornando `frete_minimo = "900.00"` e `valor_total = "900.00"` (diferença a maior de R\$ 52,00 nesta cotação).

**Evidência**
```json
HTTP 200
{"tipo_veiculo":"CARRETA","distancia_km":100.0,"carga_perigosa":true,"pracas_pedagio":0,"frete_minimo":"900.00","pedagio":"0.00","valor_total":"900.00"}
```

**Justificativa da severidade e da prioridade**
Severidade **Crítica** e prioridade **Alta** porque gera erro direto de cobrança financeira (superfaturamento) em **todas** as cotações e viagens com carga perigosa.

**Causa provável**
`app/calculo.py`, linhas 12–14: `frete` recebe `carga_descarga` antes do `if carga_perigosa:`, e o acréscimo é multiplicado sobre `frete` em vez de sobre `componente_km`.

---

## DEF-02 — Desconto de longa distância (-10%) não é aplicado exatamente em 1.000 km

| Campo | Valor |
|---|---|
| Regra violada | RN06 (item 4), RF01, RF02 |
| Severidade | Crítica |
| Prioridade | Alta |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_cotacoes.py::test_distancia_1000_recebe_desconto` |

**Pré-condições**
API em execução.

**Passos para reproduzir**
```bash
curl -s -X POST http://127.0.0.1:8000/api/v1/cotacoes \
  -H "Content-Type: application/json" \
  -d '{"tipo_veiculo":"VUC","distancia_km":1000,"peso_carga_kg":100,"carga_perigosa":false,"pracas_pedagio":0}'
```

**Resultado esperado**
Pela RN06 ("Viagens **a partir de** 1.000 km recebem desconto de 10% sobre o frete"):
`(2,10 × 1000 + 80,00) × 0,90 = 2180,00 × 0,90 = 1962,00`.
Resposta 200 com `frete_minimo = "1962.00"` e `valor_total = "1962.00"`.

**Resultado obtido**
A API não aplica o desconto de 10% em `1000` km, retornando `frete_minimo = "2180.00"` (R\$ 218,00 a maior).

**Evidência**
```json
HTTP 200
{"tipo_veiculo":"VUC","distancia_km":1000.0,"carga_perigosa":false,"pracas_pedagio":0,"frete_minimo":"2180.00","pedagio":"0.00","valor_total":"2180.00"}
```

**Justificativa da severidade e da prioridade**
Severidade **Crítica** e prioridade **Alta** por impactar diretamente o valor cobrado do cliente (10% a mais) em um valor redondo extremamente comum em rotas comerciais (`1000 km`).

**Causa provável**
`app/calculo.py`, linha 15: condição usa `distancia > config.DISTANCIA_DESCONTO_KM` em vez de `>=`.

---

## DEF-03 — Cálculo financeiro converte `Decimal` para `float` e usa `round()`, falhando no arredondamento "meio para cima" (`ROUND_HALF_UP`) por perda de precisão binária e regra *half-to-even*

| Campo | Valor |
|---|---|
| Regra violada | RN06 (item 5) |
| Severidade | Média |
| Prioridade | Média |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_cotacoes.py::test_arredondamento_meio_para_cima` |

**Pré-condições**
API em execução.

**Passos para reproduzir**
```bash
# Caso A: empate decimal inexato em float binário (3312.945 -> float 3312.9449999999997)
curl -s -X POST http://127.0.0.1:8000/api/v1/cotacoes \
  -H "Content-Type: application/json" \
  -d '{"tipo_veiculo":"TRUCK","distancia_km":1000.3,"peso_carga_kg":5000,"carga_perigosa":false,"pracas_pedagio":0}'

# Caso B: empate com representação binária exata em float (3335.625 = 26685/8 -> half-to-even)
curl -s -X POST http://127.0.0.1:8000/api/v1/cotacoes \
  -H "Content-Type: application/json" \
  -d '{"tipo_veiculo":"TRUCK","distancia_km":1007.5,"peso_carga_kg":5000,"carga_perigosa":false,"pracas_pedagio":0}'
```

**Resultado esperado**
Pela RN06 ("arredondamento 'meio para cima' (0,005 → 0,01). Os cálculos intermediários não são arredondados"):
- **Caso A (`1000.3 km`):** `(3,50 × 1000,3 + 180,00) × 0,90 = 3681,05 × 0,90 = 3312,945` → *half-up* = **`"3312.95"`**.
- **Caso B (`1007.5 km`):** `(3,50 × 1007,5 + 180,00) × 0,90 = 3706,25 × 0,90 = 3335,625` → *half-up* = **`"3335.63"`**.

**Resultado obtido**
A API arredonda para baixo nos dois mecanismos: retorna `"3312.94"` no Caso A e `"3335.62"` no Caso B.

**Evidência**
```json
Caso A (1000.3 km) -> HTTP 200
{"tipo_veiculo":"TRUCK","distancia_km":1000.3,"carga_perigosa":false,"pracas_pedagio":0,"frete_minimo":"3312.94","pedagio":"0.00","valor_total":"3312.94"}

Caso B (1007.5 km) -> HTTP 200
{"tipo_veiculo":"TRUCK","distancia_km":1007.5,"carga_perigosa":false,"pracas_pedagio":0,"frete_minimo":"3335.62","pedagio":"0.00","valor_total":"3335.62"}
```

**Justificativa da severidade e da prioridade**
Severidade **Média** e prioridade **Média**: embora a diferença unitária seja de R\$ 0,01 por viagem nos casos de empate `.xx5`, gera divergência contábil e de conciliação financeira em operações de alto volume.

**Causa provável**
`app/calculo.py`, linhas 9–17 e 20–22: conversão de `Decimal` para `float` seguida de `round(..., 2)`, combinando dois problemas distintos:
1. **Imprecisão binária IEEE-754 de `float`:** em `1000.3 km`, `(3.5 * float(Decimal('1000.3')) + 180.0) * 0.9` resulta em `3312.9449999999997` (`< 3312.945`), caindo para `3312.94` antes mesmo da regra de empate (o que afeta até centavos ímpares, ex.: `VUC` a `1007.5 km` onde `1976.175` vira `1976.17499999999995` → `"1976.17"`).
2. **Desempate *round-half-to-even* do `round()` nativo:** mesmo quando o valor `.xx5` é representável de forma exata em binário (`3335.625 = 26685/8` em `1007.5 km`), `round()` arredonda para o dígito par (`3335.62`) em vez de `Decimal.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)` (`3335.63`).

---

## DEF-04 — Pedágio do veículo `BITREM` é calculado com 6 eixos em vez de 7 eixos

| Campo | Valor |
|---|---|
| Regra violada | RN04, RN07, RF01, RF02 |
| Severidade | Crítica |
| Prioridade | Alta |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_cotacoes.py::test_pedagio_bitrem_sete_eixos` |

**Pré-condições**
API em execução.

**Passos para reproduzir**
```bash
curl -s -X POST http://127.0.0.1:8000/api/v1/cotacoes \
  -H "Content-Type: application/json" \
  -d '{"tipo_veiculo":"BITREM","distancia_km":100,"peso_carga_kg":10000,"carga_perigosa":false,"pracas_pedagio":3}'
```

**Resultado esperado**
Pela tabela de RN04 (`BITREM = 7 eixos`) e fórmula de RN07 (`7,40 × eixos × praças`):
- Frete mínimo = `6,20 × 100 + 340,00 = "960.00"`
- Pedágio = `7,40 × 7 × 3 = "155.40"`
- Valor total = `"1115.40"`

**Resultado obtido**
A API calcula o pedágio com 6 eixos (`7,40 × 6 × 3 = 133,20`), retornando `pedagio = "133.20"` e `valor_total = "1093.20"` (subfaturamento de R\$ 7,40 por praça de pedágio).

**Evidência**
```json
HTTP 200
{"tipo_veiculo":"BITREM","distancia_km":100.0,"carga_perigosa":false,"pracas_pedagio":3,"frete_minimo":"960.00","pedagio":"133.20","valor_total":"1093.20"}
```

**Justificativa da severidade e da prioridade**
Severidade **Crítica** e prioridade **Alta** porque gera prejuízo financeiro sistemático em toda viagem de `BITREM` com praças de pedágio (até R\$ 370,00 de diferença em uma rota com 50 praças).

**Causa provável**
`app/config.py`, linha 13: `EIXOS_PEDAGIO` define `"BITREM": 6`, divergindo de `TIPOS_VEICULO["BITREM"]["eixos"]` (`7`) na linha 9.

---

## DEF-05 — Peso da carga exatamente igual à capacidade máxima do veículo é rejeitado com 422

| Campo | Valor |
|---|---|
| Regra violada | RN04, RF01, RF02 |
| Severidade | Alta |
| Prioridade | Alta |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_cotacoes.py::test_peso_igual_carga_maxima_aceito` |

**Pré-condições**
API em execução.

**Passos para reproduzir**
```bash
curl -s -X POST http://127.0.0.1:8000/api/v1/cotacoes \
  -H "Content-Type: application/json" \
  -d '{"tipo_veiculo":"CARRETA","distancia_km":10,"peso_carga_kg":33000}'
```

**Resultado esperado**
Pela RN04 ("maior que zero e **menor ou igual** à carga máxima do tipo"), `peso_carga_kg = 33000` para `CARRETA` (e o limite máximo de todos os outros 4 tipos: `VUC=3000`, `TOCO=6000`, `TRUCK=14000`, `BITREM=45000`) deve ser aceito com **HTTP 200** na cotação (e **201** no agendamento).

**Resultado obtido**
A API rejeita o valor limite com **HTTP 422** em todos os 5 tipos de veículo.

**Evidência**
```json
HTTP 422
{"erros":[{"campo":"peso_carga_kg","mensagem":"Peso acima do máximo de 33000 kg para CARRETA"}]}
```

**Justificativa da severidade e da prioridade**
Severidade **Alta** e prioridade **Alta** porque impede cotações e agendamentos de caminhões com lotação plena em todos os tipos de veículo, caso muito frequente em transporte rodoviário de cargas.

**Causa provável**
`app/regras.py`, linha 36: comparação `dados.peso_carga_kg >= tipo["carga_max_kg"]` em vez de `>`.

---

## DEF-06 — Viagem com carga perigosa é aceita quando `motorista_mopp` é omitido

| Campo | Valor |
|---|---|
| Regra violada | RF02, RN11 |
| Severidade | Crítica |
| Prioridade | Alta |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_validacoes_viagem.py::test_carga_perigosa_com_mopp_omitido_rejeitada` |

**Pré-condições**
API em execução.

**Passos para reproduzir**
```bash
curl -s -X POST http://127.0.0.1:8000/api/v1/_teste/reset
DATA_PARTIDA=$(python -c "from datetime import date, timedelta; print((date.today() + timedelta(days=5)).isoformat())")
curl -s -X POST http://127.0.0.1:8000/api/v1/viagens \
  -H "Content-Type: application/json" \
  -d '{
    "tipo_veiculo":"TRUCK","distancia_km":100,"peso_carga_kg":8000,
    "carga_perigosa":true,"pracas_pedagio":2,"placa":"ABC1234",
    "motorista_nome":"Carlos Souza","motorista_cpf":"529.982.247-25",
    "origem":"Recife","destino":"Salvador","data_partida":"'"$DATA_PARTIDA"'"
  }'
```
*(Note que o campo `motorista_mopp` foi omitido da requisição.)*

**Resultado esperado**
Por RF02, `motorista_mopp` tem valor padrão `false`. Pela RN11, viagens com `carga_perigosa = true` exigem `motorista_mopp = true`; caso contrário, **HTTP 422** com erro em `motorista_mopp`.

**Resultado obtido**
A API cria a viagem com **HTTP 201** e ainda grava `"motorista_mopp": false` junto com `"carga_perigosa": true`.

**Evidência**
```json
HTTP 201
{"id":1,"placa":"ABC1234","motorista_nome":"Carlos Souza","motorista_cpf":"52998224725","motorista_mopp":false,"tipo_veiculo":"TRUCK","peso_carga_kg":8000,"distancia_km":100.0,"carga_perigosa":true,"pracas_pedagio":2,"origem":"Recife","destino":"Salvador","data_partida":"2026-06-20","status":"AGENDADA","criada_em":"2026-06-15T15:00:00+00:00","frete_minimo":"636.00","pedagio":"44.40","valor_total":"680.40"}
```

**Justificativa da severidade e da prioridade**
Severidade **Crítica** e prioridade **Alta** por representar quebra de conformidade regulatória e risco grave de segurança operacional/legal (transporte de produtos perigosos por motorista sem curso MOPP obrigatório).

**Causa provável**
`app/modelos.py`, linha 29 (`motorista_mopp: Optional[bool] = None` em vez de `bool = False`) combinada com `app/regras.py`, linha 69 (`if dados.carga_perigosa and dados.motorista_mopp is False:` em vez de `not dados.motorista_mopp`).

---

## DEF-07 — Normalização de placa não converte letras minúsculas para maiúsculas

| Campo | Valor |
|---|---|
| Regra violada | RN01, RF02 |
| Severidade | Média |
| Prioridade | Média |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_validacoes_viagem.py::test_placa_minuscula_aceita_e_normalizada` |

**Pré-condições**
API em execução.

**Passos para reproduzir**
```bash
curl -s -X POST http://127.0.0.1:8000/api/v1/_teste/reset
DATA_PARTIDA=$(python -c "from datetime import date, timedelta; print((date.today() + timedelta(days=5)).isoformat())")
curl -s -X POST http://127.0.0.1:8000/api/v1/viagens \
  -H "Content-Type: application/json" \
  -d '{
    "tipo_veiculo":"TRUCK","distancia_km":100,"peso_carga_kg":8000,
    "placa":"abc-1234","motorista_nome":"Carlos Souza",
    "motorista_cpf":"529.982.247-25","origem":"Recife",
    "destino":"Salvador","data_partida":"'"$DATA_PARTIDA"'"
  }'
```

**Resultado esperado**
Pela RN01 ("Antes de validar, o sistema remove espaços nas pontas, **converte as letras para maiúsculas** e remove o hífen"), a viagem deve ser criada com **HTTP 201** e `"placa": "ABC1234"`.

**Resultado obtido**
A API rejeita a placa com **HTTP 422**.

**Evidência**
```json
HTTP 422
{"erros":[{"campo":"placa","mensagem":"Placa inválida"}]}
```

**Justificativa da severidade e da prioridade**
Severidade **Média** e prioridade **Média**: viola explicitamente a regra de normalização de RN01 e degrada a experiência de clientes que enviam placas em minúsculas, embora exista contorno simples (enviar em caixa alta).

**Causa provável**
`app/validacoes.py`, linhas 8–9: `normalizar_placa` executa `placa.strip().replace("-", "")` sem `.upper()`.

---

## DEF-08 — Validação de CPF rejeita CPFs válidos cujo cálculo de dígito verificador resulta em 10 (dígito `0`)

| Campo | Valor |
|---|---|
| Regra violada | RN02, RF02 |
| Severidade | Alta |
| Prioridade | Alta |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_validacoes_viagem.py::test_cpf_valido_com_dv_zero_resto_dez_aceito` |

**Pré-condições**
API em execução.

**Passos para reproduzir**
```bash
curl -s -X POST http://127.0.0.1:8000/api/v1/_teste/reset
DATA_PARTIDA=$(python -c "from datetime import date, timedelta; print((date.today() + timedelta(days=5)).isoformat())")
curl -s -X POST http://127.0.0.1:8000/api/v1/viagens \
  -H "Content-Type: application/json" \
  -d '{
    "tipo_veiculo":"TRUCK","distancia_km":100,"peso_carga_kg":8000,
    "placa":"ABC1234","motorista_nome":"Carlos Souza",
    "motorista_cpf":"10000000108","origem":"Recife",
    "destino":"Salvador","data_partida":"'"$DATA_PARTIDA"'"
  }'
```

**Resultado esperado**
Pelo algoritmo da Receita Federal (RN02), para a base `100000001`:
- `soma_d1 = 1×10 + 1×2 = 12` → `(12 × 10) % 11 = 10` → regra da RFB: quando o resultado é `10`, o dígito verificador é **`0`**.
- `soma_d2 = 1×11 + 1×3 + 0×2 = 14` → `(14 × 10) % 11 = 8`.
Logo `10000000108` é um CPF válido e deve retornar **HTTP 201** com `"motorista_cpf": "10000000108"`.

**Resultado obtido**
A API rejeita o CPF válido com **HTTP 422**.

**Evidência**
```json
HTTP 422
{"erros":[{"campo":"motorista_cpf","mensagem":"CPF inválido"}]}
```

**Justificativa da severidade e da prioridade**
Severidade **Alta** e prioridade **Alta** porque bloqueia permanentemente motoristas com CPF perfeitamente válido (cerca de ~17% do universo de CPFs válidos possuem ao menos um DV com resto 10 → `0`), sem qualquer contorno possível para o usuário.

**Causa provável**
`app/validacoes.py`, linha 24: `_digito` retorna `(soma * 10) % 11` diretamente, produzindo `10` (string `"10"`) em vez de `0` quando o resto é `10` (ex.: `0 if resto == 10 else resto` ou `((soma * 10) % 11) % 10`).

---

## DEF-09 — Validação de CPF aceita CPFs com os 11 dígitos iguais

| Campo | Valor |
|---|---|
| Regra violada | RN02, RF02 |
| Severidade | Média |
| Prioridade | Média |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_validacoes_viagem.py::test_cpf_digitos_iguais_rejeitado` |

**Pré-condições**
API em execução.

**Passos para reproduzir**
```bash
curl -s -X POST http://127.0.0.1:8000/api/v1/_teste/reset
DATA_PARTIDA=$(python -c "from datetime import date, timedelta; print((date.today() + timedelta(days=5)).isoformat())")
curl -s -X POST http://127.0.0.1:8000/api/v1/viagens \
  -H "Content-Type: application/json" \
  -d '{
    "tipo_veiculo":"TRUCK","distancia_km":100,"peso_carga_kg":8000,
    "placa":"ABC1234","motorista_nome":"Carlos Souza",
    "motorista_cpf":"111.111.111-11","origem":"Recife",
    "destino":"Salvador","data_partida":"'"$DATA_PARTIDA"'"
  }'
```

**Resultado esperado**
Pela RN02 ("CPFs com os 11 dígitos iguais (por exemplo, `111.111.111-11`) são inválidos"), deve retornar **HTTP 422** com erro em `motorista_cpf`.

**Resultado obtido**
A API aceita `111.111.111-11` (e outros como `00000000000` e `222.222.222-22`) e cria a viagem com **HTTP 201**.

**Evidência**
```json
HTTP 201
{"id":1,"placa":"ABC1234","motorista_nome":"Carlos Souza","motorista_cpf":"11111111111","motorista_mopp":false,"tipo_veiculo":"TRUCK","peso_carga_kg":8000,"distancia_km":100.0,"carga_perigosa":false,"pracas_pedagio":2,"origem":"Recife","destino":"Salvador","data_partida":"2026-06-20","status":"AGENDADA","criada_em":"2026-06-15T15:00:00+00:00","frete_minimo":"530.00","pedagio":"44.40","valor_total":"574.40"}
```

**Justificativa da severidade e da prioridade**
Severidade **Média** e prioridade **Média**: compromete a integridade cadastral e fiscal permitindo agendamentos com CPFs notadamente inválidos/fictícios.

**Causa provável**
`app/validacoes.py`, linhas 27–33: `cpf_valido` não verifica `len(set(c)) == 1` antes de calcular os dígitos verificadores (para 11 dígitos iguais, a fórmula aritmética coincide com os próprios dígitos).

---

## DEF-10 — Validação de `data_partida` usa a data em UTC em vez do fuso horário `America/Recife`

| Campo | Valor |
|---|---|
| Regra violada | Seção 2 (Fuso horário de referência), RN08 |
| Severidade | Alta |
| Prioridade | Alta |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_validacoes_viagem.py::test_data_partida_fuso_america_recife_hoje` |

**Pré-condições**
Relógio do sistema (`app.relogio.agora_utc()`) entre `00:00` e `02:59` UTC — por exemplo, `2026-06-16T01:30:00+00:00`, que corresponde a `2026-06-15 22:30` em `America/Recife` (UTC-3).

**Passos para reproduzir**
```bash
pytest tests/test_validacoes_viagem.py::test_data_partida_fuso_america_recife_hoje -v -rsx
```
*(Ou executar um `POST /api/v1/viagens` com `data_partida` igual à data local em `America/Recife` no horário entre 21h00 e 23h59 BRT.)*

**Resultado esperado**
Pela Seção 2 ("Fuso horário de referência: `America/Recife`. 'Hoje' é a data corrente nesse fuso") e RN08, `data_partida = "2026-06-15"` é **hoje** em Recife e deve ser aceita com **HTTP 201**.

**Resultado obtido**
A API compara contra `2026-06-16` (data em UTC) e rejeita `"2026-06-15"` como se estivesse no passado (**HTTP 422**).

**Evidência**
```json
HTTP 422
{"erros":[{"campo":"data_partida","mensagem":"A data de partida não pode estar no passado"}]}
```

**Justificativa da severidade e da prioridade**
Severidade **Alta** e prioridade **Alta** porque ocorre **todos os dias durante 3 horas seguidas** (21h00 às 23h59 no horário de Recife/Brasília), bloqueando agendamentos para o próprio dia e deslocando em 1 dia a janela máxima de 90 dias.

**Causa provável**
`app/regras.py`, linha 63: `hoje = relogio.agora_utc().date()` não converte para `ZoneInfo(config.FUSO_HORARIO)` (`America/Recife`) antes de extrair `.date()`.

---

## DEF-11 — Data de partida exatamente a 90 dias de hoje é rejeitada com 422

| Campo | Valor |
|---|---|
| Regra violada | RN08, RF02 |
| Severidade | Média |
| Prioridade | Média |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_validacoes_viagem.py::test_data_partida_exatamente_90_dias_aceita` |

**Pré-condições**
Relógio fixado em `2026-06-15T15:00:00+00:00` (`hoje + 90 dias = 2026-09-13`).

**Passos para reproduzir**
```bash
pytest tests/test_validacoes_viagem.py::test_data_partida_exatamente_90_dias_aceita -v -rsx
```
*(Ou enviar `POST /api/v1/viagens` com `data_partida` igual a `hoje + 90 dias`.)*

**Resultado esperado**
Pela RN08 ("deve estar a no máximo 90 dias de hoje, **inclusive**"), `data_partida = "2026-09-13"` deve ser aceita com **HTTP 201**.

**Resultado obtido**
A API rejeita a data exata de +90 dias com **HTTP 422**.

**Evidência**
```json
HTTP 422
{"erros":[{"campo":"data_partida","mensagem":"A partida deve ocorrer em até 90 dias"}]}
```

**Justificativa da severidade e da prioridade**
Severidade **Média** e prioridade **Média**: erro clássico de limite (*off-by-one*) que reduz a janela contratada para 89 dias, afetando apenas agendamentos no limite exato do 90º dia.

**Causa provável**
`app/regras.py`, linha 66: `(dados.data_partida - hoje).days >= config.JANELA_AGENDAMENTO_DIAS` em vez de `>`.

---

## DEF-12 — Transição proibida `EM_TRANSITO → CANCELADA` é aceita com 200 em vez de rejeitada com 409

| Campo | Valor |
|---|---|
| Regra violada | RN09, RF05 |
| Severidade | Crítica |
| Prioridade | Alta |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_status.py::test_em_transito_para_cancelada_rejeitada` |

**Pré-condições**
Uma viagem criada (`id=1`) e movida para `EM_TRANSITO`.

**Passos para reproduzir**
```bash
curl -s -X POST http://127.0.0.1:8000/api/v1/_teste/reset
DATA_PARTIDA=$(python -c "from datetime import date, timedelta; print((date.today() + timedelta(days=5)).isoformat())")
# 1. Criar viagem (id=1)
curl -s -X POST http://127.0.0.1:8000/api/v1/viagens -H "Content-Type: application/json" \
  -d '{"tipo_veiculo":"TRUCK","distancia_km":100,"peso_carga_kg":8000,"placa":"ABC1234","motorista_nome":"Carlos Souza","motorista_cpf":"529.982.247-25","origem":"Recife","destino":"Salvador","data_partida":"'"$DATA_PARTIDA"'"}'
# 2. Mover para EM_TRANSITO
curl -s -X PATCH http://127.0.0.1:8000/api/v1/viagens/1/status -H "Content-Type: application/json" -d '{"status":"EM_TRANSITO"}'
# 3. Tentar cancelar
curl -s -X PATCH http://127.0.0.1:8000/api/v1/viagens/1/status -H "Content-Type: application/json" -d '{"status":"CANCELADA"}'
```

**Resultado esperado**
Pela RN09 ("Só viagens `AGENDADA` podem ser canceladas. Qualquer outra transição é rejeitada com 409"), deve retornar **HTTP 409** no formato padrão `{"erros": [...]}` e manter o status `EM_TRANSITO`.

**Resultado obtido**
A API aceita o cancelamento com **HTTP 200** e altera o status da viagem em trânsito para `"CANCELADA"`.

**Evidência**
```json
HTTP 200
{"id":1,"placa":"ABC1234","motorista_nome":"Carlos Souza","motorista_cpf":"52998224725","motorista_mopp":false,"tipo_veiculo":"TRUCK","peso_carga_kg":8000,"distancia_km":100.0,"carga_perigosa":false,"pracas_pedagio":2,"origem":"Recife","destino":"Salvador","data_partida":"2026-06-20","status":"CANCELADA","criada_em":"2026-06-15T15:00:00+00:00","frete_minimo":"530.00","pedagio":"44.40","valor_total":"574.40"}
```

**Justificativa da severidade e da prioridade**
Severidade **Crítica** e prioridade **Alta** porque corrompe irreversivelmente o ciclo de vida (`CANCELADA` é estado final!), permitindo cancelar cargas que já estão na estrada e impedindo o registro posterior de `ENTREGUE`.

**Causa provável**
`app/regras.py`, linha 10: `TRANSICOES[StatusViagem.EM_TRANSITO]` inclui `StatusViagem.CANCELADA` indevidamente (`{StatusViagem.ENTREGUE, StatusViagem.CANCELADA}` em vez de `{StatusViagem.ENTREGUE}`).

---

## DEF-13 — Disponibilidade do motorista (RN10) ignora viagens com status `EM_TRANSITO`

| Campo | Valor |
|---|---|
| Regra violada | RN10, RF02 |
| Severidade | Alta |
| Prioridade | Alta |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_viagens.py::test_rn10_conflito_com_viagem_em_transito` |

**Pré-condições**
API em execução.

**Passos para reproduzir**
```bash
curl -s -X POST http://127.0.0.1:8000/api/v1/_teste/reset
DATA_PARTIDA=$(python -c "from datetime import date, timedelta; print((date.today() + timedelta(days=5)).isoformat())")
# 1. Criar viagem 1 e colocá-la EM_TRANSITO
curl -s -X POST http://127.0.0.1:8000/api/v1/viagens -H "Content-Type: application/json" \
  -d '{"tipo_veiculo":"TRUCK","distancia_km":100,"peso_carga_kg":8000,"placa":"ABC1234","motorista_nome":"Carlos Souza","motorista_cpf":"529.982.247-25","origem":"Recife","destino":"Salvador","data_partida":"'"$DATA_PARTIDA"'"}'
curl -s -X PATCH http://127.0.0.1:8000/api/v1/viagens/1/status -H "Content-Type: application/json" -d '{"status":"EM_TRANSITO"}'
# 2. Agendar outra viagem para o mesmo motorista na mesma data
curl -s -X POST http://127.0.0.1:8000/api/v1/viagens -H "Content-Type: application/json" \
  -d '{"tipo_veiculo":"TRUCK","distancia_km":100,"peso_carga_kg":8000,"placa":"ABC1234","motorista_nome":"Carlos Souza","motorista_cpf":"529.982.247-25","origem":"Recife","destino":"Salvador","data_partida":"'"$DATA_PARTIDA"'"}'
```

**Resultado esperado**
Pela RN10 ("não pode ter mais de uma viagem **ativa** (`AGENDADA` ou `EM_TRANSITO`) com a mesma data de partida"), a segunda requisição deve receber **HTTP 409** no formato padrão.

**Resultado obtido**
A API cria uma segunda viagem (**HTTP 201**, `id=2`) para o mesmo motorista na mesma data enquanto a primeira está `EM_TRANSITO`.

**Evidência**
```json
HTTP 201
{"id":2,"placa":"ABC1234","motorista_nome":"Carlos Souza","motorista_cpf":"52998224725","motorista_mopp":false,"tipo_veiculo":"TRUCK","peso_carga_kg":8000,"distancia_km":100.0,"carga_perigosa":false,"pracas_pedagio":2,"origem":"Recife","destino":"Salvador","data_partida":"2026-06-20","status":"AGENDADA","criada_em":"2026-06-15T15:00:00+00:00","frete_minimo":"530.00","pedagio":"44.40","valor_total":"574.40"}
```

**Justificativa da severidade e da prioridade**
Severidade **Alta** e prioridade **Alta** porque gera sobreposição operacional (dupla alocação do mesmo motorista em viagens simultâneas no mesmo dia).

**Causa provável**
`app/regras.py`, linha 15: `STATUS_ATIVOS = {StatusViagem.AGENDADA}` omite `StatusViagem.EM_TRANSITO`.

---

## DEF-14 — Informar status inexistente em `PATCH /api/v1/viagens/{id}/status` gera erro interno 500 (`KeyError`) em vez de 422

| Campo | Valor |
|---|---|
| Regra violada | RF05, Seção 2 |
| Severidade | Alta |
| Prioridade | Alta |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_status.py::test_alterar_status_invalido_422` |

**Pré-condições**
API em execução.

**Passos para reproduzir**
```bash
curl -s -X POST http://127.0.0.1:8000/api/v1/_teste/reset
DATA_PARTIDA=$(python -c "from datetime import date, timedelta; print((date.today() + timedelta(days=5)).isoformat())")
curl -s -X POST http://127.0.0.1:8000/api/v1/viagens -H "Content-Type: application/json" \
  -d '{"tipo_veiculo":"TRUCK","distancia_km":100,"peso_carga_kg":8000,"placa":"ABC1234","motorista_nome":"Carlos Souza","motorista_cpf":"529.982.247-25","origem":"Recife","destino":"Salvador","data_partida":"'"$DATA_PARTIDA"'"}'
curl -i -s -X PATCH http://127.0.0.1:8000/api/v1/viagens/1/status \
  -H "Content-Type: application/json" \
  -d '{"status":"FINALIZADA"}'
```

**Resultado esperado**
Por RF05 ("**422** quando o status informado não existe") e Seção 2, deve retornar **HTTP 422** com corpo `{"erros": [{"campo": "status", "mensagem": "..."}]}`.

**Resultado obtido**
A API lança exceção não tratada `KeyError: 'FINALIZADA'` e retorna **HTTP 500** (`Internal Server Error`) em texto plano.

**Evidência**
```text
HTTP 500
Internal Server Error
```

**Justificativa da severidade e da prioridade**
Severidade **Alta** e prioridade **Alta** porque uma entrada inválida de cliente derruba o tratamento da requisição com erro 500 não estruturado, quebrando clientes REST e gerando falsos alertas de indisponibilidade em monitoramento.

**Causa provável**
`app/modelos.py`, linha 36 (`status: str` em `StatusEntrada`, sem validar contra `StatusViagem`) combinado com `app/main.py`, linha 127 (`novo = StatusViagem[entrada.status]` sem `try/except KeyError`).

---

## DEF-15 — Respostas 404 (viagem não encontrada) não seguem o formato padrão de erro `{"erros": [...]}`

| Campo | Valor |
|---|---|
| Regra violada | Seção 2 (Formato padrão de erro), RF03, RF05 |
| Severidade | Média |
| Prioridade | Média |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_listagem_consulta.py::test_consultar_viagem_inexistente_404_formato_padrao` e `tests/test_status.py::test_alterar_status_viagem_inexistente_404_formato_padrao` |

**Pré-condições**
Repositório sem viagem de `id=999`.

**Passos para reproduzir**
```bash
curl -s http://127.0.0.1:8000/api/v1/viagens/999
curl -s -X PATCH http://127.0.0.1:8000/api/v1/viagens/999/status \
  -H "Content-Type: application/json" -d '{"status":"EM_TRANSITO"}'
```

**Resultado esperado**
Pela Seção 2 ("Toda resposta 404, 409 ou 422 tem o corpo `{"erros": [{"campo": "<nome>", "mensagem": "<texto>"}]}`"), ambas as rotas devem responder **HTTP 404** contendo a chave `"erros"`.

**Resultado obtido**
Ambas retornam o formato padrão interno do FastAPI `{"detail": "Viagem não encontrada"}`, sem a chave `"erros"`.

**Evidência**
```json
GET /api/v1/viagens/999 -> HTTP 404
{"detail":"Viagem não encontrada"}

PATCH /api/v1/viagens/999/status -> HTTP 404
{"detail":"Viagem não encontrada"}
```

**Justificativa da severidade e da prioridade**
Severidade **Média** e prioridade **Média**: embora o código HTTP 404 esteja correto, quebra o contrato JSON único de erros especificado na Seção 2, podendo causar falhas de desserialização em clientes integrados.

**Causa provável**
`app/main.py`, linhas 93 e 126: uso de `raise HTTPException(status_code=404, detail="Viagem não encontrada")` sem um `exception_handler(HTTPException)` que serialize no formato `{"erros": [...]}` (ou retorno direto via `JSONResponse`).

---

## DEF-16 — Filtro `placa` em `GET /api/v1/viagens` não normaliza o valor informado

| Campo | Valor |
|---|---|
| Regra violada | RF04, RN01 |
| Severidade | Média |
| Prioridade | Média |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_listagem_consulta.py::test_listar_filtro_placa_normalizada` |

**Pré-condições**
API em execução.

**Passos para reproduzir**
```bash
curl -s -X POST http://127.0.0.1:8000/api/v1/_teste/reset
DATA_PARTIDA=$(python -c "from datetime import date, timedelta; print((date.today() + timedelta(days=5)).isoformat())")
curl -s -X POST http://127.0.0.1:8000/api/v1/viagens -H "Content-Type: application/json" \
  -d '{"tipo_veiculo":"TRUCK","distancia_km":100,"peso_carga_kg":8000,"placa":"ABC-1234","motorista_nome":"Carlos Souza","motorista_cpf":"529.982.247-25","origem":"Recife","destino":"Salvador","data_partida":"'"$DATA_PARTIDA"'"}'
curl -s "http://127.0.0.1:8000/api/v1/viagens?placa=abc-1234"
```
*(Também ocorre com `?placa=ABC-1234`, `?placa=abc1234` e `?placa=%20%20ABC-1234%20%20`.)*

**Resultado esperado**
Por RF04 ("filtra por placa; a placa informada é normalizada como em RN01"), deve retornar **HTTP 200** com `total_itens = 1` e a viagem correspondente em `itens`.

**Resultado obtido**
A API compara a string bruta da query diretamente contra `v["placa"]`, retornando lista vazia (`total_itens = 0`).

**Evidência**
```json
HTTP 200
{"itens":[],"pagina":1,"tamanho":10,"total_itens":0,"total_paginas":0}
```

**Justificativa da severidade e da prioridade**
Severidade **Média** e prioridade **Média**: faz com que buscas legítimas por placa com hífen ou minúsculas pareçam "sem resultados" para o usuário, embora haja contorno enviando a placa já normalizada (`ABC1234`).

**Causa provável**
`app/main.py`, linhas 107–108: `itens = [v for v in itens if v["placa"] == placa]` não aplica `normalizar_placa(placa)` (que também precisa corrigir `.upper()` conforme DEF-07).

---

## DEF-17 — Cálculo de `total_paginas` na listagem trunca o resultado com divisão inteira (`//`) em vez de arredondar para cima

| Campo | Valor |
|---|---|
| Regra violada | RF04 |
| Severidade | Alta |
| Prioridade | Média |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_listagem_consulta.py::test_listar_paginacao_total_paginas_teto` |

**Pré-condições**
API em execução.

**Passos para reproduzir**
```bash
curl -s -X POST http://127.0.0.1:8000/api/v1/_teste/reset
DATA_PARTIDA=$(python -c "from datetime import date, timedelta; print((date.today() + timedelta(days=5)).isoformat())")
for CPF in "10000000019" "10000000280" "10000000361"; do
  curl -s -X POST http://127.0.0.1:8000/api/v1/viagens -H "Content-Type: application/json" \
    -d '{"tipo_veiculo":"TRUCK","distancia_km":100,"peso_carga_kg":8000,"placa":"ABC1234","motorista_nome":"Carlos Souza","motorista_cpf":"'"$CPF"'","origem":"Recife","destino":"Salvador","data_partida":"'"$DATA_PARTIDA"'"}' > /dev/null
done
curl -s "http://127.0.0.1:8000/api/v1/viagens?pagina=1&tamanho=10"
```

**Resultado esperado**
Por RF04 ("`total_paginas` é o número de páginas necessárias para exibir todos os itens filtrados (0 quando não há itens)"), para `total_itens = 3` e `tamanho = 10` deve retornar **`total_paginas = 1`** (e para `11` itens com `tamanho = 10`, **`total_paginas = 2`**).

**Resultado obtido**
Para 3 itens com `tamanho = 10`, a API retorna **`total_paginas = 0`** apesar de devolver 3 itens em `itens` (`3 // 10 == 0`). Para 11 itens com `tamanho = 10`, retorna `total_paginas = 1`, ocultando a segunda página.

**Evidência**
```json
HTTP 200
{"itens":[{"id":1,"placa":"ABC1234",...},{"id":2,"placa":"ABC1234",...},{"id":3,"placa":"ABC1234",...}],"pagina":1,"tamanho":10,"total_itens":3,"total_paginas":0}
```

**Justificativa da severidade e da prioridade**
Severidade **Alta** e prioridade **Média**: embora `itens` e `total_itens` da página consultada sejam devolvidos, qualquer cliente web/mobile ou rotina de integração que itere `pagina = 1..total_paginas` perde silenciosamente todos os registros da última página parcial (ex.: o 11º item em `total_itens = 11, tamanho = 10`) ou interpreta `total_paginas = 0` (para 1 a 9 viagens) como ausência de páginas navegáveis. A prioridade é Média porque consumidores podem contornar temporariamente calculando `ceil(total_itens / tamanho)` no cliente até a correção.

**Causa provável**
`app/main.py`, linha 118: `"total_paginas": total // tamanho` em vez de `math.ceil(total / tamanho)` (ou `(total + tamanho - 1) // tamanho` / `-(-total // tamanho)`).

---

## DEF-18 — `distancia_km` com mais de 28 dígitos significativos gera erro interno HTTP 500 (`decimal.InvalidOperation`) em vez de 422

| Campo | Valor |
|---|---|
| Regra violada | RN05, Seção 5, Seção 2 |
| Severidade | Baixa |
| Prioridade | Baixa |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_cotacoes.py::test_distancia_extrema_acima_precisao_decimal_rejeitada_422` |

**Pré-condições**
API em execução.

**Passos para reproduzir**
```bash
curl -i -s -X POST http://127.0.0.1:8000/api/v1/cotacoes \
  -H "Content-Type: application/json" \
  -d '{"tipo_veiculo":"VUC","distancia_km":100000000000000000000000000000,"peso_carga_kg":100}'
```
*(Também ocorre com notação científica JSON, como `"distancia_km": 1e30`, tanto em `/api/v1/cotacoes` quanto em `/api/v1/viagens`.)*

**Resultado esperado**
Pela RN05 ("Entre 1 e 3.000 km, inclusive") e Seção 5 ("Qualquer violação de RN01 a RN08... gera **422** no formato padrão de erro"), qualquer número acima de `3000` km deve ser rejeitado com **HTTP 422** e corpo `{"erros": [{"campo": "distancia_km", "mensagem": "..."}]}`.

**Resultado obtido**
A API lança exceção não tratada `decimal.InvalidOperation` e responde **HTTP 500** (`Internal Server Error`) em texto plano.

**Evidência**
```text
HTTP 500
Internal Server Error
```

**Justificativa da severidade e da prioridade**
Severidade **Baixa** e prioridade **Baixa**: só é acionado por entradas numéricas extremas fora de qualquer operação logística real (> 28 dígitos significativos), mas constitui falha real de robustez e contrato HTTP (mesma classe de erro 500 não tratado de `DEF-14` perante entrada inválida do cliente).

**Causa provável**
`app/regras.py`, linhas 28–32: `if d != d.quantize(Decimal("0.1")):` é executado **antes** da verificação de faixa `1 <= d <= 3000`. Quando `d` possui mais de 28 dígitos inteiros (precisão padrão do contexto `decimal` do Python), `d.quantize(Decimal("0.1"))` exige > 28 dígitos significativos e lança `decimal.InvalidOperation`. Inverter a ordem para validar `config.DISTANCIA_MIN_KM <= d <= config.DISTANCIA_MAX_KM` primeiro (ou verificar `d.as_tuple().exponent < -1`) elimina a exceção.
