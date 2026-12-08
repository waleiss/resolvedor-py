from datetime import datetime
from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field
from shared.llm_client import LLMClient
from .clients import ServiceClients


class LogicalStep(BaseModel):
    step_n: int = Field(description="Número sequencial do passo")
    expression_str: str = Field(description="Expressão lógica derivada")
    rule_name: str = Field(description="Nome da regra aplicada")
    refs: List[int] = Field(description="Referências das linhas utilizadas")


class LogicalSolution(BaseModel):
    passos: List[LogicalStep]


class EvaluationStepReview(BaseModel):
    step_n: int
    status: Literal["válido", "inválido"]
    rule_name: str
    refs: List[int]
    explanation: str


class StructuredEvaluation(BaseModel):
    summary: str
    step_reviews: List[EvaluationStepReview]
    optimization_notes: List[str] = Field(default_factory=list)


class AnalysisOutput(BaseModel):
    num_steps: int = Field(ge=0)
    num_valid_steps: int = Field(ge=0)
    num_invalid_steps: int = Field(ge=0)
    reaches_target_conclusion: bool
    is_fully_correct: bool
    error_type: Optional[
        Literal[
            "aplicação inválida de regra",
            "regra inexistente",
            "conclusão não alcançada",
            "uso incorreto de referência a linhas anteriores",
        ]
    ] = None


def _build_problem_payload(
    problem: str, sentences: List[str], conclusion: str, data: Dict[str, Any]
) -> Dict[str, Any]:
    timestamp_str = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    return {
        "problem_id": data.get("problem_id") or f"problem_{timestamp_str}",
        "description": problem,
        "sentences": sentences,
        "conclusion": conclusion,
        "difficulty": data.get("difficulty", "medium"),
    }


def _structured_evaluation_to_log(evaluation: StructuredEvaluation) -> List[str]:
    log = [
        "===== RESUMO =====",
        evaluation.summary,
        "",
        "===== AVALIAÇÃO PASSO A PASSO =====",
    ]
    for review in evaluation.step_reviews:
        refs_text = ", ".join(str(r) for r in review.refs) if review.refs else "nenhuma"
        icon = "✓" if review.status == "válido" else "✗"
        status_text = "VÁLIDO" if review.status == "válido" else "INVÁLIDO"
        log.extend(
            [
                f"{icon} Passo {review.step_n} ({status_text})",
                f"  Regra: {review.rule_name}",
                f"  Referências: {refs_text}",
                f"  Justificativa: {review.explanation}",
                "",
            ]
        )
    if evaluation.optimization_notes:
        log.append("===== OTIMIZAÇÕES =====")
        for note in evaluation.optimization_notes:
            log.append(f"- {note}")
    return log


class ExperimentPipelines:
    """Preserves Pipeline 1 (W -> LLM) and Pipeline 2 (LLM -> W) via microservices."""

    def __init__(self, clients: ServiceClients, llm_client: Optional[LLMClient] = None):
        self.clients = clients
        self.llm = llm_client or LLMClient(
            provider_env="PIPELINE_LLM_PROVIDER",
            model_env="PIPELINE_LLM_MODEL",
            api_key_env="GEMINI_API_KEY",
            default_model="gemini-2.5-flash",
        )

    async def run_pipeline1(self, data: Dict[str, Any]) -> Dict[str, Any]:
        sentences = data.get("sentences") or []
        conclusion = data.get("conclusion") or ""

        # 1. Symbolic Solver microservice
        solve_resp = await self.clients.request(
            "solver",
            "POST",
            "/solve/syntactic",
            json_body={"sentences": sentences, "conclusion": conclusion},
        )
        solve_resp.raise_for_status()
        solved = solve_resp.json()
        problem = solved["problem"]
        steps_raw = solved["steps"]

        # 2. LLM evaluation
        eval_prompt = (
            "Você é um especialista em lógica proposicional. Analise a prova abaixo passo a passo.\n"
            f"Problema:\n{problem}\n\nResolução apresentada:\n" + "\n".join(steps_raw)
        )
        parsed_eval = await self.llm.generate_structured(
            prompt=eval_prompt, schema=StructuredEvaluation, temperature=0.3
        )
        eval_log = _structured_evaluation_to_log(parsed_eval)

        timestamp = datetime.now()
        doc_id = f"solver_to_llm_{timestamp.strftime('%Y%m%d_%H%M%S')}"
        experiment_doc: Dict[str, Any] = {
            "_id": doc_id,
            "metadata": {"timestamp": timestamp.isoformat(), "pipeline": "solver_to_llm"},
            "problem": _build_problem_payload(problem, sentences, conclusion, data),
            "solver": {"type": "agent_w", "model": "solver"},
            "evaluator": {"type": "llm", "model": self.llm.model},
            "solver_output": {"success": True, "steps_raw": steps_raw},
            "evaluation_output": {"success": True, "log": eval_log},
        }

        try:
            analysis = await self.llm.generate_structured(
                prompt=f"Analise o experimento e classifique erros:\n{experiment_doc}",
                schema=AnalysisOutput,
                temperature=0.2,
            )
            experiment_doc["analysis"] = analysis.model_dump()
        except Exception:
            experiment_doc["analysis"] = None

        save_resp = await self.clients.request(
            "student_model", "POST", "/experiments", json_body=experiment_doc
        )
        save_data = save_resp.json() if save_resp.status_code in (200, 201) else {"success": False}
        return {
            "success": True,
            "experiment": experiment_doc,
            "saved_to": save_data.get("filename", doc_id),
        }

    async def run_pipeline2(self, data: Dict[str, Any]) -> Dict[str, Any]:
        sentences = data.get("sentences") or []
        conclusion = data.get("conclusion") or ""
        problem = "Problema: " + ", ".join(sentences) + f" ⊢ {conclusion}"
        sentences_fmt = "\n".join(f"{i + 1}. {s}" for i, s in enumerate(sentences))

        # 1. LLM solves
        solve_prompt = (
            "Resolva o problema de lógica proposicional passo a passo usando regras formais:\n"
            "Regras: Silogismo Disjuntivo, Modus Tollens, Equivalência Material, Modus Ponens, "
            "Silogismo Hipotético, Transposição, Associatividade, Comutatividade, Distributividade, "
            "De Morgan, Dilema Construtivo, Exportação, Implicação Material, Conjunção, "
            "Simplificação, Dupla Negação, Adição.\n"
            f"step_n deve iniciar em {len(sentences) + 1}.\n"
            f"Problema: {problem}\nPremissas:\n{sentences_fmt}\nConclusão: {conclusion}"
        )
        parsed_sol = await self.llm.generate_structured(
            prompt=solve_prompt, schema=LogicalSolution, temperature=0.4
        )
        inferences = [
            f"({p.step_n}) | {p.expression_str.strip()} | {p.rule_name.strip()} | {', '.join(map(str, p.refs))}"
            for p in parsed_sol.passos
        ]

        # 2. Symbolic Evaluator microservice
        eval_resp = await self.clients.request(
            "evaluator",
            "POST",
            "/evaluate/syntactic",
            json_body={
                "premises": sentences,
                "conclusion": conclusion,
                "inferences": inferences,
            },
        )
        eval_resp.raise_for_status()
        eval_data = eval_resp.json()

        timestamp = datetime.now()
        doc_id = f"llm_to_eval_{timestamp.strftime('%Y%m%d_%H%M%S')}"
        experiment_doc: Dict[str, Any] = {
            "_id": doc_id,
            "metadata": {"timestamp": timestamp.isoformat(), "pipeline": "llm_to_evaluator"},
            "problem": _build_problem_payload(problem, sentences, conclusion, data),
            "solver": {"type": "llm", "model": self.llm.model},
            "evaluator": {"type": "agent_w", "model": "evaluator"},
            "solver_output": {"success": True, "steps_raw": inferences},
            "evaluation_output": {
                "success": True,
                "raw_text": None,
                "log": eval_data.get("log") or [],
            },
        }

        try:
            analysis = await self.llm.generate_structured(
                prompt=f"Analise o experimento e classifique erros:\n{experiment_doc}",
                schema=AnalysisOutput,
                temperature=0.2,
            )
            experiment_doc["analysis"] = analysis.model_dump()
        except Exception:
            experiment_doc["analysis"] = None

        save_resp = await self.clients.request(
            "student_model", "POST", "/experiments", json_body=experiment_doc
        )
        save_data = save_resp.json() if save_resp.status_code in (200, 201) else {"success": False}
        return {
            "success": True,
            "experiment": experiment_doc,
            "saved_to": save_data.get("filename", doc_id),
        }
