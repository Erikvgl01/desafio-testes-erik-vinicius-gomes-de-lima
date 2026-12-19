# Relatório Final de Testes — RotaCerta API (v1.3)

**Para:** Gerente de Produto · **Data:** 18/12/2026 · **Autor:** Erik Vinicius Gomes de Lima

---

## 1. Resumo executivo

A avaliação de qualidade da **RotaCerta API v1.3** cobriu 100% dos requisitos funcionais (`RF01`–`RF06`) e das regras de negócio (`RN01`–`RN11`), atingindo **99% de cobertura de código** com **144 execuções automatizadas**. Foram confirmados e reproduzidos **17 defeitos reais**, sendo **5 críticos** (erros diretos de cálculo financeiro, quebra regulatória de carga perigosa sem MOPP e cancelamento indevido de carga em trânsito) e **6 altos** (bloqueio de carga máxima, rejeição de CPFs válidos, falha diária de fuso horário, dupla alocação de motorista, erro HTTP 500 e paginação quebrada). **Recomendação: NÃO LIBERAR a versão 1.3 para produção no estado atual (*NO-GO*).**

---

## 2. O que foi testado e como

- **Análise de requisitos (`01_analise_especificacao.md`):** revisão integral de `docs/ESPECIFICACAO.md`, registrando **13 lacunas e ambiguidades (`AMB-01`–`AMB-13`)** com perguntas ao time e premissas explícitas.
- **Planejamento baseado em risco (`02_plano_de_testes.md`):** priorização em 8 frentes de risco (`R01`–`R08`), concentrando esforço em impacto financeiro, conformidade regulatória (MOPP), ciclo de vida e fronteiras críticas.
- **Projeto e automação (`03_casos_de_teste.md` e `tests/`):** **76 casos de teste (`CT-001`–`CT-076`)** desenhados com Partição de Equivalência, Análise de Valor-Limite, Tabela de Decisão e Transição de Estados, automatizados em **144 execuções `pytest`** em processo (`TestClient`), isoladas e determinísticas (relógio controlado via `app.relogio.agora_utc()`). Todos os oráculos foram calculados independentemente pela especificação.
- **Auditoria de testes de IA e CI (`05_revisao_testes_ia.md`, `.github/workflows/testes.yml`):** revisão crítica de `revisao_ia/test_gerado_por_ia.py` (reprovado para merge por gerar "verde enganoso" e consagrar bugs reais) e pipeline de CI no GitHub Actions executando `pytest` com relatório de cobertura a cada push.

---

## 3. Defeitos encontrados por severidade

| Severidade | Quantidade | IDs | Principais impactos ao negócio |
|---|---:|---|---|
| **Crítica** | 5 | `DEF-01`, `DEF-02`, `DEF-04`, `DEF-06`, `DEF-12` | Cobrança incorreta em carga perigosa (+20% sobre frete total), ausência de desconto de 10% em 1.000 km, pedágio de `BITREM` cobrando 6 eixos em vez de 7, agendamento de carga perigosa sem MOPP quando campo é omitido e cancelamento aceito para viagem já `EM_TRANSITO`. |
| **Alta** | 6 | `DEF-05`, `DEF-08`, `DEF-10`, `DEF-13`, `DEF-14`, `DEF-17` | Rejeição de peso exatamente igual à carga máxima em todos os 5 veículos; rejeição de ~17% dos CPFs válidos (DV resto 10→0); bloqueio diário de agendamentos para "hoje" entre 21h00 e 23h59 BRT por uso de UTC; dupla alocação de motorista já `EM_TRANSITO`; erro HTTP 500 (`KeyError`) em status inválido; `total_paginas` truncado (`0` páginas para até 9 itens). |
| **Média** | 6 | `DEF-03`, `DEF-07`, `DEF-09`, `DEF-11`, `DEF-15`, `DEF-16` | Diferença de R\$ 0,01 em arredondamentos `.005` (`float`/`round` em vez de `ROUND_HALF_UP`); rejeição de placa em minúsculas; aceitação de CPF com 11 dígitos iguais; rejeição de agendamento exatamente a +90 dias; respostas 404 fora do formato `{"erros": [...]}`; filtro `placa` na listagem sem normalização. |
| **Baixa** | 0 | — | — |
| **Total** | **17** | `DEF-01`–`DEF-17` | Todos reproduzidos em `entrega/04_defeitos.md` e cobertos por testes `xfail` na suíte. |

---

## 4. Cobertura alcançada e o que ficou sem teste

- **Requisitos e regras:** **100%** das rotas (`RF01`–`RF06`) e regras de negócio (`RN01`–`RN11`) cobertos na matriz de rastreabilidade e na suíte automatizada (`112 passed, 32 xfailed` em v1.3, código de saída `0`).
- **Cobertura de código (`pytest-cov` sobre `app`):** **99%** (221 de 222 instruções — 100% em `calculo.py`, `config.py`, `main.py`, `modelos.py`, `regras.py`, `repositorio.py` e `validacoes.py`; apenas 1 linha em `relogio.py` não executada por substituição determinística do relógio nos testes).
- **Fora do escopo (não testado nesta fase):**
  - Testes de carga, estresse e concorrência sob múltiplas requisições simultâneas (armazenamento é apenas em memória na v1.3).
  - Segurança, autenticação e controle de acesso (não especificados na v1.3).
  - Comportamentos não definidos pela especificação (`AMB-01`–`AMB-13`), como tamanho máximo de `origem`/`destino`, hífen em placa Mercosul e precedência entre 404 e 422 simultâneos.

---

## 5. Riscos remanescentes

1. **Risco financeiro e jurídico imediato:** subir a v1.3 como está expõe a RotaCerta a superfaturamento/subfaturamento recorrente (`DEF-01`, `DEF-02`, `DEF-03`, `DEF-04`) e a passivo regulatório no transporte de cargas perigosas sem motorista habilitado (`DEF-06`).
2. **Risco operacional contínuo:** indisponibilidade diária de 3 horas para agendamentos do mesmo dia (`DEF-10`), motoristas bloqueados com CPF válido (`DEF-08`), caminhões com carga plena bloqueados (`DEF-05`) e dupla alocação de motoristas (`DEF-13`).
3. **Risco de integração e especificação:** clientes consumidores da API quebrarão em erros 404 (`DEF-15`), erros 500 (`DEF-14`) e paginação (`DEF-17`); além disso, as 13 lacunas em `01_analise_especificacao.md` podem gerar interpretações divergentes entre backend e clientes caso não sejam formalizadas.

---

## 6. Recomendação sobre a liberação

**Recomendação: NÃO LIBERAR (*NO-GO*) a versão 1.3 para produção.**

### Critérios objetivos para revisão da decisão (*GO* para v1.3.1 / RC2)
1. **Obrigatório antes de produção (bloqueadores — 11 defeitos):** corrigir todos os **5 defeitos críticos** (`DEF-01`, `DEF-02`, `DEF-04`, `DEF-06`, `DEF-12`) e os **6 defeitos altos** (`DEF-05`, `DEF-08`, `DEF-10`, `DEF-13`, `DEF-14`, `DEF-17`).
2. **Altamente recomendado no mesmo ciclo (6 defeitos médios):** corrigir `DEF-03`, `DEF-07`, `DEF-09`, `DEF-11`, `DEF-15` e `DEF-16` — todos têm correções pontuais de baixo esforço (em sua maioria de 1 a 5 linhas de código, conforme causa provável mapeada em `04_defeitos.md`).
3. **Verificação automatizada pós-correção:** rodar `pytest` na pipeline de CI após cada correção — como `xfail_strict = true`, cada defeito corrigido acusará `XPASS`, sinalizando a remoção da marcação `xfail` até a suíte alcançar **144 passed, 0 xfailed, 0 failed**.
4. **Alinhamento de produto:** responder às perguntas `AMB-01`–`AMB-13` em `01_analise_especificacao.md` para fechar as lacunas contratuais da especificação.
