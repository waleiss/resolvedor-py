# resolvedor-py (TutorIA) — STI Neuro-Simbólico Multiagente

Arquitetura de microserviços do **Sistema Tutor Inteligente (STI) Neuro-Simbólico Multiagente para Verificação de Validade de Argumentos em Lógica Proposicional**, com suporte à abordagem **Sintática (Dedução Natural: $\Sigma \vdash \alpha$)** e **Semântica (Consequência Lógica: $\Sigma \models \alpha$)**.

---

## Arquitetura de Microserviços

| Serviço | Papel no STI | Porta | Swagger / Health |
| :--- | :--- | :---: | :--- |
| **`webapp`** | **Agente Interface** (Svelte 5 + Nginx) | `5173` | `http://localhost:5173` |
| **`mediator`** | **Agente Mediador** (API Gateway + Interpretação, Contextualização, Decisão e Coordenação) | `3001` | `http://localhost:3001/docs` · `/health` |
| **`solver`** | **Agente Resolvedor** — Sintático ($\Sigma \vdash \alpha$) e Semântico ($\Sigma \models \alpha$: Tabela-Verdade e Refutação) | `3002` | `http://localhost:3002/docs` · `/health` |
| **`evaluator`** | **Agente Avaliador** — Verifica provas sintáticas e análises semânticas (célula a célula, contraexemplos e refutação) | `3003` | `http://localhost:3003/docs` · `/health` |
| **`diagnostician`** | **Agente Diagnosticador** (LLM) — Analisa passos não validados pelo Avaliador | `3004` | `http://localhost:3004/docs` · `/health` |
| **`explainer`** | **Agente Explicador** (LLM) — Justificativas didáticas sob demanda das soluções do Resolvedor | `3005` | `http://localhost:3005/docs` · `/health` |
| **`student-model`** | **Modelador do Estudante** — Perfil cognitivo (mastery por regra/conectivo, misconceptions, sessão Polya) + MongoDB | `3006` | `http://localhost:3006/docs` · `/health` |
| **`assistant`** | **Agentes Assistentes** — 4 etapas de Polya (*Compreensão, Planejamento, Desenvolvimento, Verificação*) sob demanda, sempre apenas dicas | `3007` | `http://localhost:3007/docs` · `/health` |
| **`mongo`** | Persistência MongoDB 7 | `27017` | `localhost:27017` |

---

## Como Rodar com Docker (Recomendado)

Com Docker e Docker Compose instalados, na raiz do projeto rode:

```bash
cp .env.example .env
docker compose up --build
```

Para verificar a saúde de todos os microserviços via Agente Mediador:

```bash
curl http://localhost:3001/health
```

Para encerrar os containers:

```bash
docker compose down
```

---

## Principais Endpoints do Agente Mediador (`:3001`)

### Compatíveis com o Frontend (`webapp/`)
- `POST /solvejson` — Resolvedor sintático ($\Sigma \vdash \alpha$)
- `POST /evaluatejson` — Avaliador sintático → Diagnosticador (se erro) → Modelador do Estudante
- `POST /guide/chat` (alias `POST /assistant/chat`) — Assistentes de Polya sob demanda com contexto de erros dos Raciocinadores (apenas dicas, nunca a resposta)
- `POST /pipeline1` / `POST /pipeline2` — Pipelines experimentais (`W → LLM` e `LLM → W`)
- `/auth/*`, `/problems`, `/interactions`, `/experiments/*`

### Novos Endpoints da Arquitetura Neuro-Simbólica Completa
- `POST /semantic/solve` — Resolvedor semântico ($\Sigma \models \alpha$) via `truth_table`, `refutation` ou `auto`
- `POST /semantic/evaluate` — Avaliador semântico + Diagnosticador (se erro) + Modelador do Estudante
- `POST /explain` — Agente Explicador sob demanda (sintático ou semântico)
- `POST /diagnose` — Agente Diagnosticador sobre passos inválidos
- `GET /student-model/me` — Perfil cognitivo do estudante autenticado
- `POST /mediator/action` — Ponto de entrada unificado orientado a eventos do Mediador

---

## Testes Automatizados

Com o ambiente virtual Python ativo (ou usando `./venv/bin/pytest`):

```bash
./venv/bin/pytest -v
```
