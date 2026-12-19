# Declaração de Uso de IA

Em conformidade com a seção 3 de `REGRAS.md`, registro abaixo de forma transparente todas as ferramentas de IA utilizadas durante o desafio, em quais tarefas foram aplicadas, exemplos dos principais pedidos feitos e o que foi conferido, corrigido ou descartado manualmente.

| Ferramenta (e modelo) | Tarefas em que usei | Como usei |
|---|---|---|
| **Antigravity (Google Gemini)** | Preparação inicial e T1 a T8 | Apoio na leitura estruturada da especificação e do código, organização e redação dos documentos em `entrega/`, escrita da suíte parametrizada em `pytest` (`tests/`), geração dos comandos de reprodução (`curl`) e criação do workflow do GitHub Actions (`.github/workflows/testes.yml`). |

---

## Principais pedidos (prompts)

1. *"Quero que você leia e entenda todo o desafio que a gente vai fazer [com as instruções e prazos do e-mail]."* — para levantar visão geral das regras, tarefas, prazos e estrutura do pacote antes de iniciar.
2. *"Podemos começar pela T1 (análise da especificação), fazendo uma tarefa por vez para eu revisar e aprovar antes de commitar."* — para conduzir a execução de forma controlada e revisável etapa por etapa.
3. *"Prossiga para a T2 (plano de testes) / T3 (casos de teste) / T4 (automação em pytest)."* — solicitando a elaboração dos entregáveis seguindo os templates de `docs/templates/` e as regras de `INSTRUCOES.md`.
4. *"Como que eu posso rodar esses testes localmente no meu computador para verificar se está realmente funcionando?"* — para executar pessoalmente a suíte em `pytest` e conferir o resultado e a cobertura antes de aprovar os commits.
5. *"Esses 17 defeitos detectados já estavam definidos para falhar?"* — para validar o entendimento técnico sobre a convenção de `xfail` (`xfail_strict = true`), a avaliação em duas versões (atual vs corrigida) e a diferença entre bugs reais em `app/` e ambiguidades da especificação.
6. *"Prossiga para T5 (relatórios de defeitos), T6 (revisão de `revisao_ia/test_gerado_por_ia.py`), T7 (CI + `README.md`) e T8 (relatório final + uso de IA)."* — mantendo revisão de cada entrega antes de avançar.

---

## O que conferi, corrigi ou descartei

- **Controle de escopo e reversão de ações não autorizadas:** logo após a preparação inicial, o assistente se adiantou e criou/commitou arquivos de T1 e T2 antes da minha autorização. Solicitei o desfazimento imediato (`git reset --hard origin/main`), voltando o repositório exatamente ao commit inicial do pacote original, e estabeleci revisão obrigatória tarefa a tarefa.
- **Cálculo independente dos oráculos financeiros (T3/T4/T5):** para não repetir o erro ilustrado na T6 (copiar o valor bugado da API), os resultados esperados de frete mínimo, adicional de carga perigosa, desconto de 10% a partir de 1.000 km, pedágio do `BITREM` (7 eixos) e arredondamento `ROUND_HALF_UP` (`TRUCK`, `1000.3 km` → `3312.95` vs `3312.94`) foram conferidos independentemente com `Decimal` a partir de `docs/ESPECIFICACAO.md`.
- **Separação rigorosa entre ambiguidades e defeitos reais:** revisei todas as 13 ambiguidades (`AMB-01`–`AMB-13`) para garantir que nenhuma delas fosse reportada como defeito ou marcada como `xfail`, evitando falsos positivos quando a banca executar a suíte contra a versão corrigida.
- **Ajuste de asserção em teste de paginação (`CT-026`):** no teste `test_listar_limites_validos_paginacao` com `tamanho=50` e 1 item, removemos a asserção de `total_paginas == 1` desse teste não-`xfail` (pois falharia na v1.3 por causa de `DEF-17`), isolando a validação de `total_paginas` no teste dedicado marcado com `xfail` (`test_listar_paginacao_total_paginas_teto`).
- **Tratamento de exceção 500 em `TestClient` (`DEF-14`):** ajustamos `test_alterar_status_invalido_422` para usar `TestClient(app, raise_server_exceptions=False)`, garantindo que a evidência mostre explicitamente `HTTP 500` contra o `422` esperado em vez de apenas propagar `KeyError` no cliente.
- **Execução local independente e conferência de evidências:** rodei a suíte pessoalmente na minha máquina (`.\.venv\Scripts\pytest -v` e `--cov=app`), confirmando `112 passed, 32 xfailed`, 0 falhas e 99% de cobertura, além de reproduzir o comportamento isolado de `revisao_ia/test_gerado_por_ia.py` (`FAILED: assert 0 == 1` em `test_listar_viagens_retorna_a_viagem_criada`).
- **Ajuste no resumo do GitHub Actions (T7):** ampliamos o recorte de log no `$GITHUB_STEP_SUMMARY` de `tail -n 35` para `tail -n 60` para evitar truncar a tabela de cobertura de `app` quando há 32 linhas de `XFAIL` no resumo final.
- **Integridade de arquivos protegidos:** conferi com `git diff` que `app/` e `revisao_ia/` permaneceram 100% intactos em relação ao pacote original.

---

## Reflexão: onde a IA ajudou e onde atrapalhou

- **Onde ajudou:** acelerou muito o levantamento sistemático de casos de fronteira e combinações (como localizar exatamente um caso de empate `.005` para `ROUND_HALF_UP` isolado de outros bugs e gerar CPFs fictícios válidos com DV resto `10 → 0`), deu velocidade na escrita de testes parametrizados e manteve consistência de IDs (`AMB-NN`, `CT-NNN`, `DEF-NN`) entre todos os documentos e a suíte.
- **Onde exigiu cuidado / atrapalhou:**
  1. Sem controle explícito de etapa, o agente tende a se adiantar e executar passos que ainda não foram solicitados — foi preciso frear, reverter e impor revisões incrementais.
  2. Como a própria tarefa T6 deixa evidente, código de teste gerado por IA sem supervisão crítica pode facilmente parecer "correto" (passar verde) enquanto consagra bugs reais ou testa de forma superficial. A revisão de cada oráculo contra a especificação e a execução local foram indispensáveis para garantir confiança na entrega.
