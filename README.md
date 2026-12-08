# TutorIA (`resolvedor-py`) — STI Neuro-Simbólico Multiagente `[IA PPGI 2026.2]`

> **Disciplina:** Inteligência Artificial — PPGI (2026.2)  
> **Equipe:** Daniel, Wallace e Dante

Sistema Tutor Inteligente (**STI**) **Neuro-Simbólico Multiagente** em arquitetura de **microserviços** para auxílio à aprendizagem de **Verificação de Validade de Argumentos em Lógica Proposicional**, suportando tanto a abordagem **Sintática (Dedução Natural: `Σ ⊢ α`)** quanto a abordagem **Semântica (Consequência Lógica: `Σ ⊨ α`)**.

> **Documentação completa para apresentação (diagramas da arquitetura, fluxos detalhados e roteiro de casos de teste):** acesse [`docs/README.md`](./docs/README.md).

---

## Destaques da Arquitetura

- **Roteamento inteligente no Agente Mediador (`:3001`):** a partir de um único campo de resposta na interface (*"Sua Solução Final:"*), o Mediador interpreta automaticamente se o estudante respondeu por **Prova Sintática (`Σ ⊢ α`)** ou por **Consequência Lógica Semântica (`Σ ⊨ α` — Tabela-Verdade, Refutação ou Contraexemplo)**.
- **Núcleo Neuro-Simbólico:** resolução e validação 100% simbólicas e determinísticas (`Resolvedor` e `Avaliador`) combinadas com diagnóstico de erros (`Diagnosticador`), justificativas sob demanda (`Explicador`) e tutoria socrática (`Agentes Assistentes` nas 4 etapas de Polya) via LLM configurável (Gemini ou OpenAI-compatible/Groq, com fallback determinístico).
- **Assistência sob demanda e sem gabarito:** erros e diagnósticos dos agentes raciocinadores são persistidos no **Modelador do Estudante** e utilizados pelos **Agentes Assistentes** apenas quando o estudante pede ajuda no chat — sempre com dicas, nunca entregando a resposta pronta.

---

## Microserviços

| Serviço | Papel no STI | Porta | Acesso / Docs |
| :--- | :--- | :---: | :--- |
| **`webapp`** | **Agente Interface** (Svelte 5 + Nginx) | `5173` | `http://localhost:5173` |
| **`mediator`** | **Agente Mediador** (API Gateway + Interpretação, Contextualização, Decisão e Coordenação) | `3001` | `http://localhost:3001/docs` · `/health` |
| **`solver`** | **Agente Resolvedor** — Sintático (`Σ ⊢ α`) e Semântico (`Σ ⊨ α`: Tabela-Verdade e Refutação) | `3002` | `http://localhost:3002/docs` · `/health` |
| **`evaluator`** | **Agente Avaliador** — Verifica provas sintáticas e análises semânticas (célula a célula, contraexemplos e refutação) | `3003` | `http://localhost:3003/docs` · `/health` |
| **`diagnostician`** | **Agente Diagnosticador** (LLM) — Analisa passos não validados pelo Avaliador | `3004` | `http://localhost:3004/docs` · `/health` |
| **`explainer`** | **Agente Explicador** (LLM) — Justificativas didáticas sob demanda das soluções do Resolvedor | `3005` | `http://localhost:3005/docs` · `/health` |
| **`student-model`** | **Modelador do Estudante** — Perfil cognitivo (*mastery* por regra/conectivo, *misconceptions*, sessão Polya) + MongoDB | `3006` | `http://localhost:3006/docs` · `/health` |
| **`assistant`** | **Agentes Assistentes** — 4 etapas de Polya (*Compreensão, Planejamento, Desenvolvimento, Verificação*) sob demanda | `3007` | `http://localhost:3007/docs` · `/health` |
| **`mongo`** | Banco de dados MongoDB 7 | `27017` | `localhost:27017` |

---

## Como Rodar com Docker (Recomendado)

Com Docker e Docker Compose instalados, na raiz do projeto execute:

```bash
cp .env.example .env
docker compose up --build -d
```

Verifique se todos os agentes estão saudáveis via Agente Mediador:

```bash
curl http://localhost:3001/health
```

Acesse a interface em `http://localhost:5173` ou a documentação interativa da API em `http://localhost:3001/docs`.

Para encerrar os containers:

```bash
docker compose down
```

---

## Principais Endpoints do Agente Mediador (`:3001`)

- `POST /evaluatejson` — Entrada unificada: detecta automaticamente **Sintático (`⊢`)** ou **Semântico (`⊨`)**, aciona Avaliador → Diagnosticador (se houver erro) → Modelador do Estudante
- `POST /guide/chat` (alias `POST /assistant/chat`) — Agentes Assistentes de Polya sob demanda com contexto de erros/diagnóstico dos Raciocinadores (apenas dicas, sem gabarito)
- `POST /solvejson` — Resolvedor Sintático (`Σ ⊢ α`)
- `POST /semantic/solve` — Resolvedor Semântico (`Σ ⊨ α`) via `truth_table`, `refutation` ou `auto`
- `POST /semantic/evaluate` — Avaliador Semântico direto + Diagnosticador + Modelador
- `POST /explain` — Agente Explicador sob demanda (sintático ou semântico)
- `POST /diagnose` — Agente Diagnosticador sobre passos inválidos
- `GET /student-model/me` — Perfil cognitivo do estudante autenticado
- `POST /mediator/action` — Endpoint unificado orientado a eventos/intenção do Mediador
- `POST /pipeline1` / `POST /pipeline2` — Pipelines experimentais (`W → LLM` e `LLM → W`)
- `/auth/*`, `/problems`, `/interactions`, `/experiments/*`

---

## Testes Automatizados

```bash
./venv/bin/pytest -v
```

---

## Documentação Complementar

- **[`docs/README.md`](./docs/README.md)** — Guia completo da arquitetura (diagramas Mermaid de componentes e sequência), papel de cada agente e casos de teste prontos para demonstração nos módulos Sintático e Semântico.

---

**Projeto desenvolvido para a disciplina de Inteligência Artificial — PPGI 2026.2**  
**Alunos:** Daniel, Wallace e Dante
