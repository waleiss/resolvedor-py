import importlib.util
import sys
import mongomock
from fastapi.testclient import TestClient

# Directory has hyphen ('student-model'), import cleanly via sys.path/module helper
def _load_student_model_app():
    import os
    service_dir = os.path.abspath("services/student-model")
    if service_dir not in sys.path:
        sys.path.insert(0, service_dir)
    # Import using importlib to avoid colliding with other services' `app` package
    spec = importlib.util.spec_from_file_location(
        "student_model_main", os.path.join(service_dir, "app", "main.py")
    )
    # Instead, load package cleanly under a distinct namespace
    from services_loader import load_service_module
    return load_service_module("student-model")


def test_student_model_cognitive_and_auth():
    import mongomock
    from tests.service_loader import load_service_module

    mod = load_service_module("student-model")
    app = mod.create_app(mongo_client=mongomock.MongoClient(), db_name="tcc_test")
    client = TestClient(app)

    assert client.get("/health").status_code == 200

    # Register and authenticate
    reg = client.post(
        "/auth/register",
        json={
            "name": "Daniel Silva",
            "email": "daniel@example.com",
            "birthDate": "2000-01-15",
            "password": "secret123",
        },
    )
    assert reg.status_code == 201
    token = reg.json()["token"]
    user_id = reg.json()["user"]["id"]

    me = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["user"]["email"] == "daniel@example.com"

    # Record a failed evaluation with diagnosis
    rec_err = client.post(
        "/student-model/record-evaluation",
        json={
            "session_key": f"user:{user_id}:prob1",
            "user_id": user_id,
            "problem_id": "prob1",
            "problem_title": "Modus Ponens",
            "mode": "syntactic",
            "is_success": False,
            "student_attempt": "(3) | p | Modus Ponens | 1, 2",
            "evaluation_errors": ["Inferência inválida: (3) | p | Modus Ponens | 1, 2"],
            "invalid_steps": [{"step_n": 3, "rule_name": "Modus Ponens", "error_code": "invalid_rule_application"}],
            "rules_attempted": ["Modus Ponens"],
            "diagnosis": {
                "primary_error_type": "aplicação inválida de regra",
                "recommended_polya_stage": "development",
            },
        },
    )
    assert rec_err.status_code == 200
    session = client.get(f"/sessions/user:{user_id}:prob1").json()
    assert session["polya_stage"] == "development"
    assert len(session["last_evaluation_errors"]) == 1
    assert session["last_diagnosis"]["primary_error_type"] == "aplicação inválida de regra"

    model = client.get(f"/student-model/{user_id}").json()
    assert model["total_errors"] == 1
    assert model["syntactic_mastery"]["Modus Ponens"]["mastery"] < 0.5
    assert model["recurring_misconceptions"]["aplicação inválida de regra"] == 1

    # Verify automatic 12-problem seed (4 easy, 4 medium, 4 hard)
    seeded = client.get("/problems").json()
    assert seeded["count"] == 12
    assert client.get("/problems?difficulty=easy").json()["count"] == 4
    assert client.get("/problems?difficulty=medium").json()["count"] == 4
    assert client.get("/problems?difficulty=hard").json()["count"] == 4

    # Record an additional problem and fetch it back
    p_res = client.post(
        "/problems",
        json={
            "description": "Teste MP",
            "sentences": ["p → q", "p"],
            "conclusion": "q",
            "difficulty": "easy",
        },
    )
    assert p_res.status_code == 201
    listed = client.get("/problems").json()
    assert listed["count"] == 13
