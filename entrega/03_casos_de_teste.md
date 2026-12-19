# Projeto de Casos de Teste — RotaCerta API (v1.3)

Todos os resultados esperados abaixo foram calculados **exclusivamente a partir de `docs/ESPECIFICACAO.md`**, considerando as premissas documentadas em `entrega/01_analise_especificacao.md`. Os dados de entrada (placas, nomes e CPFs) são integralmente fictícios.

**Legenda de técnicas:**
- **AVL** — Análise de Valor-Limite
- **PE** — Partição de Equivalência
- **TD** — Tabela de Decisão
- **TE** — Teste de Transição de Estados

**Premissa temporal padrão dos testes:** quando não indicado o contrário, o relógio (`app.relogio.agora_utc()`) é fixado em `2026-06-15T15:00:00+00:00` (12h00 em `America/Recife`, logo `hoje = 2026-06-15`, `hoje + 90 dias = 2026-09-13`).

---

## Grupo 1 — Análise de Valor-Limite (AVL)

Cobre os extremos exatos e valores imediatamente fora dos limites de capacidade (`RN04`), distância e precisão numérica (`RN05`, `RN06`), praças de pedágio (`RF01`), nome do motorista (`RF02`/`RN03`), janela de data de partida e virada de dia em `America/Recife` (`RN08`, Seção 2) e paginação (`RF04`).

| ID | Regra | Técnica | Pré-condições | Entrada | Resultado esperado (pela especificação) | Automatizado | Nome do teste |
|---|---|---|---|---|---|---|---|
| **CT-001** | RF01, RN04 | AVL | — | `POST /api/v1/cotacoes`: `tipo_veiculo="VUC"`, `peso_carga_kg=0` (e negativos), `distancia_km=10` | **422**, `erros` contém `campo="peso_carga_kg"` | sim | `tests/test_cotacoes.py::test_peso_abaixo_do_minimo_rejeitado` |
| **CT-002** | RF01, RN04 | AVL | — | `POST /api/v1/cotacoes`: `tipo_veiculo="VUC"`, `peso_carga_kg=1`, `distancia_km=10` | **200** (`frete_minimo="101.00"`, `pedagio="0.00"`, `valor_total="101.00"`) | sim | `tests/test_cotacoes.py::test_peso_minimo_valido_aceito` |
| **CT-003** | RF01, RN04 | AVL | — | `POST /api/v1/cotacoes`: peso igual à carga máxima para cada veículo (`VUC=3000`, `TOCO=6000`, `TRUCK=14000`, `CARRETA=33000`, `BITREM=45000`), `distancia_km=10` | **200** (aceito — RN04: "menor ou igual à carga máxima") | sim | `tests/test_cotacoes.py::test_peso_igual_carga_maxima_aceito` |
| **CT-004** | RF01, RN04 | AVL | — | `POST /api/v1/cotacoes`: peso `carga_max + 1` para cada veículo (`VUC=3001`, `TOCO=6001`, `TRUCK=14001`, `CARRETA=33001`, `BITREM=45001`) | **422**, `erros` contém `campo="peso_carga_kg"` | sim | `tests/test_cotacoes.py::test_peso_acima_carga_maxima_rejeitado` |
| **CT-005** | RF01, RN05 | AVL | — | `POST /api/v1/cotacoes`: `tipo_veiculo="VUC"`, `peso_carga_kg=100`, `distancia_km=0.9` (e `0`, `-10`) | **422**, `erros` contém `campo="distancia_km"` | sim | `tests/test_cotacoes.py::test_distancia_abaixo_minimo_rejeitada` |
| **CT-006** | RF01, RN05, RN06 | AVL | — | `POST /api/v1/cotacoes`: `tipo_veiculo="VUC"`, `peso_carga_kg=100`, `distancia_km=1` | **200** (`2.10 × 1 + 80.00 = "82.10"`, `pedagio="0.00"`, `valor_total="82.10"`) | sim | `tests/test_cotacoes.py::test_distancia_minima_valida` |
| **CT-077** | RF01, RN05, RN06 | AVL | — | `POST /api/v1/cotacoes`: `tipo_veiculo="VUC"`, `peso_carga_kg=100`, `distancia_km=1.5` (1 casa decimal válida) | **200** (`2.10 × 1.5 + 80.00 = "83.15"`, `pedagio="0.00"`, `valor_total="83.15"`) | sim | `tests/test_cotacoes.py::test_distancia_uma_casa_decimal_valida` |
| **CT-007** | RF01, RN05, RN06 | AVL | — | `POST /api/v1/cotacoes`: `tipo_veiculo="CARRETA"`, `peso_carga_kg=1000`, `distancia_km=999.9` | **200** sem desconto (`4.90 × 999.9 + 260.00 = 5159.51` → `frete_minimo="5159.51"`) | sim | `tests/test_cotacoes.py::test_distancia_999_9_sem_desconto` |
| **CT-008** | RF01, RN05, RN06 | AVL | — | `POST /api/v1/cotacoes`: `tipo_veiculo="VUC"`, `peso_carga_kg=100`, `distancia_km=1000` | **200** com desconto de 10% (`(2.10 × 1000 + 80.00) × 0.90 = 2180 × 0.90 = "1962.00"`) | sim | `tests/test_cotacoes.py::test_distancia_1000_recebe_desconto` |
| **CT-009** | RF01, RN05, RN06 | AVL | — | `POST /api/v1/cotacoes`: `tipo_veiculo="CARRETA"`, `peso_carga_kg=1000`, `distancia_km=1000.1` | **200** com desconto (`(4.90 × 1000.1 + 260.00) × 0.90 = 4644.441 → "4644.44"`) | sim | `tests/test_cotacoes.py::test_distancia_1000_1_recebe_desconto` |
| **CT-010** | RF01, RN05, RN06 | AVL | — | `POST /api/v1/cotacoes`: `tipo_veiculo="VUC"`, `peso_carga_kg=100`, `distancia_km=3000` | **200** (`(2.10 × 3000 + 80.00) × 0.90 = 6380 × 0.90 = "5742.00"`) | sim | `tests/test_cotacoes.py::test_distancia_maxima_valida` |
| **CT-011** | RF01, RN05 | AVL | — | `POST /api/v1/cotacoes`: `tipo_veiculo="VUC"`, `peso_carga_kg=100`, `distancia_km=3000.1` | **422**, `erros` contém `campo="distancia_km"` | sim | `tests/test_cotacoes.py::test_distancia_acima_maximo_rejeitada` |
| **CT-078** | RF01, RN05, Seção 5 | AVL | — | `POST /api/v1/cotacoes`: `tipo_veiculo="VUC"`, `peso_carga_kg=100`, `distancia_km=10**29` (30 dígitos, > 3000 km) | **422** no formato padrão, `erros` contém `campo="distancia_km"` (nunca HTTP 500) | sim | `tests/test_cotacoes.py::test_distancia_extrema_acima_precisao_decimal_rejeitada_422` |
| **CT-012** | RF01, RN05 | AVL | — | `POST /api/v1/cotacoes`: `distancia_km` ∈ `{10.25, 1.01, 100.123}` (> 1 casa decimal) | **422**, `erros` contém `campo="distancia_km"` | sim | `tests/test_cotacoes.py::test_distancia_mais_de_uma_casa_decimal_rejeitada` |
| **CT-013** | RF01, RN07 | AVL | — | `POST /api/v1/cotacoes`: `pracas_pedagio=-1` | **422**, `erros` contém `campo="pracas_pedagio"` | sim | `tests/test_cotacoes.py::test_pracas_pedagio_negativo_rejeitado` |
| **CT-014** | RF01, RN07 | AVL | — | `POST /api/v1/cotacoes`: `tipo_veiculo="VUC"`, `distancia_km=10`, `peso_carga_kg=100`, `pracas_pedagio=0` e `pracas_pedagio=50` | **200** (`0` → `pedagio="0.00"`; `50` → `7.40 × 2 × 50 = "740.00"`) | sim | `tests/test_cotacoes.py::test_pracas_pedagio_limites_validos` |
| **CT-015** | RF01, RN07 | AVL | — | `POST /api/v1/cotacoes`: `pracas_pedagio=51` | **422**, `erros` contém `campo="pracas_pedagio"` | sim | `tests/test_cotacoes.py::test_pracas_pedagio_acima_maximo_rejeitado` |
| **CT-016** | RF02, RN03 | AVL | Relógio fixo | `POST /api/v1/viagens`: `motorista_nome=""`, `"   "` e `"\t\n"` (0 chars úteis) | **422**, `erros` contém `campo="motorista_nome"` | sim | `tests/test_validacoes_viagem.py::test_motorista_nome_vazio_rejeitado` |
| **CT-017** | RF02, RN03 | AVL | Relógio fixo | `POST /api/v1/viagens`: `motorista_nome=" A "` (1 char útil) e `" " + "A"*100 + " "` (100 chars úteis) | **201**, `motorista_nome` armazenado sem espaços nas pontas (`AMB-14`) | sim | `tests/test_validacoes_viagem.py::test_motorista_nome_limites_validos` |
| **CT-018** | RF02, RN03 | AVL | Relógio fixo | `POST /api/v1/viagens`: `motorista_nome="A"*101` | **422**, `erros` contém `campo="motorista_nome"` | sim | `tests/test_validacoes_viagem.py::test_motorista_nome_acima_limite_rejeitado` |
| **CT-019** | RF02, RN08 | AVL | Relógio `2026-06-15T15:00Z` | `POST /api/v1/viagens`: `data_partida="2026-06-14"` (`hoje - 1`) | **422**, `erros` contém `campo="data_partida"` | sim | `tests/test_validacoes_viagem.py::test_data_partida_passado_rejeitada` |
| **CT-020** | RF02, RN08 | AVL | Relógio `2026-06-15T15:00Z` | `POST /api/v1/viagens`: `data_partida="2026-06-15"` (`hoje`) | **201** | sim | `tests/test_validacoes_viagem.py::test_data_partida_hoje_aceita` |
| **CT-021** | RF02, RN08 | AVL | Relógio `2026-06-15T15:00Z` | `POST /api/v1/viagens`: `data_partida="2026-09-13"` (`hoje + 90 dias`) | **201** (RN08: "no máximo 90 dias de hoje, inclusive") | sim | `tests/test_validacoes_viagem.py::test_data_partida_exatamente_90_dias_aceita` |
| **CT-022** | RF02, RN08 | AVL | Relógio `2026-06-15T15:00Z` | `POST /api/v1/viagens`: `data_partida="2026-09-14"` (`hoje + 91 dias`) | **422**, `erros` contém `campo="data_partida"` | sim | `tests/test_validacoes_viagem.py::test_data_partida_91_dias_rejeitada` |
| **CT-023** | Seção 2, RN08 | AVL | Relógio `2026-06-16T01:30:00Z` (= `2026-06-15 22:30` em `America/Recife`) | `POST /api/v1/viagens`: `data_partida="2026-06-15"` ("hoje" em Recife, mas "ontem" em UTC) | **201** ("Hoje" é a data corrente em `America/Recife`) | sim | `tests/test_validacoes_viagem.py::test_data_partida_fuso_america_recife_hoje` |
| **CT-079** | Seção 2, RN08 | AVL | Relógio `2026-06-16T03:00:00Z` (= `2026-06-16 00:00` em `America/Recife`) | `POST /api/v1/viagens`: `data_partida="2026-06-15"` (já virou meia-noite em Recife) | **422**, `erros` contém `campo="data_partida"` | sim | `tests/test_validacoes_viagem.py::test_data_partida_fuso_recife_apos_meia_noite_rejeita_ontem` |
| **CT-080** | Seção 2, RN08 | AVL | Relógio `2026-06-16T01:30:00Z` (= `2026-06-15 22:30` em `America/Recife`) | `POST /api/v1/viagens`: `data_partida="2026-09-14"` (`hoje + 91 dias` em Recife) | **422**, `erros` contém `campo="data_partida"` | sim | `tests/test_validacoes_viagem.py::test_data_partida_fuso_recife_acima_90_dias_rejeitada` |
| **CT-024** | RF04 | AVL | — | `GET /api/v1/viagens?pagina=0` | **422**, formato padrão `erros` contém `campo="pagina"` | sim | `tests/test_listagem_consulta.py::test_listar_pagina_zero_rejeitada` |
| **CT-025** | RF04 | AVL | — | `GET /api/v1/viagens?tamanho=0` e `GET /api/v1/viagens?tamanho=51` | **422**, formato padrão `erros` contém `campo="tamanho"` | sim | `tests/test_listagem_consulta.py::test_listar_tamanho_fora_limites_rejeitado` |
| **CT-026** | RF04 | AVL | 1 viagem criada | `GET /api/v1/viagens?pagina=1&tamanho=1` e `tamanho=50` | **200**, `pagina=1`, `total_itens=1`, `itens` com 1 viagem | sim | `tests/test_listagem_consulta.py::test_listar_limites_validos_paginacao` |

---

## Grupo 2 — Partição de Equivalência (PE)

Cobre partições válidas e inválidas de tipos de veículo (`RN04`), placas (`RN01`), CPFs (`RN02`), origem/destino (`RN03`), campos obrigatórios/tipos (`Seção 5`), contrato completo de resposta (`RF01`–`RF04`, `Seção 2`) e rotas de apoio (`RF06`).

| ID | Regra | Técnica | Pré-condições | Entrada | Resultado esperado (pela especificação) | Automatizado | Nome do teste |
|---|---|---|---|---|---|---|---|
| **CT-027** | RF01, RN04 | PE | — | `POST /api/v1/cotacoes`: `tipo_veiculo` ∈ `{"MOTO", "truck", "", "CAMINHONETE"}` | **422**, `erros` contém `campo="tipo_veiculo"` | sim | `tests/test_cotacoes.py::test_tipo_veiculo_invalido` |
| **CT-028** | RF01 | PE | Repositório vazio | `POST /api/v1/cotacoes` válida seguida de `GET /api/v1/viagens` | **200** com exatamente os 7 campos especificados, valores monetários `"0.00"`; `GET /viagens` retorna `total_itens=0` | sim | `tests/test_cotacoes.py::test_cotacao_contrato_e_nao_persiste` |
| **CT-029** | RF01, Seção 5 | PE | — | `POST /api/v1/cotacoes` com campo obrigatório ausente (`tipo_veiculo`, `distancia_km`, `peso_carga_kg`) ou tipo incompatível (`"cem"`, `"mil"`) | **422** no formato padrão `{"erros": [{"campo": ..., "mensagem": ...}]}` | sim | `tests/test_cotacoes.py::test_cotacao_campos_ausentes_ou_tipo_invalido` |
| **CT-030** | RF02, RN01 | PE | Relógio fixo | `POST /api/v1/viagens` com placas válidas em maiúsculas: `"ABC1234"`, `"ABC-1234"`, `"  ABC-1234  "`, `"ABC1D23"`, `"  QWE4R56  "` | **201**, placa armazenada normalizada (`"ABC1234"`, `"ABC1D23"`, `"QWE4R56"`) | sim | `tests/test_validacoes_viagem.py::test_placa_valida_maiuscula_normalizada` |
| **CT-031** | RF02, RN01 | PE | Relógio fixo | `POST /api/v1/viagens` com placas válidas em minúsculas/mistas: `"abc1234"`, `"abc-1234"`, `"abc1d23"`, `"  AbC-1234  "` | **201**, placa convertida para maiúsculas e normalizada (`"ABC1234"`, `"ABC1D23"`) | sim | `tests/test_validacoes_viagem.py::test_placa_minuscula_aceita_e_normalizada` |
| **CT-032** | RF02, RN01 | PE | Relógio fixo | `POST /api/v1/viagens` com placas inválidas: `"AB12345"`, `"ABCD123"`, `"1234567"`, `"ABC123"`, `""`, `"ABC12D3"` | **422**, `erros` contém `campo="placa"` | sim | `tests/test_validacoes_viagem.py::test_placa_invalida_rejeitada` |
| **CT-033** | RF02, RN02 | PE | Relógio fixo | `POST /api/v1/viagens` com CPFs válidos com e sem pontuação (`"529.982.247-25"`, `"52998224725"`, `"100.000.000-19"`) | **201**, `motorista_cpf` armazenado somente com 11 dígitos | sim | `tests/test_validacoes_viagem.py::test_cpf_valido_formatos_e_normalizacao` |
| **CT-034** | RF02, RN02 | PE | Relógio fixo | `POST /api/v1/viagens` com CPFs válidos cujo cálculo de DV gera resto `10 → 0` (`"10000000108"` e `"100.000.028-10"`) | **201**, `motorista_cpf` normalizado com 11 dígitos | sim | `tests/test_validacoes_viagem.py::test_cpf_valido_com_dv_zero_resto_dez_aceito` |
| **CT-035** | RF02, RN02 | PE | Relógio fixo | `POST /api/v1/viagens` com CPFs de 11 dígitos iguais (`"111.111.111-11"`, `"00000000000"`, `"222.222.222-22"`) | **422**, `erros` contém `campo="motorista_cpf"` | sim | `tests/test_validacoes_viagem.py::test_cpf_digitos_iguais_rejeitado` |
| **CT-036** | RF02, RN02 | PE | Relógio fixo | `POST /api/v1/viagens` com CPFs inválidos (DV errado `"529.982.247-26"`, `<11` dígitos `"1234567890"`, `>11` `"529982247250"`, vazio `""`) | **422**, `erros` contém `campo="motorista_cpf"` | sim | `tests/test_validacoes_viagem.py::test_cpf_invalido_rejeitado` |
| **CT-037** | RF02, RN03 | PE | Relógio fixo | `POST /api/v1/viagens` com `origem=""` ou `"   "`, `destino=""` ou `"   "`, ou `origem="Recife"` e `destino="recife"` / `"  RECIFE  "` | **422**, `erros` contém `campo="origem"` ou `campo="destino"` conforme violação | sim | `tests/test_validacoes_viagem.py::test_origem_e_destino_invalidos` |
| **CT-038** | RF02, Seção 5 | PE | Relógio fixo | `POST /api/v1/viagens` com múltiplos campos inválidos simultâneos (`tipo_veiculo`, `placa`, `motorista_cpf`, `destino=origem`) | **422**, `erros` contém uma entrada para cada campo inválido | sim | `tests/test_validacoes_viagem.py::test_multiplos_erros_retornados_juntos` |
| **CT-039** | RF02, RF03 | PE | Relógio fixo | `POST /api/v1/viagens` válida seguida de `GET /api/v1/viagens/{id}` | **201** contendo exatamente as 18 chaves de RF02 (`status="AGENDADA"`, campos normalizados, `criada_em` ISO 8601 igual ao instante do relógio, valores idênticos à cotação); **200** na consulta com JSON idêntico | sim | `tests/test_viagens.py::test_criar_e_consultar_viagem_sucesso` |
| **CT-081** | RF02 | PE | Relógio fixo | Duas chamadas consecutivas válidas a `POST /api/v1/viagens` | **201** em ambas, com `v2["id"] == v1["id"] + 1` (`id` inteiro sequencial) | sim | `tests/test_viagens.py::test_ids_sequenciais` |
| **CT-040** | RF03, Seção 2 | PE | Repositório vazio | `GET /api/v1/viagens/999` | **404** no formato padrão `{"erros": [{"campo": ..., "mensagem": ...}]}` | sim | `tests/test_listagem_consulta.py::test_consultar_viagem_inexistente_404_formato_padrao` |
| **CT-041** | RF04 | PE | Repositório vazio | `GET /api/v1/viagens` | **200**, `{"itens": [], "pagina": 1, "tamanho": 10, "total_itens": 0, "total_paginas": 0}` | sim | `tests/test_listagem_consulta.py::test_listar_vazio` |
| **CT-042** | RF04 | PE | 3 viagens com datas distintas e empatadas | `GET /api/v1/viagens` | **200**, itens ordenados por `data_partida` crescente e desempate por `id` crescente | sim | `tests/test_listagem_consulta.py::test_listar_ordenacao_data_e_desempate_id` |
| **CT-043** | RF04 | PE | Viagens com status distintos | `GET /api/v1/viagens?status=EM_TRANSITO` e `GET /api/v1/viagens?status=INEXISTENTE` | **200** apenas com viagens `EM_TRANSITO`; **422** no formato padrão para status inválido | sim | `tests/test_listagem_consulta.py::test_listar_filtro_status` |
| **CT-044** | RF04, RN01 | PE | Viagens criadas com placas `ABC1234` e `QWE4R56` | `GET /api/v1/viagens?placa=ABC1234` (exata) e `?placa=ABC-1234`, `abc1234`, `abc-1234`, `  ABC-1234  ` (não normalizadas) | **200**, `total_itens=1` em todos os formatos (RF04: placa informada é normalizada como em RN01) | sim | `tests/test_listagem_consulta.py::test_listar_filtro_placa_exata`, `tests/test_listagem_consulta.py::test_listar_filtro_placa_normalizada` |
| **CT-084** | RF04 | PE | 3 viagens (`ABC1234` AGENDADA, `ABC1234` EM_TRANSITO, `QWE4R56` EM_TRANSITO) | `GET /api/v1/viagens?status=EM_TRANSITO&placa=ABC1234` | **200**, `total_itens=1`, contendo apenas a viagem que satisfaz ambos os filtros | sim | `tests/test_listagem_consulta.py::test_listar_filtros_combinados_status_e_placa` |
| **CT-045** | RF04 | PE | 3 viagens e depois 11 viagens criadas | `GET /api/v1/viagens` com `tamanho=10` nas páginas `1`, `2` e `3` | `3` itens com `tamanho=10`: `total_paginas=1`; `11` itens com `tamanho=10`: `total_paginas=2`, pág. 1 com 10 itens, pág. 2 com 1 item, pág. 3 com `itens=[]` | sim | `tests/test_listagem_consulta.py::test_listar_paginacao_total_paginas_teto` |
| **CT-083** | RF04 | PE | 2 viagens criadas (`tamanho=2`) | `GET /api/v1/viagens?pagina=2&tamanho=2` (página além de `total_paginas=1`) | **200**, `itens=[]`, `total_itens=2`, `total_paginas=1` (`AMB-07`) | sim | `tests/test_listagem_consulta.py::test_listar_pagina_alem_do_total` |
| **CT-046** | RF06 | PE | 1 viagem criada | `GET /health` e `POST /api/v1/_teste/reset` seguido de `GET /api/v1/viagens` | `/health` → **200** com `status="ok"` e `versao` iniciada por `"1.3"`; `/_teste/reset` → **204** e `GET /viagens` retorna `total_itens=0` | sim | `tests/test_viagens.py::test_rotas_de_apoio_health_e_reset` |

---

## Grupo 3 — Tabela de Decisão (TD)

### 3A — Cálculo financeiro de frete mínimo, pedágio e total (`RF01`, `RF02`, `RN04`, `RN06`, `RN07`)

**Tabela de decisão das regras compostas de frete (`RN06`):**

| Condição / Ação | R1 (Padrão) | R2 (Perigosa curta) | R3 (Normal longa) | R4 (Perigosa longa) |
|---|:---:|:---:|:---:|:---:|
| **C1:** `carga_perigosa == True`? | F | **V** | F | **V** |
| **C2:** `distancia_km >= 1000`? | F | F | **V** | **V** |
| **A1:** `comp = custo_km × distancia` | X | X | X | X |
| **A2:** Acréscimo `+20%` **só sobre `comp`** (`comp = comp × 1.20`) | — | **X** | — | **X** |
| **A3:** Soma `frete = comp + carga_descarga` | X | X | X | X |
| **A4:** Desconto `-10%` sobre `frete` (`frete = frete × 0.90`) | — | — | **X** | **X** |
| **A5:** `ROUND_HALF_UP` para 2 casas apenas no final + pedágio (`7.40 × eixos × praças`) | X | X | X | X |
| **Casos derivados** | CT-047 a CT-051 | CT-052, CT-082 | CT-008 a CT-010, CT-054 | CT-053 |

| ID | Regra | Técnica | Pré-condições | Condições / Entrada (`rota`, `tipo`, `dist`, `perigosa`, `pracas`) | Resultado esperado (com cálculo pela especificação) | Automatizado | Nome do teste |
|---|---|---|---|---|---|---|---|
| **CT-047** | RF01, RN04, RN06, RN07 | TD (R1) | — | `/cotacoes`: `VUC`, `100 km`, `perigosa=False`, `pracas=0` | `2.10×100 + 80 = 290.00` → `frete_minimo="290.00"`, `pedagio="0.00"`, `valor_total="290.00"` | sim | `tests/test_cotacoes.py::test_calculo_basico_por_veiculo` |
| **CT-048** | RF01, RN04, RN06, RN07 | TD (R1) | — | `/cotacoes`: `TOCO`, `100 km`, `perigosa=False`, `pracas=1` | `2.80×100 + 120 = 400.00`; pedágio `7.40×2×1 = 14.80`; `valor_total="414.80"` | sim | `tests/test_cotacoes.py::test_calculo_basico_por_veiculo` |
| **CT-049** | RF01, RN04, RN06, RN07 | TD (R1) | — | `/cotacoes`: `TRUCK`, `100 km`, `perigosa=False`, `pracas=2` | `3.50×100 + 180 = 530.00`; pedágio `7.40×3×2 = 44.40`; `valor_total="574.40"` | sim | `tests/test_cotacoes.py::test_calculo_basico_por_veiculo` |
| **CT-050** | RF01, RN04, RN06, RN07 | TD (R1) | — | `/cotacoes`: `CARRETA`, `100 km`, `perigosa=False`, `pracas=2` | `4.90×100 + 260 = 750.00`; pedágio `7.40×5×2 = 74.00`; `valor_total="824.00"` | sim | `tests/test_cotacoes.py::test_calculo_basico_por_veiculo` |
| **CT-051** | RF01, RN04, RN06, RN07 | TD (R1) | — | `/cotacoes`: `BITREM`, `100 km`, `perigosa=False`, `pracas=3` | `6.20×100 + 340 = 960.00`; pedágio **`7.40×7×3 = 155.40`** (7 eixos na RN04); `valor_total="1115.40"` | sim | `tests/test_cotacoes.py::test_pedagio_bitrem_sete_eixos` |
| **CT-052** | RF01, RN06 | TD (R2) | — | `/cotacoes`: `CARRETA`, `100 km`, `perigosa=True`, `pracas=0` | `comp = 4.90×100×1.20 = 588.00`; `frete = 588.00 + 260.00 = "848.00"`; `valor_total="848.00"` | sim | `tests/test_cotacoes.py::test_calculo_carga_perigosa_incide_apenas_sobre_distancia` |
| **CT-082** | RF02, RN06 | TD (R2) | Relógio fixo | `/viagens`: `CARRETA`, `100 km`, `perigosa=True`, `motorista_mopp=True`, `pracas=0` | **201**, `frete_minimo="848.00"`, `pedagio="0.00"`, `valor_total="848.00"` (mesma regra da cotação) | sim | `tests/test_viagens.py::test_viagem_carga_perigosa_usa_mesma_regra_financeira_da_cotacao` |
| **CT-053** | RF01, RN06 | TD (R4) | — | `/cotacoes`: `CARRETA`, `1000 km`, `perigosa=True`, `pracas=2` | `comp = 4.90×1000×1.20 = 5880`; `frete = (5880 + 260)×0.90 = "5526.00"`; pedágio `74.00`; `valor_total="5600.00"` | sim | `tests/test_cotacoes.py::test_calculo_carga_perigosa_e_desconto_1000km` |
| **CT-054** | RF01, RN06 | TD (R3) | — | `/cotacoes`: `TRUCK`, `1000.3 km` e `1007.5 km`, `perigosa=False`, `pracas=0` (empates `.xx5` para `ROUND_HALF_UP`) | `1000.3 km`: `(3.50×1000.3 + 180)×0.90 = 3312.945` → **`"3312.95"`**; `1007.5 km`: `(3.50×1007.5 + 180)×0.90 = 3335.625` → **`"3335.63"`** | sim | `tests/test_cotacoes.py::test_arredondamento_meio_para_cima` |

### 3B — Carga perigosa × curso MOPP (`RF02`, `RN11`)

**Tabela de decisão completa (`2 × 3 = 6` regras):**

| Condição / Ação | R1 | R2 | R3 | R4 | R5 | R6 |
|---|:---:|:---:|:---:|:---:|:---:|:---:|
| **C1:** `carga_perigosa` | `False` | `False` | `False` | `True` | `True` | `True` |
| **C2:** `motorista_mopp` na entrada | omitido | `False` | `True` | `True` | `False` | omitido |
| **Ação esperada** | **201** (`mopp=False`) | **201** (`mopp=False`) | **201** (`mopp=True`) | **201** (`mopp=True`) | **422** (`motorista_mopp`) | **422** (`motorista_mopp`) |
| **Caso de teste** | CT-055 | CT-056 | CT-057 | CT-058 | CT-059 | CT-060 |

| ID | Regra | Técnica | Pré-condições | `carga_perigosa` | `motorista_mopp` | Resultado esperado | Automatizado | Nome do teste |
|---|---|---|---|---|---|---|---|---|
| **CT-055** | RF02, RN11 | TD (R1) | Relógio fixo | `False` | omitido (padrão `False`) | **201**, `motorista_mopp=False` | sim | `tests/test_validacoes_viagem.py::test_mopp_tabela_decisao_validos` |
| **CT-056** | RF02, RN11 | TD (R2) | Relógio fixo | `False` | `False` | **201**, `motorista_mopp=False` | sim | `tests/test_validacoes_viagem.py::test_mopp_tabela_decisao_validos` |
| **CT-057** | RF02, RN11 | TD (R3) | Relógio fixo | `False` | `True` | **201**, `motorista_mopp=True` | sim | `tests/test_validacoes_viagem.py::test_mopp_tabela_decisao_validos` |
| **CT-058** | RF02, RN11 | TD (R4) | Relógio fixo | `True` | `True` | **201**, `motorista_mopp=True` | sim | `tests/test_validacoes_viagem.py::test_mopp_tabela_decisao_validos` |
| **CT-059** | RF02, RN11 | TD (R5) | Relógio fixo | `True` | `False` | **422**, `erros` contém `campo="motorista_mopp"` | sim | `tests/test_validacoes_viagem.py::test_carga_perigosa_com_mopp_false_rejeitada` |
| **CT-060** | RF02, RN11 | TD (R6) | Relógio fixo | `True` | omitido (padrão `False`) | **422**, `erros` contém `campo="motorista_mopp"` | sim | `tests/test_validacoes_viagem.py::test_carga_perigosa_com_mopp_omitido_rejeitada` |

### 3C — Disponibilidade do motorista e precedência (`RF02`, `RN10`)

**Tabela de decisão (`RN10` + precedência de `RN01–RN08/RN11`):**

| Condição / Ação | R1 | R2 | R3 | R4 | R5 | R6 |
|---|:---:|:---:|:---:|:---:|:---:|:---:|
| **C1:** Payload válido em RN01–RN08 e RN11? | **F** | V | V | V | V | V |
| **C2:** Mesmo CPF (após normalização) e mesma `data_partida`? | V | V | V | V | V | **F** |
| **C3:** Status da viagem existente na mesma data | `AGENDADA` | `AGENDADA` | `EM_TRANSITO` | `CANCELADA` | `ENTREGUE` | `AGENDADA` |
| **Ação esperada** | **422** | **409** | **409** | **201** | **201** | **201** |
| **Caso de teste** | CT-066 | CT-061 | CT-062 | CT-063 | CT-064 | CT-065 |

| ID | Regra | Técnica | Pré-condições | Entrada (2ª viagem) | Resultado esperado | Automatizado | Nome do teste |
|---|---|---|---|---|---|---|---|
| **CT-061** | RF02, RN10 | TD (R2) | Motorista CPF `X` tem viagem `AGENDADA` em `D1` | Mesmo CPF `X` (com pontuação diferente) na data `D1` | **409**, formato padrão `{"erros": [{"campo": "motorista_cpf", ...}]}` | sim | `tests/test_viagens.py::test_rn10_conflito_com_viagem_agendada` |
| **CT-062** | RF02, RN10 | TD (R3) | Motorista CPF `X` tem viagem `EM_TRANSITO` em `D1` | Mesmo CPF `X` na data `D1` | **409**, formato padrão `{"erros": [...]}` (`EM_TRANSITO` é status ativo!) | sim | `tests/test_viagens.py::test_rn10_conflito_com_viagem_em_transito` |
| **CT-063** | RF02, RN10 | TD (R4) | Motorista CPF `X` tem viagem `CANCELADA` em `D1` | Mesmo CPF `X` na data `D1` | **201** (`CANCELADA` não é ativa) | sim | `tests/test_viagens.py::test_rn10_permite_apos_cancelada` |
| **CT-064** | RF02, RN10 | TD (R5) | Motorista CPF `X` tem viagem `ENTREGUE` em `D1` | Mesmo CPF `X` na data `D1` | **201** (`ENTREGUE` não é ativa) | sim | `tests/test_viagens.py::test_rn10_permite_apos_entregue` |
| **CT-065** | RF02, RN10 | TD (R6) | Motorista CPF `X` tem viagem `AGENDADA` em `D1` | Mesmo CPF `X` em data `D2 != D1`; e outro CPF `Y` na data `D1` | **201** em ambos os casos | sim | `tests/test_viagens.py::test_rn10_permite_outra_data_ou_outro_motorista` |
| **CT-066** | RF02, RN10 | TD (R1) | Motorista CPF `X` tem viagem `AGENDADA` em `D1` | Mesmo CPF `X` em `D1`, porém violando RN03 (`origem == destino`) e RN11 (`carga_perigosa=True, motorista_mopp=False`) | **422** (não 409 — RN10 ocorre depois das validações de RN01–RN08 e RN11) | sim | `tests/test_viagens.py::test_rn10_precedencia_validacoes_sobre_conflito` |

---

## Grupo 4 — Teste de Transição de Estados (TE)

**Diagrama e Matriz Completa 4×4 de Transição de Estados (`RN09`):**

```text
[Criação: 201] ──► AGENDADA ──► EM_TRANSITO ──► ENTREGUE (final)
                      │
                      └──────► CANCELADA (final)
```

| Estado atual ＼ Novo status | `AGENDADA` | `EM_TRANSITO` | `ENTREGUE` | `CANCELADA` |
|---|:---:|:---:|:---:|:---:|
| **`AGENDADA`** | **409** (CT-071) | **200** (CT-067) | **409** (CT-071) | **200** (CT-068) |
| **`EM_TRANSITO`** | **409** (CT-072) | **409** (CT-072) | **200** (CT-069) | **409** (CT-070) |
| **`ENTREGUE`** *(final)* | **409** (CT-073) | **409** (CT-073) | **409** (CT-073) | **409** (CT-073) |
| **`CANCELADA`** *(final)* | **409** (CT-074) | **409** (CT-074) | **409** (CT-074) | **409** (CT-074) |

*(Entradas fora da matriz 4×4: status inexistente → **422** em `CT-075`; viagem inexistente → **404** em `CT-076`.)*

| ID | Regra | Técnica | Estado atual | Novo status | Resultado esperado | Automatizado | Nome do teste |
|---|---|---|---|---|---|---|---|
| **CT-067** | RF05, RN09 | TE | `AGENDADA` | `EM_TRANSITO` | **200**, `status="EM_TRANSITO"` | sim | `tests/test_status.py::test_transicoes_validas` |
| **CT-068** | RF05, RN09 | TE | `AGENDADA` | `CANCELADA` | **200**, `status="CANCELADA"` | sim | `tests/test_status.py::test_transicoes_validas` |
| **CT-069** | RF05, RN09 | TE | `EM_TRANSITO` | `ENTREGUE` | **200**, `status="ENTREGUE"` | sim | `tests/test_status.py::test_transicoes_validas` |
| **CT-070** | RF05, RN09 | TE | `EM_TRANSITO` | `CANCELADA` | **409**, formato padrão `{"erros": [...]}` (RN09: só `AGENDADA` pode ser cancelada) | sim | `tests/test_status.py::test_em_transito_para_cancelada_rejeitada` |
| **CT-071** | RF05, RN09 | TE | `AGENDADA` | `AGENDADA`, `ENTREGUE` | **409**, formato padrão `{"erros": [...]}` | sim | `tests/test_status.py::test_transicoes_proibidas_409` |
| **CT-072** | RF05, RN09 | TE | `EM_TRANSITO` | `AGENDADA`, `EM_TRANSITO` | **409**, formato padrão `{"erros": [...]}` | sim | `tests/test_status.py::test_transicoes_proibidas_409` |
| **CT-073** | RF05, RN09 | TE | `ENTREGUE` | `AGENDADA`, `EM_TRANSITO`, `ENTREGUE`, `CANCELADA` | **409**, formato padrão `{"erros": [...]}` (estado final) | sim | `tests/test_status.py::test_transicoes_proibidas_409` |
| **CT-074** | RF05, RN09 | TE | `CANCELADA` | `AGENDADA`, `EM_TRANSITO`, `ENTREGUE`, `CANCELADA` | **409**, formato padrão `{"erros": [...]}` (estado final) | sim | `tests/test_status.py::test_transicoes_proibidas_409` |
| **CT-075** | RF05 | TE | `AGENDADA` | `"FINALIZADA"` (inexistente) | **422**, formato padrão `{"erros": [{"campo": "status", ...}]}` | sim | `tests/test_status.py::test_alterar_status_invalido_422` |
| **CT-076** | RF05, Seção 2 | TE | Viagem inexistente (`id=999`) | `EM_TRANSITO` | **404**, formato padrão `{"erros": [{"campo": ..., "mensagem": ...}]}` | sim | `tests/test_status.py::test_alterar_status_viagem_inexistente_404_formato_padrao` |

---

## Matriz de Rastreabilidade (Requisitos × Casos de Teste)

| Regra / Requisito | Descrição resumida | Casos de teste | Técnicas |
|---|---|---|---|
| **RF01** | Cotar frete (`POST /api/v1/cotacoes`) | CT-001 a CT-015, CT-027 a CT-029, CT-047 a CT-054, CT-077, CT-078 | AVL, PE, TD |
| **RF02** | Agendar viagem (`POST /api/v1/viagens`) | CT-016 a CT-023, CT-030 a CT-039, CT-055 a CT-066, CT-079 a CT-082 | AVL, PE, TD |
| **RF03** | Consultar viagem (`GET /api/v1/viagens/{id}`) | CT-039, CT-040 | PE |
| **RF04** | Listar viagens (`GET /api/v1/viagens`) | CT-024 a CT-026, CT-041 a CT-045, CT-083, CT-084 | AVL, PE |
| **RF05** | Alterar status (`PATCH /api/v1/viagens/{id}/status`) | CT-067 a CT-076 | TE |
| **RF06** | Rotas de apoio (`/health`, `/_teste/reset`) | CT-046 | PE |
| **RN01** | Validação e normalização de placa | CT-030, CT-031, CT-032, CT-044 | PE |
| **RN02** | Validação e normalização de CPF | CT-033, CT-034, CT-035, CT-036 | PE |
| **RN03** | Nome, origem e destino | CT-016, CT-017, CT-018, CT-037 | AVL, PE |
| **RN04** | Tipos de veículo e capacidade | CT-001 a CT-004, CT-027, CT-047 a CT-051 | AVL, PE, TD |
| **RN05** | Distância (1–3.000 km, até 1 decimal) | CT-005 a CT-012, CT-077, CT-078 | AVL |
| **RN06** | Cálculo de frete mínimo e `ROUND_HALF_UP` | CT-006 a CT-010, CT-047 a CT-054, CT-077, CT-082 | AVL, TD |
| **RN07** | Cálculo de pedágio e valor total | CT-013 a CT-015, CT-047 a CT-051, CT-053 | AVL, TD |
| **RN08** | Data de partida (hoje a +90 dias, `America/Recife`) | CT-019 a CT-023, CT-079, CT-080 | AVL |
| **RN09** | Ciclo de vida / máquina de estados | CT-067 a CT-074 | TE |
| **RN10** | Disponibilidade do motorista (409) e precedência | CT-061 a CT-066 | TD |
| **RN11** | Carga perigosa exige `motorista_mopp = true` | CT-055 a CT-060 | TD |
| **Seção 2 / 5** | Convenções, fuso, formato padrão de erro e múltiplos erros | CT-023, CT-028, CT-029, CT-038, CT-040, CT-076, CT-078, CT-079, CT-080 | AVL, PE, TE |
