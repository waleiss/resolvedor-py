from typing import Any, Dict, Optional
import httpx
from fastapi import FastAPI, Header, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from shared.contracts import (
    DiagnoseRequest,
    MediatorActionRequest,
    SemanticEvaluateRequest,
    SemanticSolveRequest,
)
from .clients import ServiceClients
from .coordinator import MediatorCoordinator
from .pipelines import ExperimentPipelines


def create_app(clients: Optional[ServiceClients] = None) -> FastAPI:
    app = FastAPI(
        title="STI Mediator Agent (Agente Mediador & API Gateway)",
        description=(
            "Orquestrador multiagente central da Arquitetura Conceitual do STI Neuro-Simbólico "
            "(Interpretação, Contextualização, Decisão e Coordenação). "
            "Mantém 100% de compatibilidade com a interface web existente na porta 3001."
        ),
        version="2.0.0",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    svc_clients = clients or ServiceClients()
    coordinator = MediatorCoordinator(svc_clients)
    pipelines = ExperimentPipelines(svc_clients)

    def _client_tag(request: Request) -> str:
        forwarded = request.headers.get("X-Session-Id") or (
            request.client.host if request.client else "local"
        )
        return str(forwarded)

    async def _proxy_student_model(
        method: str,
        path: str,
        body: Optional[Dict[str, Any]] = None,
        params: Optional[Dict[str, Any]] = None,
        authorization: Optional[str] = None,
    ) -> JSONResponse:
        headers = {"Authorization": authorization} if authorization else None
        try:
            resp = await svc_clients.request(
                "student_model", method, path, json_body=body, params=params, headers=headers
            )
            content = (
                resp.json()
                if resp.headers.get("content-type", "").startswith("application/json")
                else {"raw": resp.text}
            )
            return JSONResponse(content=content, status_code=resp.status_code)
        except Exception as err:
            return JSONResponse(
                content={"error": f"Erro ao comunicar com student-model-service: {err}"},
                status_code=502,
            )

    # ==================== HEALTH ====================

    @app.get("/health")
    async def health():
        downstream = await svc_clients.check_all_health()
        all_ok = all(item.get("ok") for item in downstream.values())
        return {
            "status": "ok" if all_ok else "degraded",
            "service": "mediator",
            "agents": downstream,
        }

    # ==================== SYNTACTIC ROUTES (100% WEBAPP COMPATIBLE) ====================

    @app.post("/solvejson")
    async def solve_problem_json(data: Dict[str, Any]):
        sentences = data.get("sentences") or []
        conclusion = str(data.get("conclusion") or "").strip()
        if not sentences or not conclusion:
            return JSONResponse({"error": "Sentenças e conclusão são obrigatórios"}, status_code=400)
        try:
            result = await coordinator.solve_syntactic(sentences, conclusion)
            return {"log": result["log"], "steps": result["steps"], "conclusion_reached": result["conclusion_reached"]}
        except httpx.HTTPStatusError as err:
            return JSONResponse({"error": err.response.text}, status_code=err.response.status_code)
        except Exception as err:
            return JSONResponse({"error": str(err)}, status_code=500)

    @app.post("/evaluatejson")
    async def evaluate_inferences_json(
        data: Dict[str, Any],
        request: Request,
        authorization: Optional[str] = Header(default=None),
    ):
        premises = data.get("premises") or []
        conclusion = str(data.get("conclusion") or "").strip()
        inferences = data.get("inferences") or []
        if not premises or not inferences or not conclusion:
            return JSONResponse(
                {"error": "Premissas, conclusão e inferências são obrigatórias"},
                status_code=400,
            )
        try:
            result = await coordinator.evaluate_auto(
                premises=premises,
                conclusion=conclusion,
                inferences=inferences,
                authorization=authorization,
                problem_id=data.get("problemId") or data.get("problem_id"),
                problem_title=str(data.get("problemTitle") or ""),
                client_tag=_client_tag(request),
            )
            return result
        except httpx.HTTPStatusError as err:
            return JSONResponse({"error": err.response.text}, status_code=err.response.status_code)
        except Exception as err:
            return JSONResponse({"error": str(err)}, status_code=500)

    # ==================== NEW SEMANTIC ROUTES (Σ ⊨ α — SLIDE 4) ====================

    @app.post("/semantic/solve")
    async def solve_semantic_endpoint(payload: SemanticSolveRequest):
        try:
            return await coordinator.solve_semantic(
                sentences=payload.sentences,
                conclusion=payload.conclusion,
                method=payload.method,
            )
        except httpx.HTTPStatusError as err:
            return JSONResponse({"error": err.response.text}, status_code=err.response.status_code)
        except Exception as err:
            return JSONResponse({"error": str(err)}, status_code=500)

    @app.post("/semantic/evaluate")
    async def evaluate_semantic_endpoint(
        payload: SemanticEvaluateRequest,
        request: Request,
        authorization: Optional[str] = Header(default=None),
    ):
        try:
            return await coordinator.evaluate_semantic(
                payload=payload.model_dump(),
                authorization=authorization,
                client_tag=_client_tag(request),
            )
        except httpx.HTTPStatusError as err:
            return JSONResponse({"error": err.response.text}, status_code=err.response.status_code)
        except Exception as err:
            return JSONResponse({"error": str(err)}, status_code=500)

    # ==================== ASSISTANTS ON DEMAND (WEBAPP /guide/chat + /assistant/chat) ====================

    @app.post("/guide/chat")
    @app.post("/assistant/chat")
    async def guide_agent_chat(
        data: Dict[str, Any],
        request: Request,
        authorization: Optional[str] = Header(default=None),
    ):
        user_message = str(data.get("userMessage") or data.get("user_message") or "").strip()
        problem_title = str(data.get("problemTitle") or data.get("problem_title") or "Desafio de Lógica").strip()
        premises = data.get("premises") or []
        conclusion = str(data.get("conclusion") or "").strip()
        history = data.get("history") or []
        last_attempt_solution = str(data.get("lastAttemptSolution") or data.get("last_attempt_solution") or "")
        last_evaluation_errors = data.get("lastEvaluationErrors") or data.get("last_evaluation_errors") or []
        hint_number = int(data.get("hintNumber") or data.get("hint_number") or 1)
        raw_mode = str(data.get("mode") or "").strip().lower()
        mode = (
            raw_mode
            if raw_mode in ("syntactic", "semantic")
            else None
        )
        explicit_stage = data.get("stage")
        if explicit_stage not in ("comprehension", "planning", "development", "verification"):
            explicit_stage = None

        if not user_message:
            return JSONResponse(
                {"error": "Envie uma mensagem ou dúvida para o Agente Guia."},
                status_code=400,
            )
        if not isinstance(premises, list) or len(premises) == 0 or not conclusion:
            return JSONResponse(
                {"error": "Premissas e conclusão do desafio são obrigatórias."},
                status_code=400,
            )

        try:
            return await coordinator.handle_assistant_help(
                problem_title=problem_title,
                premises=[str(p) for p in premises],
                conclusion=conclusion,
                user_message=user_message,
                history=history if isinstance(history, list) else [],
                last_attempt_solution=last_attempt_solution,
                last_evaluation_errors=(
                    [str(e) for e in last_evaluation_errors]
                    if isinstance(last_evaluation_errors, list)
                    else []
                ),
                hint_number=max(1, hint_number),
                mode=mode,
                explicit_stage=explicit_stage,
                authorization=authorization,
                problem_id=data.get("problemId") or data.get("problem_id"),
                client_tag=_client_tag(request),
            )
        except Exception as err:
            return JSONResponse(
                {"error": f"Erro interno ao gerar dica do Agente Assistente: {err}"},
                status_code=500,
            )

    # ==================== EXPLAINER & DIAGNOSTICIAN ON DEMAND ====================

    @app.post("/explain")
    async def explain_endpoint(
        data: Dict[str, Any],
        authorization: Optional[str] = Header(default=None),
    ):
        premises = data.get("premises") or data.get("sentences") or []
        conclusion = str(data.get("conclusion") or "").strip()
        if not premises or not conclusion:
            return JSONResponse(
                {"error": "Premissas e conclusão são obrigatórias para explicação."},
                status_code=400,
            )
        mode = "semantic" if str(data.get("mode", "syntactic")).lower() == "semantic" else "syntactic"
        semantic_method = data.get("method", "auto")
        try:
            return await coordinator.explain_solution(
                premises=premises,
                conclusion=conclusion,
                mode=mode,
                semantic_method=semantic_method,
                solution_steps=data.get("solution_steps"),
                question=data.get("question"),
                authorization=authorization,
            )
        except Exception as err:
            return JSONResponse({"error": str(err)}, status_code=500)

    @app.post("/diagnose")
    async def diagnose_endpoint(payload: DiagnoseRequest):
        try:
            resp = await svc_clients.request(
                "diagnostician", "POST", "/diagnose", json_body=payload.model_dump()
            )
            resp.raise_for_status()
            return resp.json()
        except Exception as err:
            return JSONResponse({"error": str(err)}, status_code=500)

    # ==================== STUDENT MODEL ROUTES ====================

    @app.get("/student-model/me")
    async def get_my_student_model(authorization: Optional[str] = Header(default=None)):
        user_id = await coordinator.context_manager.resolve_authenticated_user_id(authorization)
        if not user_id:
            return JSONResponse({"error": "Não autenticado."}, status_code=401)
        return await _proxy_student_model("GET", f"/student-model/{user_id}")

    @app.get("/student-model/{user_id}")
    async def get_student_model_by_id(user_id: str):
        return await _proxy_student_model("GET", f"/student-model/{user_id}")

    # ==================== UNIFIED MEDIATOR EVENT ACTION ====================

    @app.post("/mediator/action")
    async def mediator_action(
        payload: MediatorActionRequest,
        request: Request,
        authorization: Optional[str] = Header(default=None),
    ):
        user_id = await coordinator.context_manager.resolve_authenticated_user_id(authorization)
        session_key = coordinator.context_manager.build_session_key(
            user_id=user_id,
            problem_id=payload.problem_id,
            premises=payload.premises,
            conclusion=payload.conclusion,
            client_tag=_client_tag(request),
        )
        ctx = await coordinator.context_manager.load_context(session_key, user_id)
        interpreted = coordinator.interpreter.interpret_generic_action(
            action_type=payload.action_type,
            mode=payload.mode,
            user_message=payload.user_message,
            context=ctx,
        )
        plan = coordinator.decision_engine.decide(interpreted, ctx)

        if interpreted.intent == "solve_syntactic":
            result = await coordinator.solve_syntactic(payload.premises, payload.conclusion)
        elif interpreted.intent == "solve_semantic":
            result = await coordinator.solve_semantic(
                payload.premises, payload.conclusion, method=payload.payload.get("method", "auto")
            )
        elif interpreted.intent == "evaluate_syntactic":
            result = await coordinator.evaluate_syntactic(
                premises=payload.premises,
                conclusion=payload.conclusion,
                inferences=payload.payload.get("inferences") or [],
                authorization=authorization,
                problem_id=payload.problem_id,
                problem_title=payload.problem_title,
                client_tag=_client_tag(request),
            )
        elif interpreted.intent == "evaluate_semantic":
            eval_body = {
                "premises": payload.premises,
                "conclusion": payload.conclusion,
                **payload.payload,
            }
            result = await coordinator.evaluate_semantic(
                payload=eval_body,
                authorization=authorization,
                problem_id=payload.problem_id,
                problem_title=payload.problem_title,
                client_tag=_client_tag(request),
            )
        elif interpreted.intent == "ask_explanation":
            result = await coordinator.explain_solution(
                premises=payload.premises,
                conclusion=payload.conclusion,
                mode=interpreted.mode,
                question=payload.user_message or None,
                authorization=authorization,
            )
        else:
            result = await coordinator.handle_assistant_help(
                problem_title=payload.problem_title,
                premises=payload.premises,
                conclusion=payload.conclusion,
                user_message=payload.user_message or "Preciso de ajuda",
                history=payload.payload.get("history") or [],
                mode=interpreted.mode,
                authorization=authorization,
                problem_id=payload.problem_id,
                client_tag=_client_tag(request),
            )

        return {
            "intent": interpreted.intent,
            "pedagogical_signal": interpreted.pedagogical_signal,
            "decision": {
                "agents_to_invoke": plan.agents_to_invoke,
                "assistant_stage": plan.assistant_stage,
                "rationale": plan.rationale,
            },
            "result": result,
        }

    # ==================== LEGACY EXPERIMENT PIPELINES ====================

    @app.post("/pipeline1")
    async def solver_to_llm(data: Dict[str, Any]):
        if not data.get("sentences") or not data.get("conclusion"):
            return JSONResponse({"error": "Sentenças e conclusão são obrigatórios"}, status_code=400)
        try:
            return await pipelines.run_pipeline1(data)
        except Exception as err:
            return JSONResponse({"error": str(err)}, status_code=500)

    @app.post("/pipeline2")
    async def llm_to_evaluator(data: Dict[str, Any]):
        if not data.get("sentences") or not data.get("conclusion"):
            return JSONResponse({"error": "Sentenças e conclusão são obrigatórios"}, status_code=400)
        try:
            return await pipelines.run_pipeline2(data)
        except Exception as err:
            return JSONResponse({"error": str(err)}, status_code=500)

    # ==================== AUTH / INTERACTIONS / PROBLEMS / EXPERIMENTS PROXY ====================

    @app.post("/auth/register")
    async def register_user(data: Dict[str, Any]):
        return await _proxy_student_model("POST", "/auth/register", body=data)

    @app.post("/auth/login")
    async def login_user(data: Dict[str, Any]):
        return await _proxy_student_model("POST", "/auth/login", body=data)

    @app.get("/auth/me")
    async def get_me(authorization: Optional[str] = Header(default=None)):
        return await _proxy_student_model("GET", "/auth/me", authorization=authorization)

    @app.put("/auth/profile")
    async def update_profile(data: Dict[str, Any], authorization: Optional[str] = Header(default=None)):
        return await _proxy_student_model("PUT", "/auth/profile", body=data, authorization=authorization)

    @app.put("/auth/password")
    async def update_password(data: Dict[str, Any], authorization: Optional[str] = Header(default=None)):
        return await _proxy_student_model("PUT", "/auth/password", body=data, authorization=authorization)

    @app.get("/interactions")
    async def list_interactions(authorization: Optional[str] = Header(default=None)):
        return await _proxy_student_model("GET", "/interactions", authorization=authorization)

    @app.post("/interactions")
    async def create_interaction(data: Dict[str, Any], authorization: Optional[str] = Header(default=None)):
        return await _proxy_student_model("POST", "/interactions", body=data, authorization=authorization)

    @app.delete("/interactions")
    async def delete_interactions(authorization: Optional[str] = Header(default=None)):
        return await _proxy_student_model("DELETE", "/interactions", authorization=authorization)

    @app.get("/problems")
    async def list_problems(difficulty: Optional[str] = Query(default=None)):
        params = {"difficulty": difficulty} if difficulty else None
        return await _proxy_student_model("GET", "/problems", params=params)

    @app.post("/problems")
    async def add_problem(data: Dict[str, Any]):
        return await _proxy_student_model("POST", "/problems", body=data)

    @app.get("/experiments")
    async def list_experiments():
        return await _proxy_student_model("GET", "/experiments")

    @app.get("/experiments/full")
    async def list_experiments_full():
        return await _proxy_student_model("GET", "/experiments/full")

    @app.get("/experiments/evaluate")
    async def list_experiments_evaluate():
        return await _proxy_student_model("GET", "/experiments/evaluate")

    @app.post("/experiments/{filename}/evaluate")
    async def evaluate_experiment(filename: str, data: Dict[str, Any]):
        return await _proxy_student_model("POST", f"/experiments/{filename}/evaluate", body=data)

    @app.get("/experiments/{filename}")
    async def get_experiment(filename: str):
        return await _proxy_student_model("GET", f"/experiments/{filename}")

    return app


app = create_app()
