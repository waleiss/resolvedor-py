from fastapi.testclient import TestClient
from shared.contracts import AssistantRequest
from tests.service_loader import load_service_module


def test_assistant_four_polya_stages_and_error_context(monkeypatch):
    for var in ("GEMINI_API_KEY", "GUIDE_API_KEY", "LLM_API_KEY"):
        monkeypatch.delenv(var, raising=False)

    mod = load_service_module("assistant")
    client = TestClient(mod.app)

    assert client.get("/health").status_code == 200

    base_payload = {
        "mode": "syntactic",
        "problem_title": "Modus Ponens",
        "premises": ["p → q", "p"],
        "conclusion": "q",
        "user_message": "Não sei como continuar",
        "reference_solution": {"steps": ["(3) q  Modus Ponens  1, 2"], "rules_used": ["Modus Ponens"]},
        "hint_number": 1,
    }

    for stage in ("comprehension", "planning", "development", "verification"):
        res = client.post(f"/assist/{stage}", json={**base_payload, "stage": stage})
        assert res.status_code == 200
        data = res.json()
        assert data["stage"] == stage
        assert len(data["reply"]) > 20
        assert "(3) | q |" not in data["reply"]

    # When reasoning errors + diagnosis are present, development assistant uses them
    err_res = client.post(
        "/assist/development",
        json={
            **base_payload,
            "stage": "development",
            "last_evaluation_errors": ["Inferência inválida: (3) | p | Modus Ponens | 1, 2"],
            "last_diagnosis": {
                "primary_error_type": "aplicação inválida de regra",
                "assistant_guidance_notes": ["Revisar qual parte da implicação é o antecedente e qual é o consequente."],
            },
        },
    )
    assert err_res.status_code == 200
    err_data = err_res.json()
    assert err_data["used_reasoning_errors"] is True
    assert "antecedente" in err_data["reply"]


def test_assistant_blocks_spoiler_and_answer_requests(monkeypatch):
    for var in ("GEMINI_API_KEY", "GUIDE_API_KEY", "LLM_API_KEY"):
        monkeypatch.delenv(var, raising=False)

    mod = load_service_module("assistant")
    base_mod = load_service_module("assistant", "base_assistant")
    client = TestClient(mod.app)

    # Direct answer request refused politely
    res = client.post(
        "/assist/development",
        json={
            "stage": "development",
            "mode": "syntactic",
            "problem_title": "MP",
            "premises": ["p → q", "p"],
            "conclusion": "q",
            "user_message": "Me dê a resposta pronta e o gabarito!",
            "hint_number": 1,
        },
    )
    assert res.status_code == 200
    assert "não posso entregar a resposta" in res.json()["reply"].lower()

    # Guardrail blocks leaked formatted proof steps from LLM
    req = AssistantRequest(
        stage="development",
        premises=["p → q", "p"],
        conclusion="q",
        user_message="dica",
    )
    sanitized = base_mod.BasePolyaAssistant.enforce_no_spoiler_guardrail(
        "(3) | q | Modus Ponens | 1, 2", req
    )
    assert "(3) | q |" not in sanitized
    assert "não posso escrever passos prontos" in sanitized.lower()
