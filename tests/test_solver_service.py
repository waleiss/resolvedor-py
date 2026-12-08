from fastapi.testclient import TestClient
from services.solver.app.main import app

client = TestClient(app)


def test_solver_health():
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json()["service"] == "solver"


def test_syntactic_solver_slide_11_example():
    payload = {
        "sentences": ["A → B", "B → C", "C → D", "¬D", "A ∨ E"],
        "conclusion": "E",
    }
    res = client.post("/solve/syntactic", json=payload)
    assert res.status_code == 200
    data = res.json()
    assert data["success"] is True
    assert data["conclusion_reached"] is True
    assert len(data["steps"]) >= 3


def test_syntactic_solver_slide_16_example():
    payload = {
        "sentences": [
            "Toddler",
            "Toddler → Child",
            "Child ∧ Male → Boy",
            "Infant → Child",
            "Child ∧ Female → Girl",
            "Female",
        ],
        "conclusion": "Girl",
    }
    res = client.post("/solve/syntactic", json=payload)
    assert res.status_code == 200
    data = res.json()
    assert data["success"] is True
    assert data["conclusion_reached"] is True


def test_semantic_solver_truth_table_valid_argument():
    payload = {
        "sentences": ["A → B", "B → C", "C → D", "¬D", "A ∨ E"],
        "conclusion": "E",
        "method": "truth_table",
    }
    res = client.post("/solve/semantic", json=payload)
    assert res.status_code == 200
    data = res.json()
    assert data["is_valid"] is True
    assert data["method_used"] == "truth_table"
    assert len(data["truth_table"]) == 32
    assert data["counterexamples"] == []
    assert len(data["critical_row_indices"]) > 0


def test_semantic_solver_truth_table_invalid_argument_counterexample():
    # Affirming the consequent: {A -> B, B} |=/= A
    payload = {
        "sentences": ["A → B", "B"],
        "conclusion": "A",
        "method": "truth_table",
    }
    res = client.post("/solve/semantic", json=payload)
    assert res.status_code == 200
    data = res.json()
    assert data["is_valid"] is False
    assert {"A": False, "B": True} in data["counterexamples"]


def test_semantic_solver_refutation_valid_and_invalid():
    valid_res = client.post(
        "/solve/semantic",
        json={
            "sentences": ["p ∨ q", "p → r", "¬r"],
            "conclusion": "q",
            "method": "refutation",
        },
    )
    assert valid_res.status_code == 200
    v_data = valid_res.json()
    assert v_data["is_valid"] is True
    assert v_data["method_used"] == "refutation"
    assert len(v_data["refutation_steps"]) >= 4

    invalid_res = client.post(
        "/solve/semantic",
        json={
            "sentences": ["p → q", "q"],
            "conclusion": "p",
            "method": "refutation",
        },
    )
    assert invalid_res.status_code == 200
    i_data = invalid_res.json()
    assert i_data["is_valid"] is False
    assert {"p": False, "q": True} in i_data["counterexamples"]
