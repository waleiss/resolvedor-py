import re
from typing import List
from pydantic import BaseModel, Field
from shared.contracts import (
    ExplainRequest,
    ExplanationResponse,
    StepExplanation,
)
from shared.llm_client import LLMClient

RULE_DEFINITIONS = {
    "Modus Ponens": "De uma implicação (A → B) e da afirmação do seu antecedente (A), concluímos o consequente (B).",
    "Modus Tollens": "De uma implicação (A → B) e da negação do consequente (¬B), concluímos a negação do antecedente (¬A).",
    "Silogismo Hipotético": "Encadeia duas implicações (A → B) e (B → C) para concluir (A → C).",
    "Silogismo Disjuntivo": "Dada uma disjunção (A ∨ B) e a negação de um dos termos (¬A), concluímos o outro termo (B).",
    "Conjunção": "A partir de duas fórmulas válidas A e B em linhas separadas, formamos a conjunção (A ∧ B).",
    "Simplificação": "De uma conjunção (A ∧ B), extraímos qualquer um de seus componentes isoladamente.",
    "Adição": "A partir de uma fórmula válida A, podemos formar a disjunção (A ∨ B) com qualquer fórmula B.",
    "Dupla Negação": "Equivalência entre ¬¬A e A.",
    "De Morgan": "Relaciona negação de conjunção/disjunção: ¬(A ∧ B) ≡ ¬A ∨ ¬B e ¬(A ∨ B) ≡ ¬A ∧ ¬B.",
    "Transposição": "Contrapositiva de uma implicação: (A → B) ≡ (¬B → ¬A).",
    "Implicação Material": "Reescreve uma implicação como disjunção: (A → B) ≡ (¬A ∨ B).",
    "Equivalência Material": "Expande a bi-implicação (A ↔ B) como (A → B) ∧ (B → A) ou (A ∧ B) ∨ (¬A ∧ ¬B).",
    "Comutatividade": "Inverte a ordem dos operandos em conjunções (A ∧ B ≡ B ∧ A) ou disjunções (A ∨ B ≡ B ∨ A).",
    "Associatividade": "Reagrupa parênteses em conjunções ou disjunções encadeadas.",
    "Distributividade": "Distribui ∧ sobre ∨ ou ∨ sobre ∧.",
    "Dilema Construtivo": "Combina (A → B), (C → D) e (A ∨ C) para concluir (B ∨ D).",
    "Exportação": "Equivalência entre ((A ∧ B) → C) e (A → (B → C)).",
}


class _LLMExplanationSchema(BaseModel):
    overview: str
    step_explanations: List[StepExplanation] = Field(default_factory=list)
    key_takeaways: List[str] = Field(default_factory=list)


class ExplainerService:
    """
    Agente Explicador (Slides 3 & 6):
    Apresenta, sob demanda do estudante, justificativas didáticas para as soluções
    propostas pelo Agente Resolvedor (tanto via Dedução Natural quanto via Consequência Lógica),
    adaptadas ao nível de domínio registrado no Modelador do Estudante.
    """

    def __init__(self, llm_client: LLMClient | None = None):
        self.llm = llm_client or LLMClient(
            provider_env="EXPLAINER_LLM_PROVIDER",
            model_env="EXPLAINER_LLM_MODEL",
            api_key_env="EXPLAINER_API_KEY",
            base_url_env="EXPLAINER_BASE_URL",
        )

    @staticmethod
    def _build_prompt(req: ExplainRequest) -> str:
        premises_fmt = "\n".join(f"({i + 1}) {p}" for i, p in enumerate(req.premises))
        steps_fmt = "\n".join(req.solution_steps) or "(ver resumo semântico)"
        semantic_fmt = str(req.semantic_summary) if req.semantic_summary else "(não aplicável)"
        question_fmt = req.question or "Explique passo a passo por que a solução proposta prova (ou refuta) o argumento."

        return f"""Você é o Agente Explicador de um Sistema Tutor Inteligente de Lógica Proposicional.
Seu papel é explicar, de forma clara e didática em português do Brasil, as justificativas da solução produzida pelo Agente Resolvedor.

Nível do estudante (Modelador): {req.student_level}
- iniciante: defina termos técnicos e explique cada regra/conectivo de forma acessível.
- intermediario: foque na estratégia e nas transições entre passos.
- avancado: seja conciso e enfatize propriedades formais (completude, contraexemplos, contradições).

Modo: {req.mode}
Premissas:
{premises_fmt}
Conclusão: {req.conclusion}

Passos da solução do Resolvedor:
{steps_fmt}

Resumo semântico (se aplicável):
{semantic_fmt}

Pergunta específica do estudante:
{question_fmt}
"""

    @staticmethod
    def _build_fallback_explanation(req: ExplainRequest) -> ExplanationResponse:
        step_explanations: List[StepExplanation] = []

        if req.mode == "syntactic":
            for idx, step in enumerate(req.solution_steps, start=1):
                matched_rule = "Regra de Inferência"
                definition = "Este passo combina fórmulas anteriores válidas para derivar uma nova fórmula preservando a verdade."
                for rule_name, rule_def in RULE_DEFINITIONS.items():
                    if rule_name.lower() in step.lower():
                        matched_rule = rule_name
                        definition = rule_def
                        break

                step_num_match = re.match(r"^\((\d+)\)", step.strip())
                step_ref = f"Passo {step_num_match.group(1)}" if step_num_match else f"Passo {idx}"
                step_explanations.append(
                    StepExplanation(
                        step_ref=step_ref,
                        explanation=f"{step.strip()} — {definition}",
                        concept_highlighted=matched_rule,
                    )
                )

            overview = (
                f"A prova sintática (Σ ⊢ {req.conclusion}) aplica regras de inferência e equivalência "
                f"em {len(step_explanations)} passo(s) a partir das {len(req.premises)} premissa(s), "
                "garantindo que cada fórmula derivada preserva a validade lógica até alcançar a conclusão."
            )
            takeaways = [
                "Cada linha derivada depende apenas de premissas ou linhas válidas anteriores.",
                "Se todas as premissas são verdadeiras, cada regra aplicada preserva a verdade até a conclusão.",
            ]
        else:
            summary = req.semantic_summary or {}
            is_valid = summary.get("is_valid")
            method_used = summary.get("method_used", "truth_table")
            verdict = summary.get("verdict", "")

            if method_used == "truth_table":
                overview = (
                    verdict
                    or f"A análise semântica por tabela-verdade verifica todas as interpretações possíveis "
                    f"para testar se Σ ⊨ {req.conclusion}."
                )
                step_explanations.append(
                    StepExplanation(
                        step_ref="Linhas Críticas",
                        explanation="Identificamos todas as valorações em que TODAS as premissas assumem valor V (linhas críticas).",
                        concept_highlighted="Modelo das Premissas",
                    )
                )
                step_explanations.append(
                    StepExplanation(
                        step_ref="Teste da Conclusão",
                        explanation=(
                            "Em todas as linhas críticas a conclusão também resultou V, logo não existe contraexemplo e o argumento é válido."
                            if is_valid
                            else "Existe ao menos uma linha crítica em que a conclusão é F (contraexemplo), provando que o argumento é inválido."
                        ),
                        concept_highlighted="Consequência Lógica (⊨)" if is_valid else "Contraexemplo Semântico",
                    )
                )
            else:
                overview = (
                    verdict
                    or f"A refutação semântica assume todas as premissas como V e a conclusão '{req.conclusion}' como F "
                    "para verificar se essa atribuição é consistente."
                )
                for idx, step in enumerate(req.solution_steps[:12], start=1):
                    step_explanations.append(
                        StepExplanation(
                            step_ref=f"Passo {idx}",
                            explanation=step,
                            concept_highlighted="Propagação Semântica",
                        )
                    )

            takeaways = [
                "Um argumento é semanticamente válido (Σ ⊨ α) se, e somente se, não existir valoração que torne todas as premissas V e a conclusão F.",
                "Um único contraexemplo é suficiente para provar a invalidade de um argumento.",
            ]

        return ExplanationResponse(
            success=True,
            mode=req.mode,
            overview=overview,
            step_explanations=step_explanations,
            key_takeaways=takeaways,
            provider="fallback",
            model="deterministic",
        )

    async def explain(self, req: ExplainRequest) -> ExplanationResponse:
        if not self.llm.is_configured():
            return self._build_fallback_explanation(req)

        try:
            parsed = await self.llm.generate_structured(
                prompt=self._build_prompt(req),
                schema=_LLMExplanationSchema,
                temperature=0.35,
            )
            return ExplanationResponse(
                success=True,
                mode=req.mode,
                overview=parsed.overview,
                step_explanations=parsed.step_explanations,
                key_takeaways=parsed.key_takeaways,
                provider=self.llm.provider,
                model=self.llm.model,
            )
        except Exception as err:
            print(f"[ExplainerService] Fallback ativado por erro na LLM: {err}")
            return self._build_fallback_explanation(req)
