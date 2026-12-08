from datetime import datetime
from typing import Any, Dict, List, Literal
from shared.contracts import (
    PolyaStage,
    ProblemSessionState,
    RecordEvaluationStateRequest,
    RecordHintStateRequest,
    SkillMastery,
    StudentCognitiveModel,
)


def _update_skill_entry(entry: Dict[str, Any], succeeded: bool) -> Dict[str, Any]:
    attempts = int(entry.get("attempts", 0)) + 1
    successes = int(entry.get("successes", 0)) + (1 if succeeded else 0)
    errors = int(entry.get("errors", 0)) + (0 if succeeded else 1)
    old_mastery = float(entry.get("mastery", 0.5))
    outcome = 1.0 if succeeded else 0.0
    # Exponential moving average bounded to [0.05, 0.99]
    new_mastery = round(max(0.05, min(0.99, 0.72 * old_mastery + 0.28 * outcome)), 3)
    return {
        "attempts": attempts,
        "successes": successes,
        "errors": errors,
        "mastery": new_mastery,
    }


def _compute_skill_level(model_doc: Dict[str, Any]) -> Literal["iniciante", "intermediario", "avancado"]:
    total_attempts = int(model_doc.get("total_attempts", 0))
    total_successes = int(model_doc.get("total_successes", 0))
    if total_attempts < 3:
        return "iniciante"

    ratio = total_successes / max(total_attempts, 1)
    all_skills = list((model_doc.get("syntactic_mastery") or {}).values()) + list(
        (model_doc.get("semantic_mastery") or {}).values()
    )
    avg_mastery = (
        sum(float(s.get("mastery", 0.5)) for s in all_skills) / len(all_skills)
        if all_skills
        else ratio
    )
    score = 0.5 * ratio + 0.5 * avg_mastery
    if total_successes >= 8 and score >= 0.78:
        return "avancado"
    if total_successes >= 3 and score >= 0.55:
        return "intermediario"
    return "iniciante"


def _infer_polya_stage_after_evaluation(
    req: RecordEvaluationStateRequest, previous_attempts: int
) -> PolyaStage:
    if req.is_success:
        return "verification"
    if req.diagnosis and req.diagnosis.get("recommended_polya_stage") in (
        "comprehension",
        "planning",
        "development",
        "verification",
    ):
        return req.diagnosis["recommended_polya_stage"]

    error_codes = {str(s.get("error_code") or "") for s in req.invalid_steps}
    if error_codes & {"invalid_format", "syntax_error", "empty_submission", "missing_atoms"}:
        return "comprehension"
    if previous_attempts == 0 and error_codes & {"unknown_rule", "incomplete_truth_table"}:
        return "planning"
    if error_codes & {"wrong_verdict", "invalid_counterexample"} and len(req.invalid_steps) <= 1:
        return "verification"
    return "development"


class CognitiveModelService:
    """
    Implements the Student Modeler (Modelador do Estudante) from Slide 6.
    Tracks cognitive mastery by rule/connective, recurring misconceptions,
    and live problem-solving session state (Polya stage + reasoning errors).
    """

    def __init__(self, db):
        self.models_col = db["student_models"]
        self.sessions_col = db["problem_sessions"]
        self.models_col.create_index([("user_id", 1)], unique=True)
        self.sessions_col.create_index([("session_key", 1)], unique=True)
        self.sessions_col.create_index([("user_id", 1), ("updated_at", -1)])

    def get_student_model(self, user_id: str) -> StudentCognitiveModel:
        doc = self.models_col.find_one({"user_id": user_id})
        if not doc:
            return StudentCognitiveModel(
                user_id=user_id,
                updated_at=datetime.now().isoformat(),
            )
        return StudentCognitiveModel(
            user_id=doc["user_id"],
            skill_level=doc.get("skill_level", "iniciante"),
            total_attempts=int(doc.get("total_attempts", 0)),
            total_successes=int(doc.get("total_successes", 0)),
            total_errors=int(doc.get("total_errors", 0)),
            total_hints=int(doc.get("total_hints", 0)),
            syntactic_mastery={
                k: SkillMastery(**v)
                for k, v in (doc.get("syntactic_mastery") or {}).items()
            },
            semantic_mastery={
                k: SkillMastery(**v)
                for k, v in (doc.get("semantic_mastery") or {}).items()
            },
            recurring_misconceptions=dict(doc.get("recurring_misconceptions") or {}),
            updated_at=str(doc.get("updated_at", "")),
        )

    def get_session(self, session_key: str) -> ProblemSessionState:
        doc = self.sessions_col.find_one({"session_key": session_key})
        if not doc:
            return ProblemSessionState(
                session_key=session_key,
                problem_id="unknown",
                updated_at=datetime.now().isoformat(),
            )
        doc_copy = dict(doc)
        doc_copy.pop("_id", None)
        return ProblemSessionState(**doc_copy)

    def record_evaluation(
        self, req: RecordEvaluationStateRequest
    ) -> Dict[str, Any]:
        now_iso = datetime.now().isoformat()

        # 1. Update live Problem Session
        existing_session = self.sessions_col.find_one({"session_key": req.session_key}) or {}
        prev_attempts = int(existing_session.get("attempts_count", 0))
        next_stage = _infer_polya_stage_after_evaluation(req, prev_attempts)

        session_doc = {
            "session_key": req.session_key,
            "user_id": req.user_id,
            "problem_id": req.problem_id,
            "problem_title": req.problem_title or existing_session.get("problem_title", ""),
            "mode": req.mode,
            "polya_stage": next_stage,
            "attempts_count": prev_attempts + 1,
            "hints_count": int(existing_session.get("hints_count", 0)),
            "last_attempt_solution": "" if req.is_success else req.student_attempt,
            "last_evaluation_errors": [] if req.is_success else req.evaluation_errors,
            "last_invalid_steps": [] if req.is_success else req.invalid_steps,
            "last_diagnosis": None if req.is_success else req.diagnosis,
            "solved": bool(req.is_success or existing_session.get("solved", False)),
            "updated_at": now_iso,
        }
        self.sessions_col.update_one(
            {"session_key": req.session_key},
            {"$set": session_doc},
            upsert=True,
        )

        # 2. Update persistent Student Cognitive Model (when user_id is present)
        student_model_dict = None
        if req.user_id:
            existing_model = self.models_col.find_one({"user_id": req.user_id}) or {
                "user_id": req.user_id,
                "skill_level": "iniciante",
                "total_attempts": 0,
                "total_successes": 0,
                "total_errors": 0,
                "total_hints": 0,
                "syntactic_mastery": {},
                "semantic_mastery": {},
                "recurring_misconceptions": {},
            }

            existing_model["total_attempts"] = int(existing_model.get("total_attempts", 0)) + 1
            if req.is_success:
                existing_model["total_successes"] = int(existing_model.get("total_successes", 0)) + 1
            else:
                existing_model["total_errors"] = int(existing_model.get("total_errors", 0)) + 1

            # Update syntactic mastery per rule
            if req.mode == "syntactic":
                syn = dict(existing_model.get("syntactic_mastery") or {})
                invalid_rules = {
                    str(s.get("rule_name"))
                    for s in req.invalid_steps
                    if s.get("rule_name")
                }
                for rule_name in req.rules_attempted:
                    rule_succeeded = rule_name not in invalid_rules
                    syn[rule_name] = _update_skill_entry(
                        syn.get(rule_name, {}), succeeded=rule_succeeded
                    )
                existing_model["syntactic_mastery"] = syn
            else:
                sem = dict(existing_model.get("semantic_mastery") or {})
                if req.is_success:
                    sem["Consequência Lógica (⊨)"] = _update_skill_entry(
                        sem.get("Consequência Lógica (⊨)", {}), succeeded=True
                    )
                else:
                    targets = req.connectives_with_errors or ["Consequência Lógica (⊨)"]
                    for conn in targets:
                        sem[conn] = _update_skill_entry(sem.get(conn, {}), succeeded=False)
                existing_model["semantic_mastery"] = sem

            # Track recurring misconceptions from Diagnostician
            misconceptions = dict(existing_model.get("recurring_misconceptions") or {})
            if req.diagnosis and not req.is_success:
                primary = str(req.diagnosis.get("primary_error_type") or "").strip()
                if primary:
                    misconceptions[primary] = int(misconceptions.get(primary, 0)) + 1
            existing_model["recurring_misconceptions"] = misconceptions

            existing_model["skill_level"] = _compute_skill_level(existing_model)
            existing_model["updated_at"] = now_iso

            self.models_col.update_one(
                {"user_id": req.user_id},
                {"$set": {k: v for k, v in existing_model.items() if k != "_id"}},
                upsert=True,
            )
            student_model_dict = self.get_student_model(req.user_id).model_dump()

        return {
            "session": session_doc,
            "student_model": student_model_dict,
        }

    def record_hint(self, req: RecordHintStateRequest) -> Dict[str, Any]:
        now_iso = datetime.now().isoformat()
        existing_session = self.sessions_col.find_one({"session_key": req.session_key}) or {}

        session_update = {
            "session_key": req.session_key,
            "user_id": req.user_id or existing_session.get("user_id"),
            "problem_id": req.problem_id,
            "problem_title": req.problem_title or existing_session.get("problem_title", ""),
            "polya_stage": req.polya_stage,
            "hints_count": max(int(existing_session.get("hints_count", 0)) + 1, req.hint_number),
            "updated_at": now_iso,
        }
        self.sessions_col.update_one(
            {"session_key": req.session_key},
            {"$set": session_update},
            upsert=True,
        )

        if req.user_id:
            self.models_col.update_one(
                {"user_id": req.user_id},
                {
                    "$inc": {"total_hints": 1},
                    "$set": {"updated_at": now_iso},
                    "$setOnInsert": {
                        "user_id": req.user_id,
                        "skill_level": "iniciante",
                        "total_attempts": 0,
                        "total_successes": 0,
                        "total_errors": 0,
                        "syntactic_mastery": {},
                        "semantic_mastery": {},
                        "recurring_misconceptions": {},
                    },
                },
                upsert=True,
            )

        return {"session": self.get_session(req.session_key).model_dump()}
