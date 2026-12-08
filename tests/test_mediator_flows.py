import httpx
import mongomock
import pytest
from fastapi.testclient import TestClient
from tests.service_loader import load_service_module


def _build_full_mesh(monkeypatch):
    """Wires all 7 real FastAPI microservices together in-memory via httpx.ASGITransport."""
    for var in (
        "GEMINI_API_KEY",
        "GUIDE_API_KEY",
        "DIAGNOSTICIAN_API_KEY",
        "EXPLAINER_API_KEY",
        "LLM_API_KEY",
    ):
        monkeypatch.delenv(var, raising=False)

    solver_mod = load_service_module("solver")
    evaluator_mod = load_service_module("evaluator")
    diag_mod = load_service_module("diagnostician")
    explainer_mod = load_service_module("explainer")
    sm_mod = load_service_module("student-model")
    assistant_mod = load_service_module("assistant")
    mediator_clients_mod = load_service_module("mediator", "clients")
    mediator_mod = load_service_module("mediator")

    sm_app = sm_mod.create_app(mongo_client=mongomock.MongoClient(), db_name="tcc_integration")

    transports = {
        "solver": httpx.ASGITransport(app=solver_mod.app),
        "evaluator": httpx.ASGITransport(app=evaluator_mod.app),
        "diagnostician": httpx.ASGITransport(app=diag_mod.app),
        "explainer": httpx.ASGITransport(app=explainer_mod.app),
        "student_model": httpx.ASGITransport(app=sm_app),
        "assistant": httpx.ASGITransport(app=assistant_mod.app),
    }
    clients = mediator_clients_mod.ServiceClients(transports=transports)
    mediator_app = mediator_mod.create_app(clients=clients)
    return TestClient(mediator_app)


def test_full_mesh_health(monkeypatch):
    client = _build_full_mesh(monkeypatch)
    res = client.get("/health")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "ok"
    assert set(data["agents"].keys()) == {
        "solver",
        "evaluator",
        "diagnostician",
        "explainer",
        "student_model",
        "assistant",
    }
    assert all(agent["ok"] is True for agent in data["agents"].values())


def test_end_to_end_reasoning_errors_fed_to_assistant_only_on_demand(monkeypatch):
    client = _build_full_mesh(monkeypatch)

    # 1. Authenticate student
    reg = client.post(
        "/auth/register",
        json={
            "name": "Estudante Teste",
            "email": "estudante@uni.edu",
            "birthDate": "2001-05-10",
            "password": "password123",
        },
    )
    assert reg.status_code == 201
    token = reg.json()["token"]
    headers = {"Authorization": f"Bearer {token}"}

    # 2. Student submits an INCORRECT syntactic proof to /evaluatejson (same route webapp calls)
    eval_res = client.post(
        "/evaluatejson",
        headers=headers,
        json={
            "premises": ["p → q", "p"],
            "conclusion": "q",
            "inferences": ["(3) | q | Regra Inexistente | 1, 2"],
        },
    )
    assert eval_res.status_code == 200
    eval_data = eval_res.json()
    assert eval_data["is_fully_correct"] is False
    assert eval_data["diagnosis"] is not None
    assert eval_data["diagnosis"]["primary_error_type"] == "regra inexistente"
    # Verify NO unsolicited assistant hint is returned on evaluation
    assert "reply" not in eval_data

    # 3. Student model recorded the error & misconception
    sm_res = client.get("/student-model/me", headers=headers)
    assert sm_res.status_code == 200
    sm = sm_res.json()
    assert sm["total_errors"] == 1
    assert sm["recurring_misconceptions"]["regra inexistente"] == 1

    # 4. Now student explicitly asks for help in /guide/chat (same route webapp calls)
    # Note: we intentionally send EMPTY lastEvaluationErrors to prove Mediator retrieves
    # the Evaluator + Diagnostician errors directly from the Student Model!
    chat_res = client.post(
        "/guide/chat",
        headers=headers,
        json={
            "problemTitle": "Dedução Direta",
            "premises": ["p → q", "p"],
            "conclusion": "q",
            "userMessage": "Não sei como continuar",
            "history": [],
            "hintNumber": 1,
        },
    )
    assert chat_res.status_code == 200
    chat_data = chat_res.json()
    assert chat_data["used_reasoning_errors"] is True
    assert chat_data["assistant_stage"] == "planning"  # recommended by Diagnostician for unknown_rule
    assert "Regra Inexistente" in chat_data["reply"]
    assert "(3) | q |" not in chat_data["reply"]


def test_slide_7_contextual_disambiguation_of_same_message(monkeypatch):
    """
    Validates Slide 7: 'Não sei como continuar' triggers different Polya stages
    depending on historical/problem context.
    """
    client = _build_full_mesh(monkeypatch)

    # Case A: Brand new problem, 0 attempts -> planning
    res_new = client.post(
        "/guide/chat",
        headers={"X-Session-Id": "ctx-new"},
        json={
            "problemTitle": "Novo Problema",
            "premises": ["A → B", "B → C", "A"],
            "conclusion": "C",
            "userMessage": "Não sei como continuar",
            "history": [],
            "hintNumber": 1,
        },
    )
    assert res_new.status_code == 200
    assert res_new.json()["assistant_stage"] == "planning"

    # Case B: Explicit comprehension difficulty
    res_comp = client.post(
        "/guide/chat",
        headers={"X-Session-Id": "ctx-comp"},
        json={
            "problemTitle": "Novo Problema",
            "premises": ["A → B", "B → C", "A"],
            "conclusion": "C",
            "userMessage": "Não entendi o enunciado e os símbolos",
            "history": [],
            "hintNumber": 1,
        },
    )
    assert res_comp.status_code == 200
    assert res_comp.json()["assistant_stage"] == "comprehension"

    # Case C: After a failed attempt (rule application error) -> development
    client.post(
        "/evaluatejson",
        headers={"X-Session-Id": "ctx-err"},
        json={
            "premises": ["A → B", "B → C", "A"],
            "conclusion": "C",
            "inferences": ["(4) | C | Modus Ponens | 1, 3"],
        },
    )
    res_err = client.post(
        "/guide/chat",
        headers={"X-Session-Id": "ctx-err"},
        json={
            "problemTitle": "Novo Problema",
            "premises": ["A → B", "B → C", "A"],
            "conclusion": "C",
            "userMessage": "Não sei como continuar",
            "history": [],
            "hintNumber": 1,
        },
    )
    assert res_err.status_code == 200
    assert res_err.json()["assistant_stage"] == "development"
    assert res_err.json()["used_reasoning_errors"] is True


def test_end_to_end_semantic_consequence_and_explainer(monkeypatch):
    client = _build_full_mesh(monkeypatch)

    # 1. Semantic solve via Mediator
    solve_res = client.post(
        "/semantic/solve",
        json={"sentences": ["p → q", "q"], "conclusion": "p", "method": "truth_table"},
    )
    assert solve_res.status_code == 200
    assert solve_res.json()["is_valid"] is False
    assert {"p": False, "q": True} in solve_res.json()["counterexamples"]

    # 2. Semantic evaluate with student mistake on implication
    eval_res = client.post(
        "/semantic/evaluate",
        headers={"X-Session-Id": "sem-student"},
        json={
            "premises": ["p → q", "p"],
            "conclusion": "q",
            "method": "truth_table",
            "student_rows": [
                {"valuation": {"p": "V", "q": "V"}, "premise_values": {"p → q": "V", "p": "V"}, "conclusion_value": "V"},
                {"valuation": {"p": "V", "q": "F"}, "premise_values": {"p → q": "F", "p": "V"}, "conclusion_value": "F"},
                {"valuation": {"p": "F", "q": "V"}, "premise_values": {"p → q": "V", "p": "F"}, "conclusion_value": "V"},
                {"valuation": {"p": "F", "q": "F"}, "premise_values": {"p → q": "F", "p": "F"}, "conclusion_value": "F"},
            ],
            "student_verdict": "valido",
        },
    )
    assert eval_res.status_code == 200
    eval_data = eval_res.json()
    assert eval_data["is_fully_correct"] is False
    assert eval_data["diagnosis"]["primary_error_type"] == "erro na semântica de conectivo"

    # 3. Student asks for semantic help via Mediator -> Assistant uses semantic diagnosis
    help_res = client.post(
        "/assistant/chat",
        headers={"X-Session-Id": "sem-student"},
        json={
            "mode": "semantic",
            "problemTitle": "Tabela Modus Ponens",
            "premises": ["p → q", "p"],
            "conclusion": "q",
            "userMessage": "Onde eu errei na tabela?",
            "history": [],
            "hintNumber": 1,
        },
    )
    assert help_res.status_code == 200
    help_data = help_res.json()
    assert help_data["used_reasoning_errors"] is True
    assert "Implicação" in help_data["reply"]

    # 4. On-demand explanation via Explainer (syntactic + semantic)
    exp_syn = client.post(
        "/explain",
        json={"mode": "syntactic", "premises": ["p → q", "p"], "conclusion": "q"},
    )
    assert exp_syn.status_code == 200
    assert len(exp_syn.json()["step_explanations"]) >= 1

    exp_sem = client.post(
        "/explain",
        json={"mode": "semantic", "premises": ["p → q", "q"], "conclusion": "p", "method": "truth_table"},
    )
    assert exp_sem.status_code == 200
    assert exp_sem.json()["mode"] == "semantic"


def test_unified_mediator_action_endpoint(monkeypatch):
    client = _build_full_mesh(monkeypatch)
    res = client.post(
        "/mediator/action",
        json={
            "action_type": "solve_semantic",
            "mode": "semantic",
            "premises": ["A → B", "¬B"],
            "conclusion": "¬A",
            "payload": {"method": "refutation"},
        },
    )
    assert res.status_code == 200
    data = res.json()
    assert data["intent"] == "solve_semantic"
    assert data["result"]["is_valid"] is True


def test_evaluatejson_auto_routes_syntactic_truth_table_refutation_and_syncs_chat(monkeypatch):
    """
    Tests the single-input UX ('Sua Solução Final:'):
    Mediator automatically detects whether the student wrote a syntactic proof
    or a semantic consequence proof (truth table, refutation, or counterexample)
    and auto-syncs the GuideChat mode from the Student Model session.
    """
    client = _build_full_mesh(monkeypatch)

    # 1) Syntactic proof via /evaluatejson
    r_syn = client.post(
        "/evaluatejson",
        headers={"X-Session-Id": "auto-syn"},
        json={
            "premises": ["p → q", "p"],
            "conclusion": "q",
            "inferences": ["(3) | q | Modus Ponens | 1, 2"],
        },
    )
    assert r_syn.status_code == 200
    assert r_syn.json()["detected_mode"] == "syntactic"
    assert r_syn.json()["is_fully_correct"] is True

    # 2) Semantic truth table (valid) via /evaluatejson
    r_tt = client.post(
        "/evaluatejson",
        headers={"X-Session-Id": "auto-tt"},
        json={
            "premises": ["p → q", "p"],
            "conclusion": "q",
            "inferences": [
                "p | q | p → q | p | q",
                "V | V | V | V | V",
                "V | F | F | V | F",
                "F | V | V | F | V",
                "F | F | V | F | F",
                "Veredito: Válido",
            ],
        },
    )
    assert r_tt.status_code == 200
    assert r_tt.json()["detected_mode"] == "semantic"
    assert r_tt.json()["semantic_method"] == "truth_table"
    assert r_tt.json()["is_fully_correct"] is True

    # 3) Semantic truth table with implication error -> then /guide/chat WITHOUT explicit mode
    r_tt_err = client.post(
        "/evaluatejson",
        headers={"X-Session-Id": "auto-tt-err"},
        json={
            "premises": ["p → q", "p"],
            "conclusion": "q",
            "inferences": [
                "p | q | p → q | p | q",
                "V | V | V | V | V",
                "V | F | F | V | F",
                "F | V | V | F | V",
                "F | F | F | F | F",
                "Veredito: Válido",
            ],
        },
    )
    assert r_tt_err.status_code == 200
    assert r_tt_err.json()["detected_mode"] == "semantic"
    assert r_tt_err.json()["is_fully_correct"] is False

    chat_res = client.post(
        "/guide/chat",
        headers={"X-Session-Id": "auto-tt-err"},
        json={
            "problemTitle": "Dedução Direta",
            "premises": ["p → q", "p"],
            "conclusion": "q",
            "userMessage": "Onde eu errei?",
            "history": [],
            "hintNumber": 1,
        },
    )
    assert chat_res.status_code == 200
    chat_data = chat_res.json()
    assert chat_data["reasoning_mode"] == "semantic"
    assert chat_data["used_reasoning_errors"] is True
    assert "Implicação" in chat_data["reply"]

    # 4) Semantic refutation via /evaluatejson
    r_ref = client.post(
        "/evaluatejson",
        headers={"X-Session-Id": "auto-ref"},
        json={
            "premises": ["p → q", "p"],
            "conclusion": "q",
            "inferences": [
                "(1) | v(p → q) = V | Premissa 1 |",
                "(2) | v(p) = V | Premissa 2 |",
                "(3) | v(q) = F | Hipótese de refutação |",
                "(4) | v(q) = V | Semântica da implicação | 1, 2",
                "(5) | CONTRADICAO | q = V e q = F | 3, 4",
                "Veredito: Válido",
            ],
        },
    )
    assert r_ref.status_code == 200
    assert r_ref.json()["detected_mode"] == "semantic"
    assert r_ref.json()["semantic_method"] == "refutation"
    assert r_ref.json()["is_fully_correct"] is True

    # 5) Counterexample-only submission via /evaluatejson
    r_ce = client.post(
        "/evaluatejson",
        headers={"X-Session-Id": "auto-ce"},
        json={
            "premises": ["p → q", "q"],
            "conclusion": "p",
            "inferences": [
                "Veredito: Inválido",
                "Contraexemplo: p=F, q=V",
            ],
        },
    )
    assert r_ce.status_code == 200
    assert r_ce.json()["detected_mode"] == "semantic"
    assert r_ce.json()["is_fully_correct"] is True
