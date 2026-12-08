# Plano de Implementação — Arquitetura STI Neuro-Simbólico Multiagente (Microserviços)

> **Branch:** `f/nova-arquitetura`
> **Referência Conceitual:** Slides 4–8 (*Arquitetura Conceitual do STI Neuro-Simbólico Multiagente para Verificação de Validade de Argumentos em Lógica Proposicional*)

---

## 1. Overview (O quê e Por quê)

Refatorar o backend monolítico atual (`server/`, Flask) em uma **arquitetura de microserviços orientada a agentes** fiel ao Slide 6, preservando **100% de compatibilidade com o frontend existente (`webapp/`, Agente Interface)** na porta `3001` (zero alterações obrigatórias na UI) e expandindo o núcleo lógico para suportar, além da abordagem **sintática** ($\Sigma \vdash \alpha$), a abordagem **semântica via Consequência Lógica** ($\Sigma \models \alpha$).

### Mapeamento: O que já existe vs. O que será implementado

| Componente (Slide 6) | Estado Atual na Branch | Evolução na Arquitetura de Microserviços |
| :--- | :--- | :--- |
| **Agente Interface** | `webapp/` (Svelte 5 + Nginx, porta `5173`) | **Mantido intacto.** Continua consumindo `http://localhost:3001`. |
| **Mediador (Orquestrador)** | Inexistente (rotas acopladas em `server/src/routes.py`) | **`services/mediator` (porta `3001`)**: API Gateway + 4 funções (Interpretação, Contextualização, Decisão, Coordenação). |
| **Resolvedor** | Sintático em `server/src/controller.py` + `rules/` | **`services/solver` (porta `3002`)**: Resolvedor Sintático ($\Sigma \vdash \alpha$) **+ Novo Resolvedor Semântico** ($\Sigma \models \alpha$: Tabela-Verdade e Refutação Semântica). |
| **Avaliador** | Sintático em `server/src/process_solution.py` | **`services/evaluator` (porta `3003`)**: Avaliador Sintático ($\Sigma \vdash \alpha$) **+ Novo Avaliador Semântico** ($\Sigma \models \alpha$: validação de tabela-verdade, contraexemplos e passos de refutação). |
| **Diagnosticador** | Parcial (análise de experimentos em `gemini_service.py`) | **`services/diagnostician` (porta `3004`)**: Analisa via LLM os **passos não validados pelo Avaliador** (sintáticos e semânticos), classificando causa-raiz pedagógica e concepção errônea (*misconception*). |
| **Explicador** | Inexistente sob demanda para o estudante | **`services/explainer` (porta `3005`)**: Gera via LLM, **sob demanda**, justificativas didáticas passo-a-passo das soluções produzidas pelo Resolvedor (sintático e semântico). |
| **Modelador do Estudante** | Parcial (`storage_service.py`: `users` + `interactions`) | **`services/student-model` (porta `3006`)**: Persistência MongoDB + perfil cognitivo (domínio/mastery por regra e conectivo, erros recorrentes, etapa atual de Polya e estado de sessão/erros). |
| **Agentes Assistentes** | `guide_agent_service.py` (chat de dicas único) | **`services/assistant` (porta `3007`)**: Especializado nas 4 etapas de Polya (**Compreensão, Planejamento, Desenvolvimento, Verificação**). Consome os erros dos Raciocinadores **somente quando o estudante pede ajuda**, dando **apenas dicas, nunca a resposta**. |

---

## 2. Project Type

- **Tipo:** `BACKEND` (Arquitetura distribuída de Microserviços Python + MongoDB + Docker Compose; Frontend `webapp/` já implementado e mantido estável como Agente Interface).

---

## 3. Arquitetura de Microserviços (Alinhada ao Slide 6)

```mermaid
flowchart TB
    Estudante(["Estudante"]) <--> Interface["Agente Interface\nwebapp (Svelte :5173)"]
    Interface <-->|"HTTP/JSON (:3001)\nContratos 100% compatíveis"| Mediador["Agente Mediador (:3001)\n1. Interpretação\n2. Contextualização\n3. Decisão\n4. Coordenação"]

    subgraph Raciocinadores["Agentes Raciocinadores (Microserviços)"]
        Solver["solver-service (:3002)\nSintático (⊢) + Semântico (⊨)"]
        Evaluator["evaluator-service (:3003)\nSintático (⊢) + Semântico (⊨)"]
        Diagnostician["diagnostician-service (:3004)\nDiagnóstico de Erros (LLM)"]
        Explainer["explainer-service (:3005)\nExplicação sob Demanda (LLM)"]
        StudentModel["student-model-service (:3006)\nModelo Cognitivo + Sessão"]
    end

    subgraph Assistentes["Agentes Assistentes (:3007) — Etapas de Polya"]
        Comp["Compreensão"]
        Plan["Planejamento"]
        Dev["Desenvolvimento"]
        Verif["Verificação"]
    end

    Mediador <--> Solver
    Mediador <--> Evaluator
    Mediador <--> Diagnostician
    Mediador <--> Explainer
    Mediador <--> StudentModel
    Mediador <--> Assistentes

    StudentModel <--> Mongo[("MongoDB :27017\nusers, problems, interactions,\nstudent_models, problem_sessions")]
```

### Fluxos Orquestrados pelo Mediador (Slides 7–8)

1. **Submissão de Solução (Sintática `/evaluatejson` ou Semântica `/semantic/evaluate`)**:
   - **Interpretação:** classifica como submissão de avaliação (`syntactic` ou `semantic`).
   - **Contextualização:** recupera estado da sessão e perfil do aluno no `student-model-service`.
   - **Decisão & Coordenação:**
     1. Envia para `evaluator-service` (validação simbólica determinística).
     2. **Se houver erros / passos inválidos:** aciona `diagnostician-service` (LLM) somente sobre os passos reprovados para produzir diagnóstico pedagógico estruturado (causa do erro, regra/conectivo envolvido, tipo de equívoco).
     3. Atualiza `student-model-service` (mastery por regra/conectivo, contador de erros, último diagnóstico e última tentativa salvos na sessão — **sem enviar dicas espontâneas**).
     4. Retorna resposta ao `webapp` mantendo `{"log": [...]}` intacto + metadados adicionais opcionais (`diagnosis`, `session_state`).

2. **Pedido de Ajuda no Chat (`/guide/chat` ou `/assistant/chat`) — Sob Demanda**:
   - **Interpretação:** analisa a mensagem do aluno + histórico + estado da sessão (ex.: *"Não sei como continuar"* sem tentativas → `Compreensão`/`Planejamento`; após erro registrado → `Desenvolvimento`; quase concluído → `Verificação`).
   - **Contextualização:** consulta `student-model-service` (últimos erros do Avaliador + diagnóstico do Diagnosticador + histórico de mastery) e solicita a solução de referência privada ao `solver-service` (nunca exposta ao cliente).
   - **Decisão:** seleciona o Agente Assistente da etapa de Polya adequada (`comprehension`, `planning`, `development` ou `verification`).
   - **Coordenação:** chama `assistant-service` com o contexto completo (incluindo os erros dos agentes raciocinadores), aplica guardrail anti-spoiler (nunca entregar resposta pronta nem dizer "certo/errado"), registra a dica no `student-model-service` e retorna `{reply, mode, provider, model, stage}`.

3. **Pedido de Explicação (`/explain`) — Sob Demanda**:
   - **Interpretação & Contextualização:** recupera problema, modo (`syntactic`/`semantic`) e nível do aluno no `student-model-service`.
   - **Coordenação:** obtém passos do `solver-service` → envia ao `explainer-service` (LLM) para gerar justificativas conceituais claras para cada passo da prova ou da análise semântica.

---

## 4. Detalhamento Técnico do Módulo Semântico ($\Sigma \models \alpha$ — Slide 4)

Reutilizando a mesma AST `Expression` (`shared/logic/expression.py`) e parser (`shared/logic/parser.py`):

1. **Motor Semântico Base (`shared/logic/semantics.py`)**:
   - `extract_atoms(expressions) -> list[str]`: extrai variáveis proposicionais ordenadas da AST.
   - `evaluate_expression(expr, valuation: dict[str, bool]) -> bool`: avalia `¬`, `∧`, `∨`, `→`, `↔`.
   - `extract_subformulas(expr) -> list[Expression]`: gera colunas intermediárias para explicação/tabela-verdade.
2. **Resolvedor Semântico (`services/solver/src/semantic_solver.py`)**:
   - **Método 1 — Tabela-Verdade (`truth_table`)**: gera as $2^n$ interpretações (com limite seguro configurável, ex. $n \le 10$), avalia cada premissa e a conclusão, destaca **linhas críticas** (onde todas as premissas são `V`) e lista **contraexemplos** (linhas críticas onde a conclusão é `F`). Veredito: `is_valid = len(counterexamples) == 0`.
   - **Método 2 — Refutação Semântica / Redução ao Absurdo (`refutation`)**: assume `premissas = V` e `conclusão = F`, propaga valores forçados passo-a-passo com justificativa semântica (ex.: *"$A \to B = F \Rightarrow A = V \text{ e } B = F$"*) com ramificação quando necessário (ex.: disjunção verdadeira), encerrando com **contradição em todos os ramos (Válido)** ou **valoração contraexemplo (Inválido)**.
3. **Avaliador Semântico (`services/evaluator/src/semantic_evaluator.py`)**:
   - **Modo Tabela-Verdade**: valida tabela submetida pelo estudante (completude das $2^n$ linhas, duplicatas, validação célula-a-célula indicando exatamente qual linha e conectivo foi avaliado incorretamente, validação do veredito `valido`/`invalido` e do contraexemplo informado).
   - **Modo Refutação Passo-a-Passo**: valida passos textuais no formato `(N) | v(expr) = V/F | Justificativa | refs` + veredito final, verificando propagação de valores, dependências entre passos e validade da contradição ou do contraexemplo.

---

## 5. Tech Stack

- **Linguagem:** Python 3.12 (mesma base já usada no `server/Dockerfile`).
- **Framework HTTP:** FastAPI + Uvicorn + Pydantic v2 (validação estrita de contratos entre microserviços, suporte `async` nativo no Mediador via `httpx.AsyncClient` e documentação OpenAPI `/docs` automática por agente) — *alternativa: manter Flask se preferir (ver Pergunta #1)*.
- **Comunicação Inter-serviços:** REST/JSON interno na rede Docker (`http://solver:3002`, `http://evaluator:3003`, etc.) com timeouts, correlation ID (`X-Request-Id`) e fallback resiliente.
- **LLM Abstraction (`shared/llm_client.py`)**: provedor configurável via `.env` (Gemini + OpenAI-compatible, reaproveitando o padrão já implementado em `guide_agent_service.py`), com fallback determinístico quando sem API key.
- **Banco de Dados:** MongoDB 7 (`mongo` no `docker-compose.yml`, já existente), acessado exclusivamente pelo `student-model-service` (padrão *Database-per-Service / Data Ownership*).
- **Testes:** `pytest` + `pytest-asyncio` (unitários para motor sintático/semântico e integração para contratos dos microserviços e fluxos do Mediador).

---

## 6. Estrutura de Diretórios Alvo

```text
resolvedor-py/
├── docker-compose.yml                 # Orquestra mongo + 7 microserviços + webapp
├── .env.example                       # Variáveis LLM, MongoDB, portas e URLs internas
├── shared/                            # Pacote Python compartilhado (build context na raiz)
│   ├── __init__.py
│   ├── logic/
│   │   ├── expression.py              # Migrado de server/src/expression.py
│   │   ├── parser.py                  # Migrado de server/src/parser.py
│   │   ├── semantics.py               # NOVO: avaliação de AST, átomos, tabela-verdade
│   │   └── rules/                     # Migrado de server/src/rules/ (17 regras)
│   ├── llm_client.py                  # Cliente unificado Gemini / OpenAI-compatible
│   └── contracts.py                   # Schemas Pydantic compartilhados entre agentes
├── services/
│   ├── mediator/                      # (:3001) API Gateway + Agente Mediador (Slides 7-8)
│   │   ├── Dockerfile
│   │   ├── requirements.txt
│   │   └── app/
│   │       ├── main.py                # Rotas compatíveis com webapp + novas rotas STI
│   │       ├── interpreter.py         # 1. Interpretação de intenções/ações
│   │       ├── context_manager.py     # 2. Contextualização (StudentModel + Sessão)
│   │       ├── decision_engine.py     # 3. Decisão (seleção de agentes/etapa Polya)
│   │       ├── coordinator.py         # 4. Coordenação HTTP assíncrona entre microserviços
│   │       └── clients.py             # Clients httpx para os 6 microserviços internos
│   ├── solver/                        # (:3002) Agente Resolvedor (Sintático + Semântico)
│   │   ├── Dockerfile
│   │   └── app/
│   │       ├── main.py                # POST /solve/syntactic, POST /solve/semantic, GET /health
│   │       ├── syntactic_solver.py    # Migrado de controller.py + filter_steps.py
│   │       └── semantic_solver.py     # NOVO: Tabela-Verdade + Refutação Semântica (⊨)
│   ├── evaluator/                     # (:3003) Agente Avaliador (Sintático + Semântico)
│   │   ├── Dockerfile
│   │   └── app/
│   │       ├── main.py                # POST /evaluate/syntactic, POST /evaluate/semantic, GET /health
│   │       ├── syntactic_evaluator.py # Migrado de process_solution.py + erros estruturados
│   │       └── semantic_evaluator.py  # NOVO: Avaliação de Tabela-Verdade e Refutação (⊨)
│   ├── diagnostician/                 # (:3004) Agente Diagnosticador (LLM)
│   │   ├── Dockerfile
│   │   └── app/
│   │       ├── main.py                # POST /diagnose, GET /health
│   │       └── service.py             # Diagnóstico estruturado de passos reprovados + fallback
│   ├── explainer/                     # (:3005) Agente Explicador (LLM sob demanda)
│   │   ├── Dockerfile
│   │   └── app/
│   │       ├── main.py                # POST /explain, GET /health
│   │       └── service.py             # Explicações didáticas sintáticas e semânticas
│   ├── student-model/                 # (:3006) Modelador do Estudante + Dados MongoDB
│   │   ├── Dockerfile
│   │   └── app/
│   │       ├── main.py                # /student-model/*, /sessions/*, /auth/*, /problems, /interactions, /experiments
│   │       ├── cognitive_model.py     # Mastery por regra/conectivo, etapa Polya, misconceptions
│   │       ├── auth_service.py        # Migrado de server/src/services/auth_service.py
│   │       └── storage_service.py     # Evolução de server/src/services/storage_service.py
│   └── assistant/                     # (:3007) Agentes Assistentes (4 Etapas de Polya)
│       ├── Dockerfile
│       └── app/
│           ├── main.py                # POST /assist/{comprehension|planning|development|verification}
│           ├── base_assistant.py      # Guardrails anti-spoiler + política sem resposta pronta
│           ├── comprehension.py       # Etapa 1: Compreensão do enunciado/premissas/conclusão
│           ├── planning.py            # Etapa 2: Estratégia e escolha de regras/método
│           ├── development.py         # Etapa 3: Apoio passo-a-passo usando erros dos raciocinadores
│           └── verification.py        # Etapa 4: Revisão da prova/tabela e contraexemplos
├── tests/                             # Testes unitários e de integração dos microserviços
└── webapp/                            # Agente Interface (mantido sem alterações obrigatórias)
```

---

## 7. Success Criteria (Critérios de Sucesso)

- [x] `docker compose up --build` sobe `mongo`, os 7 microserviços (`mediator`, `solver`, `evaluator`, `diagnostician`, `explainer`, `student-model`, `assistant`) e `webapp` saudáveis (`GET http://localhost:3001/health` reportando status de todos os serviços).
- [x] **Zero regressão na interface existente (`webapp/`):** login, cadastro, banco de problemas, avaliação sintática (`POST /evaluatejson`), pipelines (`POST /pipeline1`, `POST /pipeline2`), interações e chat de dicas (`POST /guide/chat`) continuam funcionando normalmente via Mediador na porta `3001`.
- [x] **Módulo Semântico completo ($\Sigma \models \alpha$):** `POST /semantic/solve` resolve validade por Tabela-Verdade e Refutação Semântica (identificando contraexemplos em argumentos inválidos) e `POST /semantic/evaluate` avalia soluções semânticas com feedback granular de erros.
- [x] **Fluxo completo Raciocinadores → Modelador → Assistente sob demanda:** ao errar uma submissão, o Avaliador detecta os passos inválidos, o Diagnosticador gera diagnóstico pedagógico e o Modelador armazena o contexto; **somente quando o estudante pergunta no chat**, o Mediador seleciona o Agente Assistente da etapa de Polya certa, que usa esses erros para dar **apenas dicas (nunca a resposta)**.
- [x] **Explicador sob demanda:** `POST /explain` gera justificativas didáticas passo-a-passo para soluções do Resolvedor (sintático e semântico).
- [x] Suíte `pytest` cobrindo motor sintático, motor semântico, diagnóstico/fallback, guardrails anti-spoiler dos assistentes e orquestração do Mediador passando 100%.

---

## 8. Task Breakdown

> Ordem guiada por dependências: Núcleo Compartilhado → Raciocinadores Simbólicos (Sintático + Semântico) → Modelador → Raciocinadores LLM → Assistentes Polya → Mediador → Docker Compose & Testes.

- [x] **Task 1 — Extrair núcleo lógico compartilhado (`shared/`) e motor semântico base**
  - **Agent / Skills:** `@backend-specialist` + `@python-patterns`, `@clean-code`
  - **Dependencies:** Nenhuma
  - **INPUT:** `server/src/expression.py`, `parser.py`, `rules/`, lógica de cliente LLM de `guide_agent_service.py`
  - **OUTPUT:** `shared/logic/` (AST, parser, 17 regras, `semantics.py` com extração de átomos, avaliação booleana e subfórmulas), `shared/contracts.py` (schemas Pydantic) e `shared/llm_client.py`
  - **VERIFY:** `pytest tests/test_shared_semantics.py` valida avaliação de `¬, ∧, ∨, →, ↔`, extração de átomos e preservação do parser existente.

- [x] **Task 2 — Implementar `solver-service` (Resolvedor Sintático $\vdash$ + Semântico $\models$)**
  - **Agent / Skills:** `@backend-specialist` + `@api-patterns`, `@tdd-workflow`
  - **Dependencies:** Task 1
  - **INPUT:** `server/src/controller.py`, `filter_steps.py`, `run_solver.py` + `shared/logic/semantics.py`
  - **OUTPUT:** `services/solver/` com endpoints `POST /solve/syntactic`, `POST /solve/semantic` (modos `truth_table`, `refutation`, `auto`), `GET /health` e `Dockerfile`
  - **VERIFY:** `pytest tests/test_solver_service.py` prova argumentos válidos dos slides (ex.: `{A→B, B→C, C→D, ¬D, A∨E} ⊢ E` e `⊨ E`) e retorna contraexemplo exato para argumentos inválidos (ex.: `{A→B, B} ⊭ A`).

- [x] **Task 3 — Implementar `evaluator-service` (Avaliador Sintático $\vdash$ + Semântico $\models$)**
  - **Agent / Skills:** `@backend-specialist` + `@api-patterns`, `@tdd-workflow`
  - **Dependencies:** Task 1
  - **INPUT:** `server/src/process_solution.py`, `run_evaluator.py` + `shared/logic/semantics.py`
  - **OUTPUT:** `services/evaluator/` com `POST /evaluate/syntactic` (log compatível + lista estruturada de passos inválidos) e `POST /evaluate/semantic` (validação de tabela-verdade célula-a-célula/veredito/contraexemplo e validação de refutação passo-a-passo)
  - **VERIFY:** `pytest tests/test_evaluator_service.py` valida provas corretas, detecta regra inexistente, dependência de passo inválido, erro de célula na tabela-verdade e contraexemplo falso.

- [x] **Task 4 — Implementar `student-model-service` (Modelador do Estudante + MongoDB)**
  - **Agent / Skills:** `@backend-specialist` + `@database-design`, `@api-patterns`
  - **Dependencies:** Task 1
  - **INPUT:** `server/src/services/storage_service.py` e `auth_service.py`
  - **OUTPUT:** `services/student-model/` gerenciando collections existentes (`users`, `problems`, `interactions`, `experimentsnoimpossible`) e novas collections (`student_models` com mastery por regra/conectivo e `misconceptions`; `problem_sessions` com etapa Polya, última tentativa, últimos erros e diagnóstico)
  - **VERIFY:** `pytest tests/test_student_model.py` valida atualização de mastery após acerto/erro/dica, persistência da etapa Polya e recuperação do contexto da última tentativa com erro.

- [x] **Task 5 — Implementar `diagnostician-service` e `explainer-service` (Raciocinadores LLM)**
  - **Agent / Skills:** `@backend-specialist` + `@api-patterns`, `@clean-code`
  - **Dependencies:** Task 1
  - **INPUT:** Padrões estruturados de `server/src/services/gemini_service.py` + `shared/llm_client.py`
  - **OUTPUT:**
    - `services/diagnostician/` (`POST /diagnose`): analisa passos não validados pelo Avaliador (sintático e semântico) retornando classificação do erro, causa pedagógica e sugestões internas para o Assistente (com fallback determinístico sem API key).
    - `services/explainer/` (`POST /explain`): gera justificativas didáticas sob demanda para soluções do Resolvedor (sintático e semântico), adaptadas ao nível do estudante.
  - **VERIFY:** `pytest tests/test_diagnostician_explainer.py` (com LLM mockado e modo fallback) valida schema JSON estruturado e respostas pedagógicas claras.

- [x] **Task 6 — Implementar `assistant-service` (Agentes Assistentes das 4 Etapas de Polya)**
  - **Agent / Skills:** `@backend-specialist` + `@api-patterns`, `@clean-code`
  - **Dependencies:** Task 1
  - **INPUT:** `server/src/services/guide_agent_service.py` (regras anti-spoiler e fallback)
  - **OUTPUT:** `services/assistant/` com 4 agentes especializados (`comprehension.py`, `planning.py`, `development.py`, `verification.py`), consumindo solução de referência privada + erros do Avaliador + diagnóstico do Diagnosticador + perfil do Modelador, garantindo **apenas dicas e nunca a resposta pronta**
  - **VERIFY:** `pytest tests/test_assistant_service.py` valida cada uma das 4 etapas, uso dos erros recebidos dos raciocinadores e bloqueio de vazamento de resposta pronta (guardrail anti-spoiler).

- [x] **Task 7 — Implementar `mediator-service` (Orquestrador Multiagente + API Gateway `:3001`)**
  - **Agent / Skills:** `@backend-specialist` + `@architecture`, `@api-patterns`
  - **Dependencies:** Tasks 2, 3, 4, 5, 6
  - **INPUT:** `server/src/routes.py` + especificações dos Slides 6–8
  - **OUTPUT:** `services/mediator/` com módulos `interpreter.py` (Interpretação), `context_manager.py` (Contextualização), `decision_engine.py` (Decisão) e `coordinator.py` (Coordenação), mantendo 100% das rotas existentes do `webapp` (`/solvejson`, `/evaluatejson`, `/guide/chat`, `/pipeline1`, `/pipeline2`, `/auth/*`, `/problems`, `/interactions`, `/experiments/*`, `/health`) e adicionando `/semantic/solve`, `/semantic/evaluate`, `/explain`, `/student-model/me`, `/mediator/action`
  - **VERIFY:** `pytest tests/test_mediator_flows.py` valida: (a) submissão com erro aciona Avaliador → Diagnosticador → Modelador sem vazar dicas; (b) pergunta no chat aciona Modelador → Resolvedor (privado) → Assistente da etapa Polya correta trazendo dicas baseadas no erro; (c) compatibilidade de payload com `webapp/src/lib/api.ts`.

- [x] **Task 8 — Atualizar Docker Compose, `.env.example`, README e limpeza segura da arquitetura**
  - **Agent / Skills:** `@devops-engineer` / `@backend-specialist` + `@deployment-procedures`
  - **Dependencies:** Task 7
  - **INPUT:** `docker-compose.yml`, `.env.example`, `README.md`
  - **OUTPUT:** `docker-compose.yml` orquestrando `mongo`, os 7 microserviços com `healthcheck` e `depends_on`, e `webapp`; documentação atualizada com diagrama e comandos de uso/teste (decisão sobre manter `server/` como legado temporário ou removê-lo após validação completa)
  - **VERIFY:** `docker compose config` válido + `docker compose up --build -d` + `curl http://localhost:3001/health` retornando `200 OK` com todos os agentes saudáveis.

---

## 9. Phase X: Verificação Final (Checklist Obrigatório Pós-Implementação)

- [x] **Testes Automatizados:** `pytest -v` (26/26 testes unitários e de integração passando).
- [x] **Segurança & Lint:** `.env` excluído no `.dockerignore`, sem secrets hardcoded, solução de referência privada nunca exposta ao cliente.
- [x] **Runtime Docker End-to-End:**
  - `docker compose up --build -d` → 9/9 containers saudáveis.
  - `curl http://localhost:3001/health` → todos os 6 microserviços downstream + MongoDB `ok`.
  - Smoke tests live em `/evaluatejson`, `/guide/chat`, `/semantic/solve`, `/explain` e `http://localhost:5173` (HTTP 200).
- [x] **Compatibilidade:** `webapp/` mantido intacto e compatível com a porta `3001` do Mediador.

## ✅ PHASE X COMPLETE
- Pytest Suite: ✅ Pass (26/26)
- Docker Compose Build & Health: ✅ Pass (9/9 containers healthy)
- Live Smoke Tests (Sintático, Semântico, Diagnóstico, Assistente sob Demanda, Explicador, Webapp): ✅ Pass
- Date: 2026-12-07
