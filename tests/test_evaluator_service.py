from fastapi.testclient import TestClient
from services.evaluator.app.main import app

client = TestClient(app)


def test_syntactic_evaluator_valid_proof():
    res = client.post(
        "/evaluate/syntactic",
        json={
            "premises": ["p → q", "p"],
            "conclusion": "q",
            "inferences": ["(3) | q | Modus Ponens | 1, 2"],
        },
    )
    assert res.status_code == 200
    data = res.json()
    assert data["is_fully_correct"] is True
    assert data["conclusion_reached"] is True
    assert data["invalid_steps"] == []
    assert any("Conclusão alcançada com sucesso." in line for line in data["log"])


def test_syntactic_evaluator_detects_unknown_rule_and_dependency_error():
    res = client.post(
        "/evaluate/syntactic",
        json={
            "premises": ["p → q", "q → r", "p"],
            "conclusion": "r",
            "inferences": [
                "(4) | q | Regra Inventada | 1, 3",
                "(5) | r | Modus Ponens | 2, 4",
            ],
        },
    )
    assert res.status_code == 200
    data = res.json()
    assert data["is_fully_correct"] is False
    assert len(data["invalid_steps"]) == 2
    assert data["invalid_steps"][0]["error_code"] == "unknown_rule"
    assert data["invalid_steps"][1]["error_code"] == "depends_on_invalid_step"


def test_semantic_evaluator_truth_table_correct_and_cell_error():
    # Modus Ponens truth table: {p -> q, p} |= q
    valid_rows = [
        {"valuation": {"p": "V", "q": "V"}, "premise_values": {"p → q": "V", "p": "V"}, "conclusion_value": "V"},
        {"valuation": {"p": "V", "q": "F"}, "premise_values": {"p → q": "F", "p": "V"}, "conclusion_value": "F"},
        {"valuation": {"p": "F", "q": "V"}, "premise_values": {"p → q": "V", "p": "F"}, "conclusion_value": "V"},
        {"valuation": {"p": "F", "q": "F"}, "premise_values": {"p → q": "V", "p": "F"}, "conclusion_value": "F"},
    ]
    res = client.post(
        "/evaluate/semantic",
        json={
            "premises": ["p → q", "p"],
            "conclusion": "q",
            "method": "truth_table",
            "student_rows": valid_rows,
            "student_verdict": "valido",
        },
    )
    assert res.status_code == 200
    data = res.json()
    assert data["is_fully_correct"] is True
    assert data["cell_errors"] == []

    # Introduce classic student mistake: F -> F = F (wrong!)
    broken_rows = list(valid_rows)
    broken_rows[3] = {
        "valuation": {"p": "F", "q": "F"},
        "premise_values": {"p → q": "F", "p": "F"},
        "conclusion_value": "F",
    }
    res_err = client.post(
        "/evaluate/semantic",
        json={
            "premises": ["p → q", "p"],
            "conclusion": "q",
            "method": "truth_table",
            "student_rows": broken_rows,
            "student_verdict": "valido",
        },
    )
    assert res_err.status_code == 200
    err_data = res_err.json()
    assert err_data["is_fully_correct"] is False
    assert len(err_data["cell_errors"]) == 1
    assert "Implicação" in err_data["connectives_with_errors"][0]


def test_semantic_evaluator_counterexample_validation():
    # Invalid argument: {p -> q, q} |=/= p ; counterexample p=F, q=V
    res = client.post(
        "/evaluate/semantic",
        json={
            "premises": ["p → q", "q"],
            "conclusion": "p",
            "method": "truth_table",
            "student_verdict": "invalido",
            "student_counterexample": {"p": "F", "q": "V"},
        },
    )
    assert res.status_code == 200
    data = res.json()
    assert data["is_fully_correct"] is True
    assert data["expected_is_valid"] is False


def test_semantic_evaluator_refutation_valid_and_invalid_step():
    # Valid refutation of {p -> q, p} |= q
    res_ok = client.post(
        "/evaluate/semantic",
        json={
            "premises": ["p → q", "p"],
            "conclusion": "q",
            "method": "refutation",
            "refutation_steps": [
                "(1) | v(p → q) = V | Premissa 1 | ",
                "(2) | v(p) = V | Premissa 2 | ",
                "(3) | v(q) = F | Hipótese de refutação | ",
                "(4) | v(q) = V | Semântica da implicação | 1, 2",
                "(5) | CONTRADICAO | q = V e q = F | 3, 4",
            ],
            "student_verdict": "valido",
        },
    )
    assert res_ok.status_code == 200
    assert res_ok.json()["is_fully_correct"] is True

    # Invalid propagation (affirming the consequent: p -> q = V, q = V => p = V)
    res_bad = client.post(
        "/evaluate/semantic",
        json={
            "premises": ["p → q", "q"],
            "conclusion": "p",
            "method": "refutation",
            "refutation_steps": [
                "(1) | v(p → q) = V | Premissa 1 | ",
                "(2) | v(q) = V | Premissa 2 | ",
                "(3) | v(p) = F | Hipótese | ",
                "(4) | v(p) = V | Tentativa errada | 1, 2",
            ],
            "student_verdict": "valido",
        },
    )
    assert res_bad.status_code == 200
    bad_data = res_bad.json()
    assert bad_data["is_fully_correct"] is False
    assert any(s["error_code"] == "invalid_semantic_propagation" for s in bad_data["invalid_steps"])
