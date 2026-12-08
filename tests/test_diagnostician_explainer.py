from fastapi.testclient import TestClient
from tests.service_loader import load_service_module


def test_diagnostician_syntactic_and_semantic_fallback(monkeypatch):
    # Ensure fallback mode runs deterministically without hitting external API
    for var in ("GEMINI_API_KEY", "GUIDE_API_KEY", "DIAGNOSTICIAN_API_KEY", "LLM_API_KEY"):
        monkeypatch.delenv(var, raising=False)

    mod = load_service_module("diagnostician")
    client = TestClient(mod.app)

    assert client.get("/health").status_code == 200

    res_syn = client.post(
        "/diagnose",
        json={
            "mode": "syntactic",
            "premises": ["p → q", "p"],
            "conclusion": "q",
            "invalid_steps": [
                {
                    "step_n": 3,
                    "raw": "(3) | q | Regra Fake | 1, 2",
                    "rule_name": "Regra Fake",
                    "error_code": "unknown_rule",
                }
            ],
            "evaluation_log": ["Inferência inválida (regra não encontrada: Regra Fake)"],
        },
    )
    assert res_syn.status_code == 200
    data = res_syn.json()
    assert data["primary_error_type"] == "regra inexistente"
    assert data["recommended_polya_stage"] == "planning"
    assert len(data["assistant_guidance_notes"]) >= 1

    res_sem = client.post(
        "/diagnose",
        json={
            "mode": "semantic",
            "premises": ["p → q", "p"],
            "conclusion": "q",
            "invalid_steps": [{"step_n": 4, "error_code": "semantic_cell_mismatch"}],
            "connectives_with_errors": ["Implicação (→)"],
        },
    )
    assert res_sem.status_code == 200
    sem_data = res_sem.json()
    assert sem_data["primary_error_type"] == "erro na semântica de conectivo"
    assert any("Implicação" in n for n in sem_data["assistant_guidance_notes"])


def test_explainer_syntactic_and_semantic_fallback(monkeypatch):
    for var in ("GEMINI_API_KEY", "GUIDE_API_KEY", "EXPLAINER_API_KEY", "LLM_API_KEY"):
        monkeypatch.delenv(var, raising=False)

    mod = load_service_module("explainer")
    client = TestClient(mod.app)

    assert client.get("/health").status_code == 200

    res_syn = client.post(
        "/explain",
        json={
            "mode": "syntactic",
            "premises": ["p → q", "p"],
            "conclusion": "q",
            "solution_steps": ["(3) q  Modus Ponens  1, 2"],
            "student_level": "iniciante",
        },
    )
    assert res_syn.status_code == 200
    data = res_syn.json()
    assert data["mode"] == "syntactic"
    assert len(data["step_explanations"]) == 1
    assert data["step_explanations"][0]["concept_highlighted"] == "Modus Ponens"

    res_sem = client.post(
        "/explain",
        json={
            "mode": "semantic",
            "premises": ["p → q", "q"],
            "conclusion": "p",
            "semantic_summary": {"is_valid": False, "method_used": "truth_table"},
            "student_level": "intermediario",
        },
    )
    assert res_sem.status_code == 200
    sem_data = res_sem.json()
    assert sem_data["mode"] == "semantic"
    assert any("Contraexemplo" in s["concept_highlighted"] for s in sem_data["step_explanations"])
