# Plano de Testes — RotaCerta API (v1.3)

## 1. Objetivo e escopo

Avaliar a qualidade funcional e contratual da **RotaCerta API v1.3** antes da liberação em produção, gerando evidências reproduzíveis de defeitos, uma suíte automatizada confiável em `pytest` e uma recomendação fundamentada de *go / no-go* para o gerente de produto, dentro da janela de **10 horas** (14h00 às 00h00, horário de Brasília).

### 1.1 Dentro do escopo
- **Requisitos funcionais (RF01–RF06):** cotação de frete (`POST /api/v1/cotacoes`), agendamento (`POST /api/v1/viagens`), consulta por ID (`GET /api/v1/viagens/{id}`), listagem com filtros, ordenação e paginação (`GET /api/v1/viagens`), alteração de status (`PATCH /api/v1/viagens/{id}/status`) e rotas de apoio (`/health`, `/api/v1/_teste/reset`).
- **Regras de negócio (RN01–RN11):** normalização e validação de placa e CPF, validação de nome/origem/destino, tabela de veículos e capacidade máxima, limites de distância, cálculo financeiro de frete mínimo (adicional de carga perigosa, desconto de longa distância, arredondamento *half-up*), pedágio e valor total, janela de agendamento de 90 dias no fuso `America/Recife`, máquina de estados, disponibilidade do motorista e obrigatoriedade de curso MOPP.
- **Convenções de contrato (Seções 2 e 5):** prefixo `/api/v1`, JSON UTF-8, formato monetário (`"0.00"`), datas ISO 8601 e formato padrão de erro `{"erros": [{"campo": ..., "mensagem": ...}]}` em respostas 404, 409 e 422.
- **Revisão de testes gerados por IA (T6):** auditoria crítica de `revisao_ia/test_gerado_por_ia.py`.
- **Integração contínua (T7):** pipeline no GitHub Actions executando a suíte com relatório de cobertura do pacote `app`.

### 1.2 Fora do escopo (e por quê)
- **Correção de código em `app/` e alteração de `revisao_ia/`:** expressamente proibidas por `REGRAS.md` (seção 4).
- **Testes de carga, estresse e escalabilidade:** os dados ficam apenas em memória, sem banco de dados nem infraestrutura de produção; dentro das 10 horas, o maior risco reside na precisão financeira, regulatória e de regras de negócio.
- **Testes de autenticação, autorização e segurança de rede:** não há mecanismos de autenticação ou perfis previstos na especificação da v1.3.
- **Testes de interface gráfica (UI):** o sistema é exclusivamente uma API REST.

---

## 2. Análise de riscos e priorização

A priorização dos testes orienta-se pelo risco ao negócio (impacto financeiro, regulatório, operacional e contratual × probabilidade de falha em cálculos, fronteiras e transições).

| ID | Risco | Probabilidade | Impacto | Prioridade | Como será tratado |
|---|---|---|---|---|---|
| **R01** | **Erro no cálculo financeiro** (adicional de 20% sobre distância, desconto de 10% a partir de 1.000 km, arredondamento `HALF_UP`, número de eixos no pedágio) gerando cobrança incorreta | Alta | Crítico | **P0 (Máxima)** | Oráculos calculados independentemente em `Decimal` (`ROUND_HALF_UP`) a partir da especificação; tabela de decisão combinando carga perigosa × longa distância × todos os veículos; testes de fronteira (`999.9`, `1000`, `1000.1`) e empate `.005`. |
| **R02** | **Violação regulatória de carga perigosa** (permitir agendamento de carga perigosa sem motorista MOPP, inclusive quando `motorista_mopp` é omitido) | Média | Crítico | **P0 (Máxima)** | Tabela de decisão explícita para `(carga_perigosa × motorista_mopp)` incluindo ausência do campo (padrão `false`). |
| **R03** | **Corrupção do ciclo de vida da viagem** (aceitar transições proibidas como cancelar viagem `EM_TRANSITO`, ou retornar erro 500 em status inexistente) | Média | Alto | **P0 (Máxima)** | Matriz completa de transição de estados (todas as 16 combinações 4×4 + status inexistente + viagem inexistente). |
| **R04** | **Conflito de agenda de motorista** (permitir duas viagens ativas no mesmo dia ignorando `EM_TRANSITO`, ou bloquear quando a anterior está `CANCELADA`/`ENTREGUE`) | Média | Alto | **P1 (Alta)** | Testes combinando todos os status anteriores (`AGENDADA`, `EM_TRANSITO`, `ENTREGUE`, `CANCELADA`), mesma data vs datas diferentes, CPF com/sem pontuação e precedência de 422 sobre 409. |
| **R05** | **Falhas em limites de capacidade, distância (incluindo entradas numéricas extremas) e janela de 90 dias + fuso `America/Recife`** (*off-by-one* em `<=` vs `<`, overflow de precisão decimal, uso de data UTC no fim do dia no Brasil) | Alta | Alto | **P1 (Alta)** | Análise de valor-limite em todos os extremos (`0`, `1`, `max`, `max+1`, números com >28 dígitos) e simulação de relógio via `app.relogio.agora_utc()` nos instantes críticos `01:30 UTC` (22h30 em Recife) e `03:00 UTC` (00h00 em Recife). |
| **R06** | **Validação e normalização incorretas de placa e CPF** (minúsculas, hífen, DV cujo cálculo resulta em `10 → 0`, CPFs com 11 dígitos iguais) | Média | Médio | **P1 (Alta)** | Partições de equivalência cobrindo placa antiga/Mercosul, caixa baixa, espaços, CPFs válidos com DV `0` (resto 10), DV inválido e dígitos repetidos. |
| **R07** | **Quebra de contrato na listagem e em respostas de erro HTTP** (`total_paginas` truncado, filtro de `placa` não normalizado, 404 fora do formato `{"erros": [...]}`) | Média | Médio | **P2 (Média)** | Testes de contrato para 404/409/422, ordenação com desempate por `id`, paginação exata e não exata (`total % tamanho != 0`) e filtro por placa em formatos variados. |
| **R08** | **Testes automatizados frágeis ou com falsos positivos** (como os presentes em `revisao_ia/`) | Média | Médio | **P2 (Média)** | Revisão rigorosa (T6), fixture isolada por teste, oráculos baseados na especificação e convenção `xfail_strict = true` citando `DEF-NN`. |

---

## 3. Abordagem de testes

### 3.1 Níveis e tipos de teste
- **Testes de API / Integração (nível principal):** executados em processo com `fastapi.testclient.TestClient`, exercitando roteamento, modelos Pydantic, validações, regras de negócio, cálculo financeiro e repositório em memória sem depender de servidor externo.
- **Testes funcionais (caixa-preta orientada à especificação):** oráculos calculados exclusivamente a partir de `docs/ESPECIFICACAO.md`.
- **Testes de contrato:** verificação de códigos HTTP, estrutura de respostas de sucesso e formato padrão `{"erros": [{"campo": ..., "mensagem": ...}]}` em 404, 409 e 422.
- **Testes de regressão / defeitos (`xfail`):** cada defeito inequívoco reproduzido é coberto por testes marcados com `@pytest.mark.xfail(reason="DEF-NN: ...")`. Com `xfail_strict = true` em `pytest.ini`, a suíte passa verde na v1.3 e acusa `XPASS` automaticamente assim que cada defeito for corrigido.
- **Revisão estática (T6):** análise crítica teste a teste do arquivo `revisao_ia/test_gerado_por_ia.py`.

### 3.2 Técnicas de projeto de casos de teste
1. **Partição de Equivalência (PE):** tipos de veículo, formatos de placa, formatos de CPF, textos (nome, origem, destino), filtros de listagem e tipos de entrada inválidos.
2. **Análise de Valor-Limite (AVL):** `peso_carga_kg` (`0`, `1`, `carga_max`, `carga_max+1`), `distancia_km` (`0.9`, `1`, `999.9`, `1000`, `3000`, `3000.1`), `pracas_pedagio` (`-1`, `0`, `50`, `51`), `motorista_nome` (`0`, `1`, `100`, `101` caracteres), `data_partida` (`hoje-1`, `hoje`, `hoje+90`, `hoje+91`), `pagina` (`0`, `1`) e `tamanho` (`0`, `1`, `50`, `51`).
3. **Tabela de Decisão (TD):** regras compostas de frete (`carga_perigosa` × `distancia >= 1000`), exigência de MOPP (`carga_perigosa` × `motorista_mopp` ∈ `{True, False, omitido}`) e disponibilidade do motorista (RN10 × status anterior × data).
4. **Teste de Transição de Estados (TE):** todas as transições válidas e inválidas da máquina de estados `AGENDADA`, `EM_TRANSITO`, `ENTREGUE` e `CANCELADA` (RN09).

### 3.3 Testes exploratórios × automatizados
- **Automatizados (`pytest`):** 100% dos casos planejados para RF01–RF06 e RN01–RN11, assegurando execução rápida e repetível localmente e no CI.
- **Sessões exploratórias dirigidas (*charters* de ~45 min no total):** realizadas sobre a API para investigar hipóteses além do caminho feliz e retroalimentar a suíte automatizada e os relatórios de defeitos (T5):
  1. **Charter E1 — Precisão numérica, ponto flutuante e entradas extremas (`RF01`, `RN05`, `RN06`):** investigação de empates `.005` com representação inexata em `float` (`1000.3 km` → `3312.9449999999997`) vs. representação binária exata (`1007.5 km` → `3335.625 = 26685/8`) e números com mais de 28 dígitos (`10**29` / `1e30`), revelando **DEF-03** e o erro HTTP 500 **DEF-18** (`decimal.InvalidOperation` em `quantize`).
  2. **Charter E2 — Virada de dia entre `America/Recife` (UTC-3) e `UTC` (`Seção 2`, `RN08`):** simulação de agendamentos antes (`01:30 UTC` = `22:30` Recife) e logo após (`03:00 UTC` = `00:00` Recife) a meia-noite local, bem como nos extremos `+90` e `+91` dias, revelando **DEF-10** e **DEF-11**.
  3. **Charter E3 — Contratos de erro HTTP e robustez de parâmetros REST (`Seção 2`, `RF03`–`RF05`):** sondagem de status fora do enum em `GET` vs. `PATCH`, IDs inexistentes, paginação com `total_itens < tamanho` e combinações de filtros `status` + `placa`, revelando **DEF-14** (HTTP 500 `KeyError`), **DEF-15**, **DEF-16** e **DEF-17**.

---

## 4. Ambiente e dados de teste

- **Ambiente local:** Windows, Python 3.12, ambiente virtual `.venv` com dependências fixadas em `requirements.txt` (`fastapi==0.115.6`, `pydantic==2.10.4`, `pytest==8.3.4`, `pytest-cov==6.0.0`, `httpx==0.28.1`, `tzdata==2024.2`).
- **Ambiente de CI:** GitHub Actions (`ubuntu-latest`, Python 3.12), instalando `requirements.txt` e executando `pytest --cov=app --cov-report=term-missing`.
- **Isolamento:** a fixture `client` em `tests/conftest.py` executa `repositorio.limpar()` antes e depois de cada teste, garantindo independência total de ordem.
- **Determinismo temporal:** todo teste sensível a data/hora substitui `app.relogio.agora_utc` via `monkeypatch` para instantes fixos em UTC, eliminando dependência do relógio da máquina.
- **Dados de teste:** exclusivamente fictícios (placas sintéticas e CPFs gerados matematicamente segundo o algoritmo da Receita Federal, sem uso de dados pessoais reais, respeitando `REGRAS.md`, seção 8).

---

## 5. Critérios de entrada, saída e suspensão

### Critérios de entrada
- Especificação (`docs/ESPECIFICACAO.md`) lida integralmente e ambiguidades documentadas em `entrega/01_analise_especificacao.md`.
- Ambiente virtual configurado e testes iniciais (`tests/test_exemplo.py`) executando com 3/3 passando.
- Repositório privado criado com o commit inicial do pacote original intacto.

### Critérios de saída
- 100% dos requisitos (RF01–RF06) e regras de negócio (RN01–RN11) cobertos na matriz de rastreabilidade e na suíte automatizada.
- Comando `pytest` na raiz finalizando com código de saída `0` (zero `FAILED` e zero `ERROR`; apenas `PASSED` e `XFAILED` vinculados a `DEF-NN`).
- Cobertura de código do pacote `app` ≥ 90%.
- Todos os defeitos reportados em `entrega/04_defeitos.md` reproduzidos com evidência objetiva e teste automatizado correspondente.
- Pipeline `.github/workflows/testes.yml` funcional no GitHub Actions e estrutura final conferida conforme `INSTRUCOES.md`, seção 6.3.

### Critérios de suspensão e retomada
- **Suspensão:** indisponibilidade do GitHub próximo ao prazo (acionar envio alternativo via `git bundle`) ou lacuna na especificação sem definição clara (suspender abertura de defeito para evitar falso positivo e registrar premissa em T1).
- **Retomada:** após restabelecimento do serviço ou registro explícito da premissa em `entrega/01_analise_especificacao.md`.

---

## 6. Cronograma (dentro das 10 horas) e métricas de acompanhamento

| Janela (BRT) | Atividade | Entregável |
|---|---|---|
| 14h00 – 15h30 | Leitura das regras/spec, setup do ambiente, repo privado e commit inicial | Ambiente + commit base |
| 15h30 – 17h30 | T1 (Análise da especificação) e T2 (Plano de testes) | `01_analise_especificacao.md`, `02_plano_de_testes.md` |
| 17h30 – 18h45 | T3 (Projeto de casos de teste e matriz de rastreabilidade) | `03_casos_de_teste.md` |
| 18h45 – 20h45 | T4 (Automação da suíte completa em `tests/` + conferência de cobertura) | `tests/test_*.py` |
| 20h45 – 21h45 | T5 (Reprodução com evidências e relatórios de defeitos) | `04_defeitos.md` |
| 21h45 – 22h25 | T6 (Revisão dos testes gerados por IA) | `05_revisao_testes_ia.md` |
| 22h25 – 22h55 | T7 (GitHub Actions + atualização do `README.md`) | `.github/workflows/testes.yml`, `README.md` |
| 22h55 – 23h30 | T8 (Relatório final + declaração de uso de IA) e revisão cruzada | `06_relatorio_final.md`, `07_uso_de_ia.md` |
| 23h30 – 00h00 | Conferência final, `pytest`, tag `entrega-final`, push e formulário | Tag + formulário enviado |

### Métricas de acompanhamento
- **Cobertura de requisitos:** % de regras (RF01–RF06 e RN01–RN11) com casos projetados e automatizados (meta: 100%).
- **Cobertura de código:** % de instruções de `app/` cobertas por `pytest-cov` (meta: ≥ 90%).
- **Saúde da suíte:** total de testes executados, `PASSED`, `XFAILED` (todos com `DEF-NN`), `FAILED` (meta: 0) e `XPASS` (meta: 0 na v1.3).
- **Perfil de defeitos:** total de defeitos reais confirmados classificados por severidade (Crítica, Alta, Média, Baixa) e por regra violada.
