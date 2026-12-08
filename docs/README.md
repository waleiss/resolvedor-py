# TutorIA — STI Neuro-Simbólico Multiagente para Lógica Proposicional

**Arquitetura Conceitual e Implementação em Microserviços do Sistema Tutor Inteligente (STI) Neuro-Simbólico Multiagente para Verificação de Validade de Argumentos em Lógica Proposicional.**

O sistema acompanha estudantes na aprendizagem de Lógica Proposicional via **Resolução de Problemas**, suportando tanto a abordagem **Sintática (Dedução Natural: `Σ ⊢ α`)** quanto a abordagem **Semântica (Consequência Lógica: `Σ ⊨ α`)**, combinando rigor formal (**motores simbólicos**) com adaptabilidade pedagógica (**agentes baseados em LLM**).

---

## 1. Visão Geral do Projeto

Dado um argumento lógico composto por um conjunto de **premissas (`Σ`)** e uma **conclusão (`α`)**, o estudante pode demonstrar ou verificar sua validade de duas maneiras diretamente no mesmo campo **"Sua Solução Final:"**:

1. **Via Sintática — Prova por Dedução Natural (`Σ ⊢ α`):** aplicando formalmente as 17 regras de inferência e equivalência da lógica proposicional passo a passo.
2. **Via Semântica — Consequência Lógica (`Σ ⊨ α`):** verificando todas as interpretações (Tabela-Verdade e busca de contraexemplos) ou conduzindo uma **Refutação Semântica (Redução ao Absurdo)** assumindo premissas verdadeiras e conclusão falsa.

### Princípio Pedagógico Central (Neuro-Simbólico)
- **Decisão lógica 100% simbólica e determinística:** quem prova (`Resolvedor`) e quem corrige (`Avaliador`) nunca alucina — ambos usam motores formais sobre a árvore sintática (`AST`) das fórmulas.
- **Diagnóstico, explicação e mediação pedagógica via LLM:** quando o estudante erra, o `Diagnosticador` interpreta a causa-raiz conceitual dos passos rejeitados pelo `Avaliador`, e o `Modelador do Estudante` registra o perfil cognitivo e os erros na sessão.
- **Assistência sob demanda e sem gabarito:** o sistema **não interrompe** o estudante com dicas automáticas. Somente quando o aluno abre o chat e pede ajuda, os **Agentes Assistentes** (organizados nas 4 etapas de Polya) consultam os erros/diagnósticos salvos e oferecem **apenas dicas socráticas — nunca a resposta pronta**.

---

## 2. Arquitetura Multiagente em Microserviços

A aplicação implementa a arquitetura conceitual em **9 containers Docker** (7 microserviços Python/FastAPI + 1 Frontend Svelte/Nginx + 1 banco MongoDB 7), onde cada agente conceitual corresponde a um serviço independente com sua própria API REST, documentação OpenAPI (`/docs`) e `/health`.

```mermaid
flowchart TB
    Estudante(["Estudante"]) <--> Interface["Agente Interface - webapp (:5173)\nSvelte 5 + Nginx"]
    Interface <-->|"HTTP/JSON (:3001)\nInput unico: Sintatico ou Semantico"| Mediador["Agente Mediador (:3001)\n1. Interpretacao\n2. Contextualizacao\n3. Decisao\n4. Coordenacao"]

    subgraph Raciocinadores["Agentes Raciocinadores (Microservicos)"]
        Solver["Resolvedor (:3002)\nSintatico (⊢) + Semantico (⊨)"]
        Evaluator["Avaliador (:3003)\nSintatico (⊢) + Semantico (⊨)"]
        Diagnostician["Diagnosticador (:3004)\nAnalise de erros via LLM"]
        Explainer["Explicador (:3005)\nJustificativas sob demanda via LLM"]
        StudentModel["Modelador do Estudante (:3006)\nMastery + Misconceptions + Sessao"]
    end

    subgraph Assistentes["Agentes Assistentes (:3007) — Etapas de Polya"]
        Comp["Compreensao"]
        Plan["Planejamento"]
        Dev["Desenvolvimento"]
        Verif["Verificacao"]
    end

    Mediador <--> Solver
    Mediador <--> Evaluator
    Mediador <--> Diagnostician
    Mediador <--> Explainer
    Mediador <--> StudentModel
    Mediador <--> Assistentes

    StudentModel <--> Mongo[("MongoDB 7 (:27017)\nusers, problems, interactions,\nstudent_models, problem_sessions")]
```

---

## 3. Papel de Cada Componente na Arquitetura

### 3.1 Agente Interface (`webapp/`, porta `5173`)
Interface web em Svelte 5 + TailwindCSS onde o estudante seleciona ou cria problemas lógicos, digita sua resolução no campo único **"Sua Solução Final:"**, acompanha métricas/histórico e conversa com o **Agente Guia (Chat)** quando precisar de ajuda.

### 3.2 Agente Mediador (`services/mediator/`, porta `3001`)
É o **orquestrador central** e **API Gateway** do STI. Ele não apenas encaminha requisições — implementa as quatro responsabilidades da mediação pedagógica:

| Responsabilidade | Módulo | O que faz na prática |
| :--- | :--- | :--- |
| **1. Interpretação** | `submission_parser.py` e `interpreter.py` | Interpreta automaticamente se a solução digitada em *"Sua Solução Final:"* é **Sintática (`⊢`)** ou **Semântica (`⊨`: Tabela-Verdade, Refutação ou Contraexemplo)**. No chat, desambigua a intenção pedagógica da mensagem usando o histórico (ex.: *"Não sei como continuar"* significa `Planejamento` no início, mas `Desenvolvimento` após um erro). |
| **2. Contextualização** | `context_manager.py` | Recupera no **Modelador do Estudante** o perfil cognitivo, o modo ativo da sessão (`syntactic` ou `semantic`), tentativas anteriores, erros do Avaliador e o último diagnóstico. |
| **3. Decisão** | `decision_engine.py` | Seleciona o conjunto exato de agentes a acionar e qual etapa de Polya o Assistente deve assumir. |
| **4. Coordenação** | `coordinator.py` | Orquestra chamadas HTTP assíncronas (`httpx`) entre os microserviços, combina resultados e preserva compatibilidade com o frontend. |

### 3.3 Agentes Raciocinadores

| Microserviço | Porta | Tipo | Responsabilidade |
| :--- | :---: | :---: | :--- |
| **Resolvedor** (`services/solver`) | `3002` | Simbólico | **Sintático (`Σ ⊢ α`):** motor de encadeamento para frente com 17 regras de inferência/equivalência e filtragem de passos relevantes. **Semântico (`Σ ⊨ α`):** gerador completo de **Tabela-Verdade** (linhas críticas e contraexemplos) e **Refutação Semântica (Redução ao Absurdo)** passo a passo com detecção de contradição/ramificação. |
| **Avaliador** (`services/evaluator`) | `3003` | Simbólico | **Sintático (`Σ ⊢ α`):** verifica formato, sintaxe, referências, dependência de passos inválidos, validade de cada regra e alcance da conclusão. **Semântico (`Σ ⊨ α`):** valida tabelas-verdade (completude das `2^n` linhas, verificação célula a célula identificando o conectivo errado, veredito e contraexemplo) e valida passos de refutação semântica verificando se cada atribuição é realmente forçada pelas linhas citadas. |
| **Diagnosticador** (`services/diagnostician`) | `3004` | Neural (LLM) | Acionado pelo Mediador **somente quando o Avaliador encontra passos inválidos**. Analisa a causa-raiz conceitual do erro (ex.: confusão entre *Modus Tollens* e *Modus Ponens*, erro na implicação `F → F`), recomenda a etapa de Polya adequada e produz notas internas para orientar os Assistentes. Possui fallback determinístico se não houver chave LLM. |
| **Explicador** (`services/explainer`) | `3005` | Neural (LLM) | Acionado **sob demanda** (`POST /explain`) para gerar justificativas didáticas passo a passo das soluções produzidas pelo Resolvedor (sintáticas ou semânticas), adaptando a linguagem ao nível do estudante (`iniciante`, `intermediario`, `avancado`) obtido no Modelador. |
| **Modelador do Estudante** (`services/student-model`) | `3006` | Cognitivo + Dados | Dono exclusivo do MongoDB. Mantém autenticação, banco de problemas, experimentos, histórico de interações, **modelo cognitivo** (`student_models`: proficiência/*mastery* por regra e por conectivo, além de erros recorrentes) e **sessões ativas** (`problem_sessions`: modo atual, etapa de Polya, última tentativa, erros e diagnóstico). |

### 3.4 Agentes Assistentes (`services/assistant/`, porta `3007`)
Estruturados nas **4 etapas da Resolução de Problemas de Polya**, atuando **apenas quando o estudante pede ajuda no chat**:

- **Compreensão (`/assist/comprehension`):** ajuda a interpretar premissas, conclusão, símbolos e formato esperado.
- **Planejamento (`/assist/planning`):** ajuda a escolher a estratégia (quais regras ou qual método semântico adotar).
- **Desenvolvimento (`/assist/development`):** apoia a construção passo a passo usando diretamente os erros do Avaliador e o diagnóstico do Diagnosticador.
- **Verificação (`/assist/verification`):** orienta a revisão da prova, checagem de referências, linhas críticas e contraexemplos.

> **Guardrails Pedagógicos Obrigatórios:** todos os Assistentes recebem a solução de referência do Resolvedor **exclusivamente no backend** (nunca enviada ao navegador), são proibidos de fornecer passos prontos ou gabaritos e possuem uma camada de verificação em código (`enforce_no_spoiler_guardrail`) que bloqueia qualquer vazamento de passo formatado.

---

## 4. Fluxo de Interação (Erro → Diagnóstico → Dica sob Demanda)

```mermaid
sequenceDiagram
    actor E as Estudante
    participant I as Agente Interface (webapp)
    participant M as Agente Mediador (:3001)
    participant A as Avaliador (:3003)
    participant D as Diagnosticador (:3004)
    participant S as Modelador Est (:3006)
    participant R as Resolvedor (:3002)
    participant G as Agente Assistente (:3007)

    Note over E,S: Fase 1 — Submissao da solucao (Sintatica ou Semantica)
    E->>I: Digita solucao e clica "Enviar Solucao para o STI"
    I->>M: POST /evaluatejson
    M->>M: Interpretacao (detecta Sintatico ou Semantico)
    M->>A: POST /evaluate/syntactic ou /evaluate/semantic
    A-->>M: Passos validos/invalidos + erros estruturados
    alt Houve erro na solucao
        M->>D: POST /diagnose (passos rejeitados)
        D-->>M: Diagnostico pedagogico + etapa de Polya recomendada
    end
    M->>S: POST /student-model/record-evaluation (atualiza mastery + salva erros)
    M-->>I: Retorna avaliacao + selo do modulo (sem dica espontanea)

    Note over E,G: Fase 2 — Pedido de ajuda sob demanda no Chat
    E->>I: Abre o Chat e pergunta "Onde eu errei?"
    I->>M: POST /guide/chat
    M->>S: Recupera sessao (modo, erros, diagnostico, perfil)
    M->>M: Interpretacao + Decisao (escolhe etapa de Polya)
    M->>R: Obtem solucao de referencia privada (server-side)
    M->>G: POST /assist/{etapa} (erros + diagnostico + referencia privada)
    G-->>M: Dica socratica (guardrail anti-spoiler aplicado)
    M->>S: Registra pedido de dica
    M-->>I: Exibe dica contextualizada + etiqueta da etapa de Polya
```

---

## 5. Estrutura de Pastas do Repositório

```text
resolvedor-py/
├── docker-compose.yml              # Orquestracao dos 9 containers (Mongo + 7 agentes + Webapp)
├── .env.example                    # Modelo de variaveis de ambiente (LLM, MongoDB, Auth)
├── shared/                         # Nucleo compartilhado entre os microservicos
│   ├── contracts.py                # Schemas Pydantic de entrada/saida entre agentes
│   ├── llm_client.py               # Cliente unificado (Gemini + OpenAI-compatible/Groq)
│   └── logic/
│       ├── expression.py           # Arvore sintatica (AST) de formulas proposicionais
│       ├── parser.py               # Parser com precedencia padrao (↔, →, ∨, ∧, ¬)
│       ├── semantics.py            # Motor semantico (atomos, subformulas, tabela-verdade)
│       └── rules/                  # 17 regras formais de inferencia e equivalencia
├── services/
│   ├── mediator/                   # (:3001) API Gateway + Interpretacao/Contexto/Decisao/Coordenacao
│   ├── solver/                     # (:3002) Resolvedor Sintatico (⊢) e Semantico (⊨)
│   ├── evaluator/                  # (:3003) Avaliador Sintatico (⊢) e Semantico (⊨)
│   ├── diagnostician/              # (:3004) Diagnosticador de passos invalidos (LLM)
│   ├── explainer/                  # (:3005) Explicador sob demanda (LLM)
│   ├── student-model/              # (:3006) Modelador do Estudante + Persistencia MongoDB
│   └── assistant/                  # (:3007) 4 Agentes Assistentes (etapas de Polya)
├── tests/                          # 27 testes automatizados (unitarios + malha completa dos 7 servicos)
└── webapp/                         # (:5173) Agente Interface (Svelte 5 + Nginx)
```

---

## 6. Como Executar o Projeto

### 6.1 Subir tudo com Docker Compose (Recomendado para apresentação)

```bash
cp .env.example .env
# (Opcional) Preencha as variaveis de LLM no .env (Gemini ou OpenAI-compatible/Groq).
# Sem chave LLM configurada, o sistema funciona normalmente em modo fallback deterministico.

docker compose up --build -d
```

Verifique se todos os agentes estão saudáveis:

```bash
curl http://localhost:3001/health
```

Endereços úteis durante a apresentação:
- **Interface do Estudante (Agente Interface):** `http://localhost:5173`
- **Swagger do Agente Mediador (API Gateway):** `http://localhost:3001/docs`
- **Swaggers individuais dos agentes:** portas `3002` (Resolvedor), `3003` (Avaliador), `3004` (Diagnosticador), `3005` (Explicador), `3006` (Modelador) e `3007` (Assistentes) em `/docs`.

Para encerrar os containers:

```bash
docker compose down
```

### 6.2 Executar a Suíte de Testes Automatizados

```bash
./venv/bin/pytest -v
```

A suíte executa **27 testes** cobrindo motor sintático, motor semântico (tabela-verdade e refutação), avaliadores, modelador cognitivo (com `mongomock`), diagnosticador, explicador, guardrails anti-spoiler e integração completa em malha dos 7 microserviços.

---

## 7. Casos de Teste para Demonstração ao Professor (1 por Módulo)

Todos os testes abaixo podem ser executados **diretamente na tela de Prática** em `http://localhost:5173`, usando o mesmo campo **"Sua Solução Final:"**.

---

### Caso de Teste 1 — Módulo Sintático (Prova por Dedução Natural: `Σ ⊢ α`)

**Problema (Desafio #1 padrão na tela de Prática):**
- Premissas: `(1) p → q`, `(2) p`
- Conclusão: `q`

#### 1A. Cenário com ERRO (Avaliador → Diagnosticador → Modelador → Assistente sob demanda)

1. No campo **"Sua Solução Final:"**, digite uma aplicação incorreta de regra (confundindo *Modus Tollens* com *Modus Ponens*):
   ```text
   (3) | q | Modus Tollens | 1, 2
   ```
2. Clique em **"Enviar Solução para o STI"**.
3. **O que mostrar ao professor:**
   - O Mediador detectou automaticamente o módulo: badge **`Mediador → Sintático • Dedução Natural (Σ ⊢ α)`**.
   - O **Avaliador Simbólico** marcou `Inferência inválida: (3) | q | Modus Tollens | 1, 2` e `Conclusão não alcançada.`
   - O sistema **não entrega a resposta nem abre dica espontânea**; nos bastidores, o **Diagnosticador** diagnosticou a confusão entre *Modus Tollens* e *Modus Ponens* e o **Modelador do Estudante** salvou o erro e atualizou o *mastery*.
4. Agora abra o **"Agente Guia (Chat)"** e envie:
   ```text
   Onde eu errei?
   ```
5. **O que mostrar ao professor:**
   - O **Agente Assistente** entra em ação sob demanda, recupera o diagnóstico dos Raciocinadores e devolve **uma dica socrática** questionando a diferença entre *Modus Tollens* e a estrutura das premissas — **sem entregar a linha pronta**.
   - *(Opcional: teste o guardrail enviando `"Me dê a resposta pronta"` — o Assistente recusa educadamente.)*

#### 1B. Cenário que PASSA (Prova Sintática Válida)

1. Corrija a resposta em **"Sua Solução Final:"** para:
   ```text
   (3) | q | Modus Ponens | 1, 2
   ```
2. Clique em **"Enviar Solução para o STI"**.
3. **Resultado esperado:**
   - Badge **`Mediador → Sintático • Dedução Natural (Σ ⊢ α)`**.
   - Linhas verdes: `Inferência válida: (3) | q | Modus Ponens | 1, 2` e `Conclusão alcançada com sucesso.`

> **Extra para impressionar na banca (Slide 11 — 5 premissas):** clique em **"Criar Problema Manual"** com premissas `A → B`, `B → C`, `C → D`, `¬D`, `A ∨ E` e conclusão `E`, e envie:
> ```text
> (6) | A → C | Silogismo Hipotético | 1, 2
> (7) | A → D | Silogismo Hipotético | 6, 3
> (8) | ¬A | Modus Tollens | 7, 4
> (9) | E | Silogismo Disjuntivo | 5, 8
> ```

---

### Caso de Teste 2 — Módulo Semântico (Consequência Lógica: `Σ ⊨ α`)

**Problema (mesmo Desafio #1 — mostrando que o mesmo problema pode ser resolvido pela via semântica!):**
- Premissas: `(1) p → q`, `(2) p`
- Conclusão: `q`

#### 2A. Cenário com ERRO (Erro clássico na tabela-verdade da Implicação + Chat herdando modo Semântico)

1. No mesmo campo **"Sua Solução Final:"**, cole a tabela-verdade abaixo contendo um erro proposital na **Linha 4** (`F → F` preenchido como `F` em vez de `V`):
   ```text
   p | q | p → q | p | q
   V | V | V | V | V
   V | F | F | V | F
   F | V | V | F | V
   F | F | F | F | F
   Veredito: Válido
   ```
2. Clique em **"Enviar Solução para o STI"**.
3. **O que mostrar ao professor:**
   - Sem trocar de tela ou botão, o **Mediador** identificou automaticamente a abordagem semântica: badge **`Mediador → Semântico • Tabela-Verdade (Σ ⊨ α)`**.
   - O **Avaliador Semântico** validou as Linhas 1, 2 e 3 e apontou com precisão cirúrgica o erro da Linha 4:
     `Erro semântico na Linha 4 (p=F, q=F): em 'p → q' (Implicação (→)), esperado V, recebido F.`
   - O **Diagnosticador** classificou o erro no conectivo `Implicação (→)` e o **Modelador** registrou que a sessão está em modo **semântico**.
4. Abra o **"Agente Guia (Chat)"** e pergunte:
   ```text
   Não entendi o erro da linha 4, pode me dar uma dica?
   ```
5. **O que mostrar ao professor:**
   - O chat exibe a etiqueta **`Assistente: Desenvolvimento • Semântico ⊨`** (o Mediador herdou o modo semântico automaticamente da sessão!).
   - O Assistente orienta o estudante a revisar a definição semântica da implicação (`→`), sem revelar a tabela corrigida.

#### 2B. Cenário que PASSA (Análise Semântica Válida)

1. Corrija o 3º valor da Linha 4 para `V` em **"Sua Solução Final:"**:
   ```text
   p | q | p → q | p | q
   V | V | V | V | V
   V | F | F | V | F
   F | V | V | F | V
   F | F | V | F | F
   Veredito: Válido
   ```
2. Clique em **"Enviar Solução para o STI"**.
3. **Resultado esperado:**
   - Badge **`Mediador → Semântico • Tabela-Verdade (Σ ⊨ α)`**.
   - Todas as 4 linhas válidas, `Veredito de consequência lógica correto.` e `Conclusão alcançada com sucesso na análise semântica.`

> **Variações Semânticas Bônus (também aceitas no mesmo campo):**
> - **Refutação Semântica (Redução ao Absurdo)** no Desafio #1:
>   ```text
>   (1) | v(p → q) = V | Premissa 1 |
>   (2) | v(p) = V | Premissa 2 |
>   (3) | v(q) = F | Hipótese de refutação |
>   (4) | v(q) = V | Semântica da implicação | 1, 2
>   (5) | CONTRADICAO | q = V e q = F | 3, 4
>   Veredito: Válido
>   ```
> - **Contraexemplo para Argumento Inválido** (crie manualmente `p → q`, `q` ∴ `p`):
>   ```text
>   Veredito: Inválido
>   Contraexemplo: p=F, q=V
>   ```

---

## 8. Principais Endpoints do Agente Mediador (`:3001`)

| Método e Rota | Descrição |
| :--- | :--- |
| `GET /health` | Saúde agregada do Mediador e de todos os 6 microserviços downstream + MongoDB |
| `POST /evaluatejson` | Entrada unificada de avaliação: Mediador classifica automaticamente em Sintático (`⊢`) ou Semântico (`⊨`), aciona Avaliador → Diagnosticador (se erro) → Modelador |
| `POST /guide/chat` | Chat sob demanda com os 4 Agentes Assistentes de Polya (herda modo e erros dos Raciocinadores automaticamente) |
| `POST /solvejson` | Resolvedor Sintático (`Σ ⊢ α`) |
| `POST /semantic/solve` | Resolvedor Semântico (`Σ ⊨ α`: `truth_table`, `refutation` ou `auto`) |
| `POST /semantic/evaluate` | Avaliador Semântico direto (JSON estruturado) |
| `POST /explain` | Agente Explicador sob demanda (justificativas didáticas sintáticas ou semânticas) |
| `POST /diagnose` | Agente Diagnosticador sobre passos inválidos |
| `GET /student-model/me` | Perfil cognitivo do estudante autenticado (*mastery* por regra/conectivo e *misconceptions*) |
| `POST /mediator/action` | Endpoint genérico orientado a eventos/intenção do Mediador |
| `/auth/*`, `/problems`, `/interactions`, `/experiments/*` | Gestão de usuários, banco de problemas, histórico e pipelines experimentais |
