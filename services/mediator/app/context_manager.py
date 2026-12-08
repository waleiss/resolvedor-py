import hashlib
from typing import Any, Dict, List, Optional
from .clients import ServiceClients


class ContextManager:
    """
    Função 2 do Agente Mediador (Slides 7–8): CONTEXTUALIZAÇÃO.
    Recupera o estado atual do problema (problem_sessions) e do estudante
    (student_models) a partir do Modelador do Estudante.
    """

    def __init__(self, clients: ServiceClients):
        self.clients = clients

    @staticmethod
    def build_problem_fingerprint(premises: List[str], conclusion: str) -> str:
        raw = "|".join(p.strip() for p in premises) + "=>" + conclusion.strip()
        return hashlib.sha1(raw.encode("utf-8")).hexdigest()[:12]

    def build_session_key(
        self,
        user_id: Optional[str],
        problem_id: Optional[str],
        premises: List[str],
        conclusion: str,
        client_tag: str = "anon",
    ) -> str:
        actor = f"user:{user_id}" if user_id else f"anon:{client_tag}"
        pid = problem_id or f"fp:{self.build_problem_fingerprint(premises, conclusion)}"
        return f"{actor}:{pid}"

    async def resolve_authenticated_user_id(
        self, authorization: Optional[str]
    ) -> Optional[str]:
        if not authorization:
            return None
        try:
            resp = await self.clients.request(
                "student_model",
                "GET",
                "/auth/me",
                headers={"Authorization": authorization},
            )
            if resp.status_code == 200:
                user = (resp.json() or {}).get("user") or {}
                return user.get("id")
        except Exception:
            return None
        return None

    async def load_context(
        self,
        session_key: str,
        user_id: Optional[str],
        fallback_attempt: str = "",
        fallback_errors: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        session_data: Dict[str, Any] = {}
        student_model: Optional[Dict[str, Any]] = None

        try:
            sess_resp = await self.clients.request(
                "student_model", "GET", f"/sessions/{session_key}"
            )
            if sess_resp.status_code == 200:
                session_data = sess_resp.json()
        except Exception:
            session_data = {}

        if user_id:
            try:
                model_resp = await self.clients.request(
                    "student_model", "GET", f"/student-model/{user_id}"
                )
                if model_resp.status_code == 200:
                    student_model = model_resp.json()
            except Exception:
                student_model = None

        # Merge server-stored reasoning errors with any errors passed by the UI
        stored_errors = session_data.get("last_evaluation_errors") or []
        merged_errors = stored_errors if stored_errors else list(fallback_errors or [])
        merged_attempt = (
            session_data.get("last_attempt_solution") or fallback_attempt or ""
        )

        return {
            "session_key": session_key,
            "user_id": user_id,
            "session": session_data,
            "student_model": student_model,
            "attempts_count": int(session_data.get("attempts_count", 0)),
            "hints_count": int(session_data.get("hints_count", 0)),
            "polya_stage": session_data.get("polya_stage", "comprehension"),
            "solved": bool(session_data.get("solved", False)),
            "last_attempt_solution": merged_attempt,
            "last_evaluation_errors": merged_errors,
            "last_invalid_steps": session_data.get("last_invalid_steps") or [],
            "last_diagnosis": session_data.get("last_diagnosis"),
        }
