import re
from datetime import datetime
from typing import Any, Dict, Optional
from fastapi import FastAPI, Header, HTTPException, Query
from fastapi.responses import JSONResponse
from shared.contracts import (
    RecordEvaluationStateRequest,
    RecordHintStateRequest,
)
from .auth_service import AuthService
from .cognitive_model import CognitiveModelService
from .storage_service import StorageService

EMAIL_REGEX = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
ISO_DATE_REGEX = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def create_app(mongo_client=None, db_name: Optional[str] = None) -> FastAPI:
    app = FastAPI(
        title="STI Student Model Agent (Modelador do Estudante)",
        description="Microserviço do Modelador do Estudante e camada de persistência MongoDB.",
        version="1.0.0",
    )

    state: Dict[str, Any] = {
        "storage": None,
        "cognitive": None,
        "auth": AuthService(),
    }

    def get_storage() -> StorageService:
        if state["storage"] is None:
            state["storage"] = StorageService(client=mongo_client, db_name=db_name)
        return state["storage"]

    def get_cognitive() -> CognitiveModelService:
        if state["cognitive"] is None:
            state["cognitive"] = CognitiveModelService(get_storage().db)
        return state["cognitive"]

    def get_user_id_from_header(authorization: Optional[str]) -> Optional[str]:
        token = state["auth"].extract_bearer_token(authorization)
        if not token:
            return None
        return state["auth"].verify_token(token)

    @app.get("/health")
    def health():
        try:
            get_storage().client.admin.command("ping")
            return {"status": "ok", "service": "student-model", "mongo": "connected"}
        except Exception as err:
            return JSONResponse(
                status_code=503,
                content={"status": "degraded", "service": "student-model", "error": str(err)},
            )

    # ========== STUDENT COGNITIVE MODEL & PROBLEM SESSIONS ==========

    @app.get("/student-model/{user_id}")
    def get_student_model(user_id: str):
        return get_cognitive().get_student_model(user_id).model_dump()

    @app.get("/sessions/{session_key:path}")
    def get_session(session_key: str):
        return get_cognitive().get_session(session_key).model_dump()

    @app.post("/student-model/record-evaluation")
    def record_evaluation(payload: RecordEvaluationStateRequest):
        return get_cognitive().record_evaluation(payload)

    @app.post("/student-model/record-hint")
    def record_hint(payload: RecordHintStateRequest):
        return get_cognitive().record_hint(payload)

    # ========== AUTH ROUTES ==========

    @app.post("/auth/register")
    def register_user(data: Dict[str, Any]):
        name = str(data.get("name", "")).strip()
        email = str(data.get("email", "")).strip().lower()
        birth_date = str(data.get("birthDate", "")).strip()
        password = str(data.get("password", ""))

        if len(name) < 2:
            return JSONResponse({"error": "Informe seu nome completo."}, status_code=400)
        if not EMAIL_REGEX.match(email):
            return JSONResponse({"error": "Informe um e-mail válido."}, status_code=400)
        if not ISO_DATE_REGEX.match(birth_date):
            return JSONResponse({"error": "Informe uma data de nascimento válida."}, status_code=400)
        if len(password) < 6:
            return JSONResponse({"error": "A senha deve ter pelo menos 6 caracteres."}, status_code=400)

        password_hash = state["auth"].hash_password(password)
        result = get_storage().create_user(name, email, birth_date, password_hash)
        if not result["success"]:
            return JSONResponse({"error": result["error"]}, status_code=409)

        user = result["user"]
        token = state["auth"].create_token(user["id"])
        return JSONResponse({"token": token, "user": user}, status_code=201)

    @app.post("/auth/login")
    def login_user(data: Dict[str, Any]):
        email = str(data.get("email", "")).strip().lower()
        password = str(data.get("password", ""))
        if not email or not password:
            return JSONResponse({"error": "Preencha e-mail e senha para entrar."}, status_code=400)

        storage = get_storage()
        user_doc = storage.get_user_by_email(email)
        if not user_doc or not state["auth"].verify_password(user_doc["password_hash"], password):
            return JSONResponse({"error": "E-mail ou senha inválidos."}, status_code=401)

        user = storage._serialize_user(user_doc)
        token = state["auth"].create_token(user["id"])
        return {"token": token, "user": user}

    @app.get("/auth/me")
    def get_current_user(authorization: Optional[str] = Header(default=None)):
        user_id = get_user_id_from_header(authorization)
        if not user_id:
            return JSONResponse({"error": "Não autenticado."}, status_code=401)
        storage = get_storage()
        user_doc = storage.get_user_by_id(user_id)
        if not user_doc:
            return JSONResponse({"error": "Usuário não encontrado."}, status_code=401)
        return {"user": storage._serialize_user(user_doc)}

    @app.put("/auth/profile")
    def update_profile(data: Dict[str, Any], authorization: Optional[str] = Header(default=None)):
        user_id = get_user_id_from_header(authorization)
        if not user_id:
            return JSONResponse({"error": "Não autenticado."}, status_code=401)

        name = str(data.get("name", "")).strip()
        email = str(data.get("email", "")).strip().lower()
        birth_date = str(data.get("birthDate", "")).strip()
        if len(name) < 2:
            return JSONResponse({"error": "Informe um nome válido."}, status_code=400)
        if not EMAIL_REGEX.match(email):
            return JSONResponse({"error": "Informe um e-mail válido."}, status_code=400)
        if not ISO_DATE_REGEX.match(birth_date):
            return JSONResponse({"error": "Informe uma data de nascimento válida."}, status_code=400)

        result = get_storage().update_user_profile(user_id, name, email, birth_date)
        if not result["success"]:
            code = 409 if "em uso" in result["error"] else 400
            return JSONResponse({"error": result["error"]}, status_code=code)
        return {"user": result["user"]}

    @app.put("/auth/password")
    def update_password(data: Dict[str, Any], authorization: Optional[str] = Header(default=None)):
        user_id = get_user_id_from_header(authorization)
        if not user_id:
            return JSONResponse({"error": "Não autenticado."}, status_code=401)

        current_password = str(data.get("currentPassword", ""))
        new_password = str(data.get("newPassword", ""))
        if not current_password:
            return JSONResponse({"error": "Informe sua senha atual."}, status_code=400)
        if len(new_password) < 6:
            return JSONResponse({"error": "A nova senha deve ter pelo menos 6 caracteres."}, status_code=400)

        storage = get_storage()
        user_doc = storage.get_user_by_id(user_id)
        if not user_doc:
            return JSONResponse({"error": "Conta não encontrada."}, status_code=404)
        if not state["auth"].verify_password(user_doc["password_hash"], current_password):
            return JSONResponse({"error": "Senha atual incorreta."}, status_code=400)

        new_hash = state["auth"].hash_password(new_password)
        result = storage.update_user_password(user_id, new_hash)
        if not result["success"]:
            return JSONResponse({"error": result["error"]}, status_code=400)
        return {"success": True}

    # ========== INTERACTIONS ==========

    @app.get("/interactions")
    def list_interactions(authorization: Optional[str] = Header(default=None)):
        user_id = get_user_id_from_header(authorization)
        if not user_id:
            return JSONResponse({"error": "Não autenticado."}, status_code=401)
        summary = get_storage().get_user_learning_summary(user_id)
        if not summary["success"]:
            return JSONResponse({"error": summary["error"]}, status_code=500)
        return {"problems": summary["problems"], "events": summary["events"]}

    @app.post("/interactions")
    def create_interaction(data: Dict[str, Any], authorization: Optional[str] = Header(default=None)):
        user_id = get_user_id_from_header(authorization)
        if not user_id:
            return JSONResponse({"error": "Não autenticado."}, status_code=401)

        event_type = str(data.get("type", "")).strip()
        problem_id = str(data.get("problemId", "")).strip()
        problem_title = str(data.get("problemTitle", "")).strip()
        topic = str(data.get("topic", "Lógica Proposicional")).strip()
        description = str(data.get("description", "")).strip()
        time_str = str(data.get("time", "")).strip() or datetime.now().strftime("%H:%M")

        if event_type not in ("acerto", "dica", "erro"):
            return JSONResponse({"error": "Tipo de interação inválido."}, status_code=400)
        if not problem_id or not problem_title or not description:
            return JSONResponse(
                {"error": "Campos obrigatórios: problemId, problemTitle, description."},
                status_code=400,
            )

        storage = get_storage()
        result = storage.add_interaction(
            user_id, event_type, problem_id, problem_title, topic, description, time_str
        )
        if not result["success"]:
            return JSONResponse({"error": result["error"]}, status_code=500)
        summary = storage.get_user_learning_summary(user_id)
        return JSONResponse(
            {
                "event": result["event"],
                "problems": summary["problems"],
                "events": summary["events"],
            },
            status_code=201,
        )

    @app.delete("/interactions")
    def delete_interactions(authorization: Optional[str] = Header(default=None)):
        user_id = get_user_id_from_header(authorization)
        if not user_id:
            return JSONResponse({"error": "Não autenticado."}, status_code=401)
        result = get_storage().clear_user_interactions(user_id)
        if not result["success"]:
            return JSONResponse({"error": result["error"]}, status_code=500)
        return {"problems": {}, "events": []}

    # ========== PROBLEMS ==========

    @app.get("/problems")
    def list_problems(difficulty: Optional[str] = Query(default=None)):
        problems = get_storage().get_all_problems(difficulty=difficulty)
        return {"success": True, "count": len(problems), "problems": problems}

    @app.post("/problems")
    def add_problem(data: Dict[str, Any]):
        description = data.get("description")
        sentences = data.get("sentences")
        conclusion = data.get("conclusion")
        if not description or not sentences or not conclusion:
            return JSONResponse(
                {"error": "Campos obrigatórios: description, sentences, conclusion"},
                status_code=400,
            )
        result = get_storage().add_problem(
            description=description,
            sentences=sentences,
            conclusion=conclusion,
            difficulty=data.get("difficulty", "medium"),
        )
        if not result["success"]:
            return JSONResponse({"error": result["error"]}, status_code=400)
        return JSONResponse(result, status_code=201)

    # ========== EXPERIMENTS ==========

    @app.get("/experiments")
    def list_experiments():
        experiments = get_storage().get_all_experiments()
        return {"success": True, "count": len(experiments), "experiments": experiments}

    @app.get("/experiments/full")
    def list_experiments_full():
        experiments = get_storage().get_all_experiments_full()
        return {"success": True, "count": len(experiments), "experiments": experiments}

    @app.get("/experiments/evaluate")
    def list_experiments_evaluate():
        experiments = get_storage().get_experiments_evaluation()
        return {"success": True, "count": len(experiments), "experiments": experiments}

    @app.post("/experiments")
    def save_experiment(document: Dict[str, Any]):
        result = get_storage().save_experiment_result(document)
        if not result["success"]:
            return JSONResponse(result, status_code=500)
        return JSONResponse(result, status_code=201)

    @app.post("/experiments/{filename}/evaluate")
    def evaluate_experiment(filename: str, data: Dict[str, Any]):
        evaluator = data.get("evaluator")
        clareza = data.get("clareza")
        justificativa = data.get("justificativa")
        consistencia = data.get("consistencia")
        if not evaluator or clareza is None or justificativa is None or consistencia is None:
            return JSONResponse({"success": False, "error": "Dados invalidos"}, status_code=400)
        result = get_storage().save_experiment_evaluation(
            filename, evaluator, clareza, justificativa, consistencia
        )
        if not result["success"]:
            return JSONResponse(result, status_code=400)
        return result

    @app.get("/experiments/{filename}")
    def get_experiment(filename: str):
        result = get_storage().get_experiment(filename)
        if not result["success"]:
            raise HTTPException(status_code=404, detail=result["error"])
        return result["data"]

    return app


app = create_app()
