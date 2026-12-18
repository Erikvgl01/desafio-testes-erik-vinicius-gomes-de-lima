# RotaCerta API — Especificação de Requisitos (v1.3)

> Sistema fictício, criado exclusivamente para este processo seletivo. Valores, tarifas e regras não correspondem a normas reais.

## 1. Visão geral

A RotaCerta é uma API REST usada por transportadoras para:

1. **cotar** o frete mínimo e o pedágio de uma viagem de carga rodoviária;
2. **agendar** viagens, vinculando veículo, motorista, carga, origem, destino e data;
3. **acompanhar** as viagens por meio de status.

Os dados ficam em memória: reiniciar o servidor apaga tudo.

## 2. Convenções gerais

| Item | Regra |
|---|---|
| Prefixo | Todas as rotas de negócio começam com `/api/v1`. |
| Formato | Requisições e respostas em JSON (UTF-8). |
| Valores monetários | Strings com exatamente duas casas decimais e ponto como separador, por exemplo `"1234.50"`. |
| Datas | Formato ISO 8601 (`AAAA-MM-DD`). |
| Fuso horário de referência | `America/Recife`. "Hoje" é a data corrente nesse fuso. |
| Formato padrão de erro | Toda resposta 404, 409 ou 422 tem o corpo `{"erros": [{"campo": "<nome>", "mensagem": "<texto>"}]}`. |

## 3. Requisitos funcionais

### RF01 — Cotar frete
`POST /api/v1/cotacoes`

| Campo | Tipo | Obrigatório | Observação |
|---|---|---|---|
| `tipo_veiculo` | string | sim | ver RN04 |
| `distancia_km` | número | sim | ver RN05 |
| `peso_carga_kg` | inteiro | sim | ver RN04 |
| `carga_perigosa` | booleano | não (padrão `false`) | ver RN06 |
| `pracas_pedagio` | inteiro | não (padrão `0`) | entre 0 e 50 |

Resposta **200**: `tipo_veiculo`, `distancia_km`, `carga_perigosa`, `pracas_pedagio`, `frete_minimo`, `pedagio`, `valor_total`.
A cotação **não** cria viagem nem altera dados.

### RF02 — Agendar viagem
`POST /api/v1/viagens`

Aceita todos os campos de RF01 e também:

| Campo | Tipo | Obrigatório | Observação |
|---|---|---|---|
| `placa` | string | sim | ver RN01 |
| `motorista_nome` | string | sim | 1 a 100 caracteres, desconsiderando espaços nas pontas |
| `motorista_cpf` | string | sim | ver RN02 |
| `motorista_mopp` | booleano | não (padrão `false`) | indica curso MOPP (Movimentação Operacional de Produtos Perigosos) |
| `origem` | string | sim | não vazia |
| `destino` | string | sim | não vazia e diferente da origem, sem distinguir maiúsculas de minúsculas |
| `data_partida` | data | sim | ver RN08 |

Resposta **201** com a viagem criada: todos os campos recebidos (placa e CPF normalizados), mais `id` (inteiro sequencial), `status` = `AGENDADA`, `frete_minimo`, `pedagio`, `valor_total` e `criada_em`.
Os valores financeiros são calculados no momento do agendamento, pelas mesmas regras da cotação.

### RF03 — Consultar viagem
`GET /api/v1/viagens/{id}` → **200** com a viagem, ou **404** se não existir.

### RF04 — Listar viagens
`GET /api/v1/viagens`

| Parâmetro | Padrão | Regra |
|---|---|---|
| `status` | — | filtra por status; valor fora dos status existentes → 422 |
| `placa` | — | filtra por placa; a placa informada é normalizada como em RN01 |
| `pagina` | 1 | inteiro ≥ 1 |
| `tamanho` | 10 | inteiro entre 1 e 50 |

Resposta **200**:
```json
{"itens": [...], "pagina": 1, "tamanho": 10, "total_itens": 23, "total_paginas": 3}
```
- Ordenação: `data_partida` crescente; em caso de empate, `id` crescente.
- `total_paginas` é o número de páginas necessárias para exibir todos os itens filtrados (0 quando não há itens).

### RF05 — Alterar status
`PATCH /api/v1/viagens/{id}/status` com corpo `{"status": "<NOVO_STATUS>"}`

- **200** com a viagem atualizada quando a transição é permitida (RN09);
- **409** quando a transição não é permitida;
- **404** quando a viagem não existe;
- **422** quando o status informado não existe.

### RF06 — Rotas de apoio
- `GET /health` → `{"status": "ok", "versao": "..."}`.
- `POST /api/v1/_teste/reset` → **204**; apaga todas as viagens. Existe só para apoiar testes.

## 4. Regras de negócio

**RN01 — Placa.** São aceitos o formato antigo (`AAA9999`) e o formato Mercosul (`AAA9A99`), onde `A` é letra e `9` é dígito. Antes de validar, o sistema remove espaços nas pontas, converte as letras para maiúsculas e remove o hífen. O formato antigo pode ser informado com hífen (`ABC-1234`). A placa é armazenada normalizada (`ABC1234`).

**RN02 — CPF do motorista.** Aceito com ou sem pontuação e armazenado só com os 11 dígitos. Deve ter dígitos verificadores válidos, conforme o algoritmo da Receita Federal. CPFs com os 11 dígitos iguais (por exemplo, `111.111.111-11`) são inválidos.

**RN03 — Nome, origem e destino.** Conforme as tabelas de RF02.

**RN04 — Tipos de veículo e capacidade.** O peso da carga deve ser maior que zero e menor ou igual à carga máxima do tipo.

| Tipo | Eixos | Carga máxima (kg) | Custo por km (R$) | Carga e descarga (R$) |
|---|---|---|---|---|
| VUC | 2 | 3.000 | 2,10 | 80,00 |
| TOCO | 2 | 6.000 | 2,80 | 120,00 |
| TRUCK | 3 | 14.000 | 3,50 | 180,00 |
| CARRETA | 5 | 33.000 | 4,90 | 260,00 |
| BITREM | 7 | 45.000 | 6,20 | 340,00 |

**RN05 — Distância.** Entre 1 e 3.000 km, inclusive, com no máximo uma casa decimal.

**RN06 — Frete mínimo.**
1. Componente de distância = custo por km × distância.
2. Carga perigosa: acréscimo de 20% sobre o componente de distância.
3. Frete = componente de distância + carga e descarga.
4. Viagens a partir de 1.000 km recebem desconto de 10% sobre o frete.
5. O frete mínimo é arredondado para duas casas decimais, com arredondamento "meio para cima" (0,005 → 0,01). Os cálculos intermediários não são arredondados.

**RN07 — Pedágio e total.**
- Pedágio = R$ 7,40 × número de eixos do veículo × número de praças, arredondado como em RN06.
- Valor total = frete mínimo + pedágio.

**RN08 — Data de partida.** Não pode ser anterior a hoje (ver seção 2) e deve estar a no máximo 90 dias de hoje, inclusive.

**RN09 — Ciclo de vida da viagem.**

```
AGENDADA ──► EM_TRANSITO ──► ENTREGUE
    │
    └──────► CANCELADA
```
- Só viagens `AGENDADA` podem ser canceladas.
- `ENTREGUE` e `CANCELADA` são estados finais.
- Qualquer outra transição, inclusive para o mesmo status, é rejeitada com 409.

**RN10 — Disponibilidade do motorista.** Um motorista (identificado pelo CPF) não pode ter mais de uma viagem **ativa** (`AGENDADA` ou `EM_TRANSITO`) com a mesma data de partida. Uma tentativa de agendamento que viole essa regra recebe **409**. Essa verificação ocorre depois das validações de RN01 a RN08 e RN11.

**RN11 — Carga perigosa.** Viagens com `carga_perigosa = true` exigem motorista com `motorista_mopp = true`; caso contrário, **422**.

## 5. Validação

- Qualquer violação de RN01 a RN08 ou RN11 gera **422** no formato padrão de erro, com uma entrada por campo inválido.
- Campos obrigatórios ausentes ou com tipo incompatível também geram **422**.

## 6. Observações técnicas

- Para facilitar testes que dependem de data e hora, toda leitura do instante atual passa pela função `app.relogio.agora_utc()`.
- O código-fonte do sistema está em `app/`.
