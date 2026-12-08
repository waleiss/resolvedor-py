from typing import Any, Dict, List, Optional
from shared.contracts import PolyaStage, ReasoningMode, SemanticMethod
from .clients import ServiceClients
from .context_manager import ContextManager
from .decision_engine import DecisionEngine
from .interpreter import ActionInterpreter
from .submission_parser import parse_and_classify_submission


class MediatorCoordinator:
    """
    Função 4 do Agente Mediador (Slides 7–8): COORDENAÇÃO.
    Invoca os microserviços selecionados, combina resultados e controla o fluxo
    de interação entre Estudante, Agentes Raciocinadores e Agentes Assistentes.
    """

    def __init__(self, clients: ServiceClients):
        self.clients = clients
        self.interpreter = ActionInterpreter()
        self.context_manager = ContextManager(clients)
        self.decision_engine = DecisionEngine()

    async def solve_syntactic(self, sentences: List[str], conclusion: str) -> Dict[str, Any]:
        resp = await self.clients.request(
            "solver",
            "POST",
            "/solve/syntactic",
            json_body={"sentences": sentences, "conclusion": conclusion},
        )
        resp.raise_for_status()
        return resp.json()

    async def solve_semantic(
        self,
        sentences: List[str],
        conclusion: str,
        method: SemanticMethod = "auto",
    ) -> Dict[str, Any]:
        resp = await self.clients.request(
            "solver",
            "POST",
            "/solve/semantic",
            json_body={"sentences": sentences, "conclusion": conclusion, "method": method},
        )
        resp.raise_for_status()
        return resp.json()

    async def evaluate_syntactic(
        self,
        premises: List[str],
        conclusion: str,
        inferences: List[str],
        authorization: Optional[str] = None,
        problem_id: Optional[str] = None,
        problem_title: str = "",
        client_tag: str = "anon",
    ) -> Dict[str, Any]:
        user_id = await self.context_manager.resolve_authenticated_user_id(authorization)
        session_key = self.context_manager.build_session_key(
            user_id=user_id,
            problem_id=problem_id,
            premises=premises,
            conclusion=conclusion,
            client_tag=client_tag,
        )

        # 1. Symbolic Evaluator Agent
        eval_resp = await self.clients.request(
            "evaluator",
            "POST",
            "/evaluate/syntactic",
            json_body={
                "premises": premises,
                "conclusion": conclusion,
                "inferences": inferences,
            },
        )
        eval_resp.raise_for_status()
        eval_data = eval_resp.json()

        is_success = bool(eval_data.get("is_fully_correct", False))
        invalid_steps = eval_data.get("invalid_steps") or []
        eval_log = eval_data.get("log") or []

        # 2. If there are errors / unreached conclusion -> Diagnostician Agent (LLM)
        diagnosis: Optional[Dict[str, Any]] = None
        if not is_success:
            try:
                diag_resp = await self.clients.request(
                    "diagnostician",
                    "POST",
                    "/diagnose",
                    json_body={
                        "mode": "syntactic",
                        "premises": premises,
                        "conclusion": conclusion,
                        "invalid_steps": invalid_steps,
                        "evaluation_log": eval_log,
                        "student_attempt": "\n".join(inferences),
                    },
                )
                if diag_resp.status_code == 200:
                    diagnosis = diag_resp.json()
            except Exception:
                diagnosis = None

        # 3. Persist state + errors + diagnosis in Student Model (for on-demand Assistant later)
        student_update: Dict[str, Any] = {}
        try:
            sm_resp = await self.clients.request(
                "student_model",
                "POST",
                "/student-model/record-evaluation",
                json_body={
                    "session_key": session_key,
                    "user_id": user_id,
                    "problem_id": problem_id
                    or self.context_manager.build_problem_fingerprint(premises, conclusion),
                    "problem_title": problem_title or f"{', '.join(premises)} ⊢ {conclusion}",
                    "mode": "syntactic",
                    "is_success": is_success,
                    "student_attempt": "\n".join(inferences),
                    "evaluation_errors": [] if is_success else eval_log,
                    "invalid_steps": invalid_steps,
                    "rules_attempted": eval_data.get("rules_attempted") or [],
                    "diagnosis": diagnosis,
                },
            )
            if sm_resp.status_code == 200:
                student_update = sm_resp.json()
        except Exception:
            student_update = {}

        # Preserve `log` at top level for 100% compatibility with webapp/src/lib/Practice.svelte
        return {
            "log": eval_log,
            "is_fully_correct": is_success,
            "conclusion_reached": eval_data.get("conclusion_reached", False),
            "invalid_steps": invalid_steps,
            "diagnosis": diagnosis,
            "session_key": session_key,
            "session_state": student_update.get("session"),
        }

    async def evaluate_semantic(
        self,
        payload: Dict[str, Any],
        authorization: Optional[str] = None,
        problem_id: Optional[str] = None,
        problem_title: str = "",
        client_tag: str = "anon",
    ) -> Dict[str, Any]:
        premises = payload.get("premises") or []
        conclusion = payload.get("conclusion") or ""
        user_id = await self.context_manager.resolve_authenticated_user_id(authorization)
        session_key = self.context_manager.build_session_key(
            user_id=user_id,
            problem_id=problem_id,
            premises=premises,
            conclusion=conclusion,
            client_tag=client_tag,
        )

        # 1. Semantic Evaluator Agent
        eval_resp = await self.clients.request(
            "evaluator", "POST", "/evaluate/semantic", json_body=payload
        )
        eval_resp.raise_for_status()
        eval_data = eval_resp.json()

        is_success = bool(eval_data.get("is_fully_correct", False))
        invalid_steps = eval_data.get("invalid_steps") or []
        eval_log = eval_data.get("log") or []
        connectives_with_errors = eval_data.get("connectives_with_errors") or []

        # 2. If errors -> Diagnostician Agent
        diagnosis: Optional[Dict[str, Any]] = None
        if not is_success:
            try:
                diag_resp = await self.clients.request(
                    "diagnostician",
                    "POST",
                    "/diagnose",
                    json_body={
                        "mode": "semantic",
                        "premises": premises,
                        "conclusion": conclusion,
                        "invalid_steps": invalid_steps,
                        "evaluation_log": eval_log,
                        "student_attempt": "\n".join(payload.get("refutation_steps") or [])
                        or f"method={payload.get('method', 'truth_table')}, verdict={payload.get('student_verdict')}",
                        "connectives_with_errors": connectives_with_errors,
                    },
                )
                if diag_resp.status_code == 200:
                    diagnosis = diag_resp.json()
            except Exception:
                diagnosis = None

        # 3. Record in Student Model
        student_update: Dict[str, Any] = {}
        try:
            sm_resp = await self.clients.request(
                "student_model",
                "POST",
                "/student-model/record-evaluation",
                json_body={
                    "session_key": session_key,
                    "user_id": user_id,
                    "problem_id": problem_id
                    or self.context_manager.build_problem_fingerprint(premises, conclusion),
                    "problem_title": problem_title or f"{', '.join(premises)} ⊨ {conclusion}",
                    "mode": "semantic",
                    "is_success": is_success,
                    "student_attempt": "\n".join(payload.get("refutation_steps") or []),
                    "evaluation_errors": [] if is_success else eval_log,
                    "invalid_steps": invalid_steps,
                    "connectives_with_errors": connectives_with_errors,
                    "diagnosis": diagnosis,
                },
            )
            if sm_resp.status_code == 200:
                student_update = sm_resp.json()
        except Exception:
            student_update = {}

        return {
            **eval_data,
            "diagnosis": diagnosis,
            "session_key": session_key,
            "session_state": student_update.get("session"),
        }

    async def evaluate_auto(
        self,
        premises: List[str],
        conclusion: str,
        inferences: List[str],
        authorization: Optional[str] = None,
        problem_id: Optional[str] = None,
        problem_title: str = "",
        client_tag: str = "anon",
    ) -> Dict[str, Any]:
        """
        Interpreta automaticamente o conteúdo submetido em 'Sua Solução Final:'
        e redireciona para o Avaliador Sintático (Σ ⊢ α) ou Avaliador Semântico (Σ ⊨ α).
        """
        classified = parse_and_classify_submission(premises, conclusion, inferences)

        if classified.mode == "semantic" and classified.semantic_payload is not None:
            result = await self.evaluate_semantic(
                payload=classified.semantic_payload,
                authorization=authorization,
                problem_id=problem_id,
                problem_title=problem_title,
                client_tag=client_tag,
            )
            return {
                **result,
                "detected_mode": "semantic",
                "semantic_method": classified.semantic_method,
                "mediator_routing": {
                    "mode": "semantic",
                    "method": classified.semantic_method,
                    "reason": classified.detection_reason,
                },
            }

        result = await self.evaluate_syntactic(
            premises=premises,
            conclusion=conclusion,
            inferences=classified.syntactic_inferences,
            authorization=authorization,
            problem_id=problem_id,
            problem_title=problem_title,
            client_tag=client_tag,
        )
        return {
            **result,
            "detected_mode": "syntactic",
            "semantic_method": None,
            "mediator_routing": {
                "mode": "syntactic",
                "method": "natural_deduction",
                "reason": classified.detection_reason,
            },
        }

    async def handle_assistant_help(
        self,
        problem_title: str,
        premises: List[str],
        conclusion: str,
        user_message: str,
        history: List[Dict[str, Any]],
        last_attempt_solution: str = "",
        last_evaluation_errors: Optional[List[str]] = None,
        hint_number: int = 1,
        mode: Optional[ReasoningMode] = None,
        explicit_stage: Optional[PolyaStage] = None,
        authorization: Optional[str] = None,
        problem_id: Optional[str] = None,
        client_tag: str = "anon",
    ) -> Dict[str, Any]:
        """
        On-demand help flow:
        1. Contextualize via Student Model (pulls active mode, reasoning errors & diagnosis!)
        2. Interpret student message + context
        3. Decide which Polya Assistant Agent to invoke
        4. Coordinate Solver (private reference) + Assistant + Student Model
        """
        user_id = await self.context_manager.resolve_authenticated_user_id(authorization)
        session_key = self.context_manager.build_session_key(
            user_id=user_id,
            problem_id=problem_id,
            premises=premises,
            conclusion=conclusion,
            client_tag=client_tag,
        )

        # Step 1: Contextualization
        context = await self.context_manager.load_context(
            session_key=session_key,
            user_id=user_id,
            fallback_attempt=last_attempt_solution,
            fallback_errors=last_evaluation_errors,
        )

        session_mode = (context.get("session") or {}).get("mode")
        resolved_mode: ReasoningMode = (
            mode
            if mode in ("syntactic", "semantic")
            else (session_mode if session_mode in ("syntactic", "semantic") else "syntactic")
        )

        # Step 2: Interpretation
        interpreted = self.interpreter.interpret_chat_message(
            user_message=user_message,
            mode=resolved_mode,
            has_errors=bool(context["last_evaluation_errors"] or context["last_diagnosis"]),
            attempts_count=context["attempts_count"],
            solved=context["solved"],
            history=history,
            diagnosis=context["last_diagnosis"],
        )

        # Step 3: Decision
        plan = self.decision_engine.decide(interpreted, context)
        chosen_stage: PolyaStage = explicit_stage or plan.assistant_stage or "development"

        # Step 4a: Fetch private reference solution from Solver (NEVER returned to client!)
        reference_solution: Dict[str, Any] = {}
        try:
            if resolved_mode == "semantic":
                s_resp = await self.clients.request(
                    "solver",
                    "POST",
                    "/solve/semantic",
                    json_body={"sentences": premises, "conclusion": conclusion, "method": "auto"},
                )
            else:
                s_resp = await self.clients.request(
                    "solver",
                    "POST",
                    "/solve/syntactic",
                    json_body={"sentences": premises, "conclusion": conclusion},
                )
            if s_resp.status_code == 200:
                reference_solution = s_resp.json()
        except Exception:
            reference_solution = {}

        # Step 4b: Invoke selected Polya Assistant Agent
        assistant_resp = await self.clients.request(
            "assistant",
            "POST",
            f"/assist/{chosen_stage}",
            json_body={
                "stage": chosen_stage,
                "mode": resolved_mode,
                "problem_title": problem_title,
                "premises": premises,
                "conclusion": conclusion,
                "user_message": user_message,
                "history": history,
                "reference_solution": reference_solution,
                "last_attempt_solution": context["last_attempt_solution"],
                "last_evaluation_errors": context["last_evaluation_errors"],
                "last_diagnosis": context["last_diagnosis"],
                "student_model": context["student_model"],
                "hint_number": max(1, hint_number),
            },
        )
        assistant_resp.raise_for_status()
        assistant_data = assistant_resp.json()

        # Step 4c: Record hint event in Student Model
        try:
            await self.clients.request(
                "student_model",
                "POST",
                "/student-model/record-hint",
                json_body={
                    "session_key": session_key,
                    "user_id": user_id,
                    "problem_id": problem_id
                    or self.context_manager.build_problem_fingerprint(premises, conclusion),
                    "problem_title": problem_title,
                    "polya_stage": chosen_stage,
                    "hint_number": max(1, hint_number),
                },
            )
        except Exception:
            pass

        # Compatible with webapp GuideChatResponse (`reply`, `mode`, `provider`, `model`) + Mediator metadata
        return {
            "reply": assistant_data["reply"],
            "mode": assistant_data["mode"],
            "provider": assistant_data["provider"],
            "model": assistant_data["model"],
            "reasoning_mode": resolved_mode,
            "assistant_stage": assistant_data["stage"],
            "used_reasoning_errors": assistant_data.get("used_reasoning_errors", False),
            "mediator_decision": {
                "pedagogical_signal": interpreted.pedagogical_signal,
                "agents_invoked": plan.agents_to_invoke,
                "rationale": plan.rationale,
            },
        }

    async def explain_solution(
        self,
        premises: List[str],
        conclusion: str,
        mode: ReasoningMode = "syntactic",
        semantic_method: SemanticMethod = "auto",
        solution_steps: Optional[List[str]] = None,
        question: Optional[str] = None,
        authorization: Optional[str] = None,
    ) -> Dict[str, Any]:
        user_id = await self.context_manager.resolve_authenticated_user_id(authorization)
        student_level = "iniciante"
        if user_id:
            try:
                m_resp = await self.clients.request("student_model", "GET", f"/student-model/{user_id}")
                if m_resp.status_code == 200:
                    student_level = m_resp.json().get("skill_level", "iniciante")
            except Exception:
                pass

        steps = list(solution_steps or [])
        semantic_summary = None

        if not steps:
            if mode == "semantic":
                solved = await self.solve_semantic(premises, conclusion, method=semantic_method)
                steps = solved.get("log") or []
                semantic_summary = {
                    "is_valid": solved.get("is_valid"),
                    "method_used": solved.get("method_used"),
                    "verdict": solved.get("verdict"),
                    "counterexamples": solved.get("counterexamples", []),
                }
            else:
                solved = await self.solve_syntactic(premises, conclusion)
                steps = solved.get("steps") or []

        exp_resp = await self.clients.request(
            "explainer",
            "POST",
            "/explain",
            json_body={
                "mode": mode,
                "premises": premises,
                "conclusion": conclusion,
                "solution_steps": steps,
                "semantic_summary": semantic_summary,
                "student_level": student_level,
                "question": question,
            },
        )
        exp_resp.raise_for_status()
        return exp_resp.json()
