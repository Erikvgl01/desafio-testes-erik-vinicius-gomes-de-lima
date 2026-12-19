# Declaração de Uso de IA

Em conformidade com a seção 3 de `REGRAS.md`, registro abaixo de forma transparente todas as ferramentas de IA utilizadas durante o desafio, em quais tarefas foram aplicadas, exemplos dos principais pedidos feitos e o que foi conferido, corrigido ou descartado manualmente.

| Ferramenta (e modelo) | Tarefas em que usei | Como usei |
|---|---|---|
| **Antigravity (Google Gemini / Claude)** | Preparação inicial, T1 a T8 e revisão crítica final | Apoio na leitura estruturada da especificação e do código, organização e redação dos documentos em `entrega/`, escrita da suíte parametrizada em `pytest` (`tests/`), geração dos comandos de reprodução (`curl`), criação do workflow do GitHub Actions (`.github/workflows/testes.yml`) e auditoria crítica cruzada de toda a entrega. |

---

## Principais pedidos (prompts)

1. *"Quero que você leia e entenda todo o desafio que a gente vai fazer [com as instruções e prazos do e-mail]."* — para levantar visão geral das regras, tarefas, prazos e estrutura do pacote antes de iniciar.
2. *"Podemos começar pela T1 (análise da especificação), fazendo uma tarefa por vez para eu revisar e aprovar antes de commitar."* — para conduzir a execução de forma controlada e revisável etapa por etapa.
3. *"Prossiga para a T2 (plano de testes) / T3 (casos de teste) / T4 (automação em pytest)."* — solicitando a elaboração dos entregáveis seguindo os templates de `docs/templates/` e as regras de `INSTRUCOES.md`.
4. *"Como que eu posso rodar esses testes localmente no meu computador para verificar se está realmente funcionando?"* — para executar pessoalmente a suíte em `pytest` e conferir o resultado e a cobertura antes de aprovar os commits.
5. *"Esses 17 defeitos detectados já estavam definidos para falhar?"* — para validar o entendimento técnico sobre a convenção de `xfail` (`xfail_strict = true`), a avaliação em duas versões (atual vs. corrigida) e a diferença entre bugs reais em `app/` e ambiguidades da especificação.
6. *"Prossiga para T5 (relatórios de defeitos), T6 (revisão de `revisao_ia/test_gerado_por_ia.py`), T7 (CI + `README.md`) e T8 (relatório final + uso de IA)."* — mantendo revisão de cada entrega antes de avançar.
7. *"Quero que você faça uma verificação geral de tudo o que fiz analisando com o que foi pedido no desafio, me retorne um feedback e aplique as melhorias."* — para auditar criticamente a própria entrega e corrigir pontos sutis de reprodutibilidade, precisão técnica e rastreabilidade.

---

## O que conferi, corrigi ou descartei

- **Controle de escopo e reversão de ações não autorizadas:** logo após a preparação inicial, o assistente se adiantou e criou/commitou arquivos de T1 e T2 antes da minha autorização. Solicitei o desfazimento imediato (`git reset --hard origin/main`), voltando o repositório exatamente ao commit inicial do pacote original, e estabeleci revisão obrigatória tarefa a tarefa.
- **Correção da causa raiz técnica de `DEF-03` (imprecisão binária de `float` vs. *half-to-even*):** a primeira redação atribuía `3312.945 → 3312.94` (em `TRUCK`, `1000.3 km`) apenas à regra *half-to-even* de `round()`. Na revisão técnica, conferimos a representação IEEE-754 e constatamos que `(3.5 * 1000.3 + 180.0) * 0.9` gera `3312.9449999999997` (perda de precisão binária antes do empate). Para cobrir os **dois** mecanismos de falha de forma independente, acrescentamos também um caso de fração diádica exata em binário (`TRUCK`, `1007.5 km` → `3335.625 = 26685/8`), onde `round()` falha puramente por *half-to-even* (`3335.62` em vez de `3335.63`).
- **Correção de reprodutibilidade temporal nos comandos `curl` (`04_defeitos.md`):** os exemplos iniciais de `curl` para `POST /api/v1/viagens` usavam `"data_partida": "2026-06-20"` fixa (herdada do relógio simulado nos testes), o que retornaria `422` por data no passado ao ser colado contra um servidor `uvicorn` rodando na data real, além de depender de repositório limpo para obter `id=1`. Corrigimos todos os blocos para executar `POST /api/v1/_teste/reset` e calcular `DATA_PARTIDA` dinamicamente (`hoje + 5 dias`), documentando explicitamente a origem das evidências coletadas via `TestClient`.
- **Reforço de asserções fracas e cobertura de contrato (`tests/test_viagens.py`):** substituímos a checagem superficial `criada_em.year == 2026` pela verificação exata do instante do relógio (`datetime.fromisoformat(viagem["criada_em"]) == DATA_HORA_PADRAO_UTC`, válida independentemente do offset UTC ou Recife) e adicionamos a conferência explícita das 18 chaves da resposta `201`.
- **Descoberta de erro HTTP 500 adicional em exploração de fronteira (`DEF-18`):** ao testar entradas numéricas extremas além de `3000.1 km` (`10**29` / `1e30`), identificamos um `decimal.InvalidOperation` não tratado em `d.quantize(Decimal("0.1"))` (`app/regras.py:29`), que derruba a requisição com HTTP 500 em vez de 422, incorporando-o como `DEF-18` (severidade Baixa) e `CT-078`.
- **Separação rigorosa entre ambiguidades e defeitos reais (`AMB-01`–`AMB-17`):** documentamos explicitamente premissas implícitas identificadas na revisão (como `strip()` na persistência de `motorista_nome`/`origem`/`destino` em `AMB-14`, domínio de `pracas_pedagio` em `AMB-15`, independência entre mudança de status e `data_partida` em `AMB-16` e formato de `versao` em `/health` em `AMB-17`), garantindo zero falsos positivos.
- **Ajuste de asserção em paginação (`CT-026`) e exceção 500 no `TestClient` (`DEF-14`/`DEF-18`):** isolamos a asserção de `total_paginas` no teste `xfail` de `DEF-17` para não contaminar `test_listar_limites_validos_paginacao`, e usamos `TestClient(app, raise_server_exceptions=False)` nos testes de `DEF-14` e `DEF-18` para capturar `HTTP 500` como resposta HTTP em vez de exceção Python no cliente.
- **Ajuste no resumo do GitHub Actions (T7) e integridade de arquivos protegidos:** ampliamos o resumo em `$GITHUB_STEP_SUMMARY` para `tail -n 80` (evitando truncar a tabela de cobertura com 35 linhas de `XFAIL`) e conferimos via `git diff` que `app/` e `revisao_ia/` permaneceram 100% intactos.

---

## Reflexão: onde a IA ajudou e onde atrapalhou

- **Onde ajudou:** acelerou o levantamento sistemático de fronteiras e combinações matemáticas (como localizar frações exatas e inexatas em IEEE-754 para `ROUND_HALF_UP` e gerar CPFs fictícios válidos com DV resto `10 → 0`), deu velocidade na escrita de testes parametrizados, tabelas de decisão e matrizes de rastreabilidade, e serviu como revisora crítica para apontar fragilidades na própria entrega.
- **Onde exigiu cuidado / atrapalhou:**
  1. Sem controle explícito de etapa, o agente tende a se adiantar — foi essencial frear ações não solicitadas e revisar cada entregável incrementalmente.
  2. A IA pode produzir asserções superficiais (`year == 2026`), comandos `curl` acoplados à data simulada de `conftest.py` ou explicações de causa raiz simplificadas ("half-even" onde havia também erro binário de `float`). A conferência independente contra a especificação, contra o interpretador Python e contra uma cópia corrigida de referência foi decisiva para garantir rigor técnico.
