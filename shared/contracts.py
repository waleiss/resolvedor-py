from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field

ReasoningMode = Literal["syntactic", "semantic"]
PolyaStage = Literal["comprehension", "planning", "development", "verification"]
SemanticMethod = Literal["truth_table", "refutation", "auto"]


# ==================== SOLVER CONTRACTS ====================


class SyntacticSolveRequest(BaseModel):
    sentences: List[str] = Field(min_length=1)
    conclusion: str = Field(min_length=1)


class SyntacticSolveResponse(BaseModel):
    success: bool
    problem: str
    log: List[str]
    steps: List[str]
    rules_used: List[str] = Field(default_factory=list)
    conclusion_reached: bool


class TruthTableRow(BaseModel):
    row_index: int
    valuation: Dict[str, bool]
    premise_values: Dict[str, bool]
    conclusion_value: bool
    all_premises_true: bool
    is_counterexample: bool


class RefutationStep(BaseModel):
    step_n: int
    formula: str
    assigned_value: bool
    justification: str
    branch: str = "principal"
    refs: List[int] = Field(default_factory=list)


class SemanticSolveRequest(BaseModel):
    sentences: List[str] = Field(min_length=1)
    conclusion: str = Field(min_length=1)
    method: SemanticMethod = "auto"


class SemanticSolveResponse(BaseModel):
    success: bool
    problem: str
    method_used: Literal["truth_table", "refutation"]
    atoms: List[str]
    is_valid: bool
    verdict: str
    counterexamples: List[Dict[str, bool]] = Field(default_factory=list)
    critical_row_indices: List[int] = Field(default_factory=list)
    truth_table: List[TruthTableRow] = Field(default_factory=list)
    refutation_steps: List[RefutationStep] = Field(default_factory=list)
    log: List[str] = Field(default_factory=list)


# ==================== EVALUATOR CONTRACTS ====================


class EvaluatedStep(BaseModel):
    step_n: Optional[int] = None
    raw: str
    expression: Optional[str] = None
    rule_name: Optional[str] = None
    refs: List[int] = Field(default_factory=list)
    is_valid: bool
    error_code: Optional[str] = None
    message: str


class SyntacticEvaluateRequest(BaseModel):
    premises: List[str] = Field(min_length=1)
    conclusion: str = Field(min_length=1)
    inferences: List[str] = Field(min_length=1)


class SyntacticEvaluateResponse(BaseModel):
    success: bool
    is_fully_correct: bool
    conclusion_reached: bool
    log: List[str]
    step_results: List[EvaluatedStep]
    invalid_steps: List[EvaluatedStep] = Field(default_factory=list)
    rules_attempted: List[str] = Field(default_factory=list)


class StudentTruthTableRow(BaseModel):
    valuation: Dict[str, Any]
    premise_values: Dict[str, Any] = Field(default_factory=dict)
    conclusion_value: Any


class SemanticCellError(BaseModel):
    row_index: int
    valuation: Dict[str, bool]
    formula: str
    connective: str
    expected: bool
    got: bool
    message: str


class SemanticEvaluateRequest(BaseModel):
    premises: List[str] = Field(min_length=1)
    conclusion: str = Field(min_length=1)
    method: Literal["truth_table", "refutation"] = "truth_table"
    # Truth-table submission
    student_rows: List[StudentTruthTableRow] = Field(default_factory=list)
    student_verdict: Optional[Literal["valido", "invalido", "valid", "invalid"]] = None
    student_counterexample: Optional[Dict[str, Any]] = None
    # Refutation step-by-step submission
    refutation_steps: List[str] = Field(default_factory=list)


class SemanticEvaluateResponse(BaseModel):
    success: bool
    method: Literal["truth_table", "refutation"]
    is_fully_correct: bool
    expected_is_valid: bool
    verdict_correct: Optional[bool] = None
    log: List[str]
    cell_errors: List[SemanticCellError] = Field(default_factory=list)
    step_results: List[EvaluatedStep] = Field(default_factory=list)
    invalid_steps: List[EvaluatedStep] = Field(default_factory=list)
    connectives_with_errors: List[str] = Field(default_factory=list)


# ==================== DIAGNOSTICIAN CONTRACTS ====================


class StepDiagnosis(BaseModel):
    step_ref: str
    error_category: str
    root_cause: str
    concept_to_review: str
    pedagogical_focus: str


class DiagnoseRequest(BaseModel):
    mode: ReasoningMode = "syntactic"
    premises: List[str]
    conclusion: str
    invalid_steps: List[Dict[str, Any]] = Field(default_factory=list)
    evaluation_log: List[str] = Field(default_factory=list)
    student_attempt: str = ""
    connectives_with_errors: List[str] = Field(default_factory=list)


class DiagnosticReport(BaseModel):
    success: bool
    mode: ReasoningMode
    summary: str
    primary_error_type: str
    step_diagnoses: List[StepDiagnosis] = Field(default_factory=list)
    recommended_polya_stage: PolyaStage = "development"
    assistant_guidance_notes: List[str] = Field(default_factory=list)
    provider: str = "fallback"
    model: str = "deterministic"


# ==================== EXPLAINER CONTRACTS ====================


class StepExplanation(BaseModel):
    step_ref: str
    explanation: str
    concept_highlighted: str


class ExplainRequest(BaseModel):
    mode: ReasoningMode = "syntactic"
    premises: List[str] = Field(min_length=1)
    conclusion: str = Field(min_length=1)
    solution_steps: List[str] = Field(default_factory=list)
    semantic_summary: Optional[Dict[str, Any]] = None
    student_level: Literal["iniciante", "intermediario", "avancado"] = "iniciante"
    question: Optional[str] = None


class ExplanationResponse(BaseModel):
    success: bool
    mode: ReasoningMode
    overview: str
    step_explanations: List[StepExplanation] = Field(default_factory=list)
    key_takeaways: List[str] = Field(default_factory=list)
    provider: str = "fallback"
    model: str = "deterministic"


# ==================== STUDENT MODEL CONTRACTS ====================


class SkillMastery(BaseModel):
    attempts: int = 0
    successes: int = 0
    errors: int = 0
    mastery: float = 0.5  # 0.0 to 1.0


class ProblemSessionState(BaseModel):
    session_key: str
    user_id: Optional[str] = None
    problem_id: str
    problem_title: str = ""
    mode: ReasoningMode = "syntactic"
    polya_stage: PolyaStage = "comprehension"
    attempts_count: int = 0
    hints_count: int = 0
    last_attempt_solution: str = ""
    last_evaluation_errors: List[str] = Field(default_factory=list)
    last_invalid_steps: List[Dict[str, Any]] = Field(default_factory=list)
    last_diagnosis: Optional[Dict[str, Any]] = None
    solved: bool = False
    updated_at: str = ""


class StudentCognitiveModel(BaseModel):
    user_id: str
    skill_level: Literal["iniciante", "intermediario", "avancado"] = "iniciante"
    total_attempts: int = 0
    total_successes: int = 0
    total_errors: int = 0
    total_hints: int = 0
    syntactic_mastery: Dict[str, SkillMastery] = Field(default_factory=dict)
    semantic_mastery: Dict[str, SkillMastery] = Field(default_factory=dict)
    recurring_misconceptions: Dict[str, int] = Field(default_factory=dict)
    updated_at: str = ""


class RecordEvaluationStateRequest(BaseModel):
    session_key: str
    user_id: Optional[str] = None
    problem_id: str
    problem_title: str = ""
    mode: ReasoningMode = "syntactic"
    is_success: bool
    student_attempt: str = ""
    evaluation_errors: List[str] = Field(default_factory=list)
    invalid_steps: List[Dict[str, Any]] = Field(default_factory=list)
    rules_attempted: List[str] = Field(default_factory=list)
    connectives_with_errors: List[str] = Field(default_factory=list)
    diagnosis: Optional[Dict[str, Any]] = None


class RecordHintStateRequest(BaseModel):
    session_key: str
    user_id: Optional[str] = None
    problem_id: str
    problem_title: str = ""
    polya_stage: PolyaStage
    hint_number: int = 1


# ==================== ASSISTANT CONTRACTS ====================


class ChatMessageItem(BaseModel):
    sender: Literal["agent", "student"]
    text: str


class AssistantRequest(BaseModel):
    stage: PolyaStage = "development"
    mode: ReasoningMode = "syntactic"
    problem_title: str = "Desafio de Lógica"
    premises: List[str] = Field(min_length=1)
    conclusion: str = Field(min_length=1)
    user_message: str = Field(min_length=1)
    history: List[ChatMessageItem] = Field(default_factory=list)
    reference_solution: Dict[str, Any] = Field(default_factory=dict)
    last_attempt_solution: str = ""
    last_evaluation_errors: List[str] = Field(default_factory=list)
    last_diagnosis: Optional[Dict[str, Any]] = None
    student_model: Optional[Dict[str, Any]] = None
    hint_number: int = 1


class AssistantResponse(BaseModel):
    reply: str
    stage: PolyaStage
    mode: Literal["llm", "fallback"]
    provider: str
    model: str
    used_reasoning_errors: bool = False


# ==================== MEDIATOR CONTRACTS ====================


class MediatorActionRequest(BaseModel):
    action_type: Optional[
        Literal[
            "evaluate_syntactic",
            "evaluate_semantic",
            "solve_syntactic",
            "solve_semantic",
            "ask_help",
            "ask_explanation",
        ]
    ] = None
    mode: ReasoningMode = "syntactic"
    problem_id: Optional[str] = None
    problem_title: str = "Desafio de Lógica"
    premises: List[str] = Field(default_factory=list)
    conclusion: str = ""
    user_message: str = ""
    payload: Dict[str, Any] = Field(default_factory=dict)
