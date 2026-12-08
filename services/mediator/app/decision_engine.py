from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional
from shared.contracts import PolyaStage
from .interpreter import InterpretedAction


@dataclass
class AgentExecutionPlan:
    agents_to_invoke: List[str] = field(default_factory=list)
    assistant_stage: Optional[PolyaStage] = None
    rationale: str = ""


class DecisionEngine:
    """
    Função 3 do Agente Mediador (Slides 7–8): DECISÃO.
    Seleciona o agente ou conjunto de agentes mais apropriado em função
    da intenção interpretada e do estado contextual do estudante/problema.
    """

    def decide(
        self, action: InterpretedAction, context: Dict[str, Any]
    ) -> AgentExecutionPlan:
        if action.intent in ("evaluate_syntactic", "evaluate_semantic"):
            return AgentExecutionPlan(
                agents_to_invoke=["evaluator", "diagnostician(if_errors)", "student_model"],
                rationale=(
                    "Submissão de solução: validar simbolicamente via Avaliador; "
                    "se houver passos inválidos, acionar Diagnosticador (LLM) e registrar no Modelador "
                    "(sem acionar Assistente automaticamente)."
                ),
            )

        if action.intent in ("solve_syntactic", "solve_semantic"):
            return AgentExecutionPlan(
                agents_to_invoke=["solver"],
                rationale="Solicitação direta de resolução simbólica pelo Resolvedor.",
            )

        if action.intent == "ask_explanation":
            return AgentExecutionPlan(
                agents_to_invoke=["solver", "explainer"],
                rationale=(
                    "Explicação sob demanda: obter solução de referência no Resolvedor "
                    "e gerar justificativas adaptadas ao nível do estudante via Explicador."
                ),
            )

        # Default: ask_help (Assistant selected strictly by interpreted Polya stage + context)
        stage: PolyaStage = action.inferred_stage or context.get("polya_stage") or "development"
        if not action.explicit_stage_cue and context.get("last_evaluation_errors"):
            diag_stage = (context.get("last_diagnosis") or {}).get("recommended_polya_stage")
            if diag_stage in ("comprehension", "planning", "development", "verification"):
                stage = diag_stage
            else:
                stage = "development"

        return AgentExecutionPlan(
            agents_to_invoke=["solver(private)", f"assistant:{stage}", "student_model"],
            assistant_stage=stage,
            rationale=(
                f"Estudante pediu ajuda ({action.pedagogical_signal}): acionar Agente Assistente "
                f"da etapa '{stage}' com solução privada do Resolvedor e erros/diagnóstico dos Raciocinadores."
            ),
        )
