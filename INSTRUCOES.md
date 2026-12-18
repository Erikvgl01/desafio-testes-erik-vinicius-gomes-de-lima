# Instruções — Desafio de Engenharia de Testes

## 1. Contexto

Você acabou de entrar no time de qualidade da **RotaCerta**, uma API que calcula fretes e agenda viagens de carga (veja `docs/ESPECIFICACAO.md`). A versão **1.3** está prestes a ir para produção, e o time de desenvolvimento afirma que "está tudo funcionando". Sua missão é avaliar a qualidade dessa versão e entregar ao time evidências, testes e recomendações.

O sistema contém defeitos. Não sabemos quantos.

## 2. Preparação do ambiente (cerca de 15 min)

Requisitos: Python 3.11 ou superior, Git e uma conta no GitHub.

```bash
# 1. Descompacte o pacote e entre na pasta
cd desafio-engenheiro-testes

# 2. Crie e ative um ambiente virtual
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate

# 3. Instale as dependências
pip install -r requirements.txt

# 4. Confira se tudo funciona (3 testes devem passar)
pytest

# 5. (Opcional) Suba a API para testes manuais
uvicorn app.main:app --reload
# Documentação interativa: http://127.0.0.1:8000/docs
```

Depois, crie o seu repositório privado (seção 6.1) e faça o primeiro commit com o pacote original, **antes de qualquer alteração**.

## 3. Estrutura do pacote

```
desafio-engenheiro-testes/
├── REGRAS.md                 regras do desafio
├── INSTRUCOES.md             este arquivo
├── docs/ESPECIFICACAO.md     requisitos do sistema (a fonte da verdade)
├── docs/templates/           modelos opcionais para os documentos da entrega
├── app/                      código do sistema sob teste (NÃO ALTERAR)
├── tests/                    suíte automatizada (comece por aqui)
├── revisao_ia/               testes gerados por IA para a tarefa T6 (NÃO ALTERAR)
├── entrega/                  seus documentos vão aqui
├── requirements.txt
└── pytest.ini
```

## 4. Tarefas

As tarefas podem ser feitas em qualquer ordem. O tempo sugerido é apenas uma referência. A especificação é a fonte da verdade: quando o sistema e a especificação divergirem, o comportamento esperado é o da especificação.

### T1 — Análise da especificação (10 pts · cerca de 1h)
**Arquivo:** `entrega/01_analise_especificacao.md`

- Identifique **ambiguidades, lacunas e inconsistências** da especificação.
- Para cada uma, escreva a pergunta que você faria ao time e a **premissa** que adotou para continuar.
- Indique quais testes dependem de cada premissa.

### T2 — Estratégia e plano de testes (10 pts · cerca de 1h)
**Arquivo:** `entrega/02_plano_de_testes.md`

Inclua pelo menos: escopo (o que entra e o que fica fora), **análise de riscos** com a priorização decorrente, níveis e tipos de teste, técnicas que você vai usar, ambiente, dados de teste, critérios de entrada e saída e como medir o progresso. Seja realista para 10 horas.

### T3 — Projeto de casos de teste (15 pts · cerca de 1h30)
**Arquivo:** `entrega/03_casos_de_teste.md` (ou `.csv`)

- Projete os casos aplicando técnicas explícitas: **partição de equivalência, análise de valor-limite, tabela de decisão e teste de transição de estados**. Indique a técnica usada em cada grupo de casos.
- Cada caso deve ter: identificador, regra coberta (RF/RN), pré-condições, entrada, **resultado esperado calculado a partir da especificação** e se foi automatizado (com o nome do teste).
- Inclua uma **matriz de rastreabilidade** simples entre as regras (RF01–RF06, RN01–RN11) e os casos.

### T4 — Automação (25 pts · cerca de 3h)
**Pasta:** `tests/`

- Escreva testes automatizados com `pytest`, usando o `TestClient` do FastAPI (como em `tests/test_exemplo.py`). **A suíte principal deve executar com o comando `pytest` na raiz do repositório, sem servidor rodando.**
- Os testes devem verificar o comportamento **especificado**, não o comportamento atual do sistema.
- **Convenção obrigatória para defeitos:** um teste que falha porque encontrou um defeito deve ser marcado com `xfail`, citando o identificador do seu relatório de defeito:
  ```python
  @pytest.mark.xfail(reason="DEF-03: peso no limite da capacidade é rejeitado")
  def test_peso_igual_a_carga_maxima_e_aceito(client):
      ...
  ```
  O `pytest.ini` já define `xfail_strict = true`. Assim, a suíte fica verde na versão atual e acusa quando o defeito for corrigido.
- Testes **sem** `xfail` devem passar na versão atual.
- Testes que dependem de data e hora não podem depender do dia em que forem executados. Veja `app/relogio.py`.
- Você pode usar outras ferramentas (Postman, k6, Schemathesis etc.) em pastas separadas, como complemento. Elas não substituem a suíte principal.

> **Como a suíte é avaliada:** a banca executa sua suíte contra a versão atual do sistema e contra uma versão corrigida. Nas regras que o sistema já cumpre, um bom teste passa nas duas versões. Um teste marcado com `xfail` deve falhar na versão atual e passar na corrigida. Testes que falham na versão corrigida sem estar marcados indicam expectativas erradas.

### T5 — Relatórios de defeitos (20 pts · cerca de 1h30)
**Arquivo:** `entrega/04_defeitos.md` (ou um arquivo por defeito em `entrega/defeitos/`)

Para cada defeito: identificador (`DEF-01`, `DEF-02`…), título objetivo, regra violada, **passos para reproduzir** (por exemplo, requisição com `curl` ou trecho de teste), resultado esperado, resultado obtido, **severidade e prioridade justificadas**, evidência e o teste automatizado que o detecta, se houver. Se identificar a causa provável no código, informe o arquivo e a linha, mas isso é opcional. Use o modelo em `docs/templates/RELATORIO_DEFEITO.md`.

Relate apenas o que você reproduziu. Relatos que não se confirmam reduzem a nota.

### T6 — Revisão de testes gerados por IA (10 pts · cerca de 45 min)
**Arquivo:** `entrega/05_revisao_testes_ia.md`

O arquivo `revisao_ia/test_gerado_por_ia.py` foi gerado por um assistente de IA e incorporado sem revisão. Ele passa ao ser executado. Faça uma revisão de código, como faria em um pull request: para **cada teste**, diga se você o aceitaria, mudaria ou removeria, e por quê. Aponte os problemas de **oráculo, isolamento, determinismo e asserções**, e proponha como cada teste deveria ficar. Não altere o arquivo original; coloque suas versões corrigidas em `tests/` se quiser que contem na T4.

### T7 — Integração contínua (5 pts · cerca de 30 min)
**Arquivo:** `.github/workflows/testes.yml`

Crie uma pipeline do GitHub Actions que, a cada push, instale as dependências, execute a suíte com relatório de cobertura do pacote `app` e publique os resultados (log, artefato ou resumo). No `README.md` da raiz, explique como rodar a suíte localmente.

### T8 — Relatório final e uso de IA (5 pts · cerca de 30 min)
**Arquivos:** `entrega/06_relatorio_final.md` e `entrega/07_uso_de_ia.md`

- **Relatório final**, de no máximo duas páginas e escrito para o gerente do produto: resumo do que foi testado, principais riscos, defeitos por severidade, cobertura alcançada, o que ficou sem teste e sua **recomendação sobre a liberação da versão 1.3**, com justificativa.
- **Uso de IA**: veja REGRAS.md, seção 3.

## 5. Critérios de avaliação

| Tarefa | Pontos | O que mais pesa |
|---|---|---|
| T1 Análise da especificação | 10 | Lacunas reais encontradas; premissas claras e coerentes |
| T2 Plano de testes | 10 | Priorização por risco; plano viável e específico para este sistema |
| T3 Casos de teste | 15 | Técnicas bem aplicadas; resultados esperados corretos; rastreabilidade |
| T4 Automação | 25 | Defeitos detectados; ausência de falsos positivos; qualidade e independência dos testes; cobertura |
| T5 Defeitos | 20 | Quantidade e relevância dos defeitos reais; reprodutibilidade; severidade bem justificada |
| T6 Revisão de testes de IA | 10 | Problemas identificados; qualidade das correções propostas |
| T7 Integração contínua | 5 | Pipeline funcional; instruções reproduzíveis |
| T8 Relatório final e uso de IA | 5 | Clareza para o gestor; recomendação fundamentada; uso crítico e transparente de IA |
| **Total** | **100** | |

Também contam: clareza da escrita, organização do repositório e **histórico de commits** que mostre o processo de trabalho.

## 6. Entrega

### 6.1 Repositório (no início do desafio)

1. Crie um repositório **privado** no GitHub chamado `desafio-testes-<seu-nome-sobrenome>` (exemplo: `desafio-testes-maria-silva`).
2. Adicione **[USUÁRIO(S) GITHUB DA BANCA]** como colaborador(es), com permissão de leitura, em *Settings → Collaborators*.
3. Faça o primeiro commit com o pacote original, sem alterações, e o push.

### 6.2 Durante o desafio

- Faça commits **pequenos e frequentes**, com mensagens descritivas. Recomendamos pelo menos um push a cada 2 horas.
- Não reescreva o histórico (nada de `git push --force` nem squash).
- Não versione o ambiente virtual (`.venv/`) nem arquivos de cache. O pacote já inclui um `.gitignore`.

### 6.3 Ao final (até o horário de término)

1. Confira se a estrutura final do repositório é esta:
   ```
   README.md                              como executar a suíte (T7)
   .github/workflows/testes.yml           pipeline (T7)
   tests/                                 suíte automatizada (T4)
   entrega/01_analise_especificacao.md    (T1)
   entrega/02_plano_de_testes.md          (T2)
   entrega/03_casos_de_teste.md|.csv      (T3)
   entrega/04_defeitos.md                 ou entrega/defeitos/DEF-NN.md (T5)
   entrega/05_revisao_testes_ia.md        (T6)
   entrega/06_relatorio_final.md          (T8)
   entrega/07_uso_de_ia.md                (T8)
   ```
   O conteúdo de `app/` e `revisao_ia/` deve continuar igual ao original.
2. Rode `pytest` uma última vez na raiz e confira se ele termina **sem falhas e sem erros**, aceitando apenas `xfailed`.
3. Crie a tag de entrega e faça o push:
   ```bash
   git tag entrega-final
   git push origin main --tags
   ```
4. Preencha o formulário **[LINK DO FORMULÁRIO DE ENTREGA]** com: nome completo, e-mail, URL do repositório e o **hash completo do commit** da tag (`git rev-parse entrega-final`). O formulário fica aberto até **15 minutos após o horário de término**, mas o commit precisa ter sido enviado (push) até o horário de término.

**Envio alternativo** (só se o GitHub estiver indisponível): gere o arquivo com
```bash
git bundle create desafio-testes-<seu-nome>.bundle --all
```
e envie-o até o horário de término para **[E-MAIL DA BANCA]**, com o assunto `Entrega desafio testes – <seu nome>`. Informe no corpo do e-mail o hash do último commit.

**Vale como entrega o commit informado no formulário.** Commits posteriores a ele são ignorados.

## 7. Dicas

- Leia a especificação inteira antes de abrir o código.
- Calcule os resultados esperados a partir da especificação, à mão ou em planilha, e não a partir da resposta do sistema.
- Prefira profundidade nos riscos mais altos a uma cobertura rasa de tudo.
- Se usar IA para gerar testes, aplique a eles o mesmo rigor que vai aplicar na tarefa T6.

Boa sorte!
