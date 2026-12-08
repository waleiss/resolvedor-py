from dataclasses import dataclass
from typing import Any, Dict, List, Literal, Optional
from shared.contracts import PolyaStage, ReasoningMode

IntentType = Literal[
    "evaluate_syntactic",
    "evaluate_semantic",
    "solve_syntactic",
    "solve_semantic",
    "ask_help",
    "ask_explanation",
]


@dataclass
class InterpretedAction:
    intent: IntentType
    mode: ReasoningMode
    pedagogical_signal: str
    inferred_stage: Optional[PolyaStage] = None
    explicit_stage_cue: bool = False


class ActionInterpreter:
    """
    Função 1 do Agente Mediador (Slides 7–8): INTERPRETAÇÃO.
    Identifica a intenção e o significado pedagógico da ação/mensagem do estudante,
    sempre considerando o histórico e o contexto (não apenas texto isolado).
    """

    COMPREHENSION_CUES = (
        "não entendi",
        "nao entendi",
        "o que significa",
        "enunciado",
        "qual é a conclusão",
        "qual e a conclusao",
        "quais são as premissas",
        "quais sao as premissas",
        "formato",
        "como escrever",
        "simbolo",
        "símbolo",
    )
    PLANNING_CUES = (
        "por onde começar",
        "por onde comecar",
        "estratégia",
        "estrategia",
        "plano",
        "qual regra",
        "que regra",
        "como começar",
        "como comecar",
        "qual método",
        "qual metodo",
    )
    VERIFICATION_CUES = (
        "verificar",
        "revisar",
        "conferir",
        "contraexemplo",
        "contra-exemplo",
        "linha crítica",
        "linha critica",
        "terminei",
        "está certo",
        "esta certo",
        "está completo",
        "esta completo",
        "veredito",
    )
    EXPLANATION_CUES = (
        "explique a solução",
        "explique a solucao",
        "justifique a prova",
        "por que esse passo do resolvedor",
        "explicar solução",
        "explicar solucao",
    )

    def interpret_chat_message(
        self,
        user_message: str,
        mode: ReasoningMode,
        has_errors: bool,
        attempts_count: int,
        solved: bool,
        history: List[Dict[str, Any]],
        diagnosis: Optional[Dict[str, Any]] = None,
    ) -> InterpretedAction:
        lower = user_message.lower().strip()

        # Explicit stage cues from student wording
        if any(cue in lower for cue in self.COMPREHENSION_CUES):
            return InterpretedAction(
                intent="ask_help",
                mode=mode,
                pedagogical_signal="dificuldade_de_compreensao",
                inferred_stage="comprehension",
                explicit_stage_cue=True,
            )

        if any(cue in lower for cue in self.VERIFICATION_CUES):
            return InterpretedAction(
                intent="ask_help",
                mode=mode,
                pedagogical_signal="duvida_de_verificacao",
                inferred_stage="verification",
                explicit_stage_cue=True,
            )

        if any(cue in lower for cue in self.PLANNING_CUES) and not has_errors:
            return InterpretedAction(
                intent="ask_help",
                mode=mode,
                pedagogical_signal="ausencia_de_estrategia",
                inferred_stage="planning",
                explicit_stage_cue=True,
            )

        # Contextual disambiguation (Slide 7 example: "Não sei como continuar")
        if has_errors:
            diag_stage = (diagnosis or {}).get("recommended_polya_stage")
            stage: PolyaStage = (
                diag_stage
                if diag_stage in ("comprehension", "planning", "development", "verification")
                else "development"
            )
            return InterpretedAction(
                intent="ask_help",
                mode=mode,
                pedagogical_signal="erro_durante_desenvolvimento",
                inferred_stage=stage,
                explicit_stage_cue=False,
            )

        if solved:
            return InterpretedAction(
                intent="ask_help",
                mode=mode,
                pedagogical_signal="revisao_pos_conclusao",
                inferred_stage="verification",
                explicit_stage_cue=False,
            )

        if attempts_count == 0 and len(history) <= 1:
            return InterpretedAction(
                intent="ask_help",
                mode=mode,
                pedagogical_signal="inicio_sem_estrategia",
                inferred_stage="planning",
                explicit_stage_cue=False,
            )

        return InterpretedAction(
            intent="ask_help",
            mode=mode,
            pedagogical_signal="apoio_em_desenvolvimento",
            inferred_stage="development",
            explicit_stage_cue=False,
        )

    def interpret_generic_action(
        self,
        action_type: Optional[str],
        mode: ReasoningMode,
        user_message: str,
        context: Dict[str, Any],
    ) -> InterpretedAction:
        if action_type in (
            "evaluate_syntactic",
            "evaluate_semantic",
            "solve_syntactic",
            "solve_semantic",
            "ask_explanation",
        ):
            return InterpretedAction(
                intent=action_type,
                mode="semantic" if "semantic" in action_type else mode,
                pedagogical_signal=f"acao_explicita:{action_type}",
            )

        lower = (user_message or "").lower()
        if any(cue in lower for cue in self.EXPLANATION_CUES):
            return InterpretedAction(
                intent="ask_explanation",
                mode=mode,
                pedagogical_signal="pedido_explicacao_sob_demanda",
            )

        return self.interpret_chat_message(
            user_message=user_message or "Preciso de ajuda",
            mode=mode,
            has_errors=bool(context.get("last_evaluation_errors")),
            attempts_count=int(context.get("attempts_count", 0)),
            solved=bool(context.get("solved", False)),
            history=context.get("history", []),
            diagnosis=context.get("last_diagnosis"),
        )
