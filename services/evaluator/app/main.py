from fastapi import FastAPI, HTTPException
from shared.contracts import (
    SemanticEvaluateRequest,
    SemanticEvaluateResponse,
    SyntacticEvaluateRequest,
    SyntacticEvaluateResponse,
)
from .semantic_evaluator import evaluate_semantic
from .syntactic_evaluator import evaluate_syntactic

app = FastAPI(
    title="STI Evaluator Agent (Agente Avaliador)",
    description="Microserviço do Agente Avaliador Simbólico: verifica provas sintáticas (Σ ⊢ α) e análises semânticas (Σ ⊨ α).",
    version="1.0.0",
)


@app.get("/health")
def health():
    return {"status": "ok", "service": "evaluator"}


@app.post("/evaluate/syntactic", response_model=SyntacticEvaluateResponse)
def evaluate_syntactic_endpoint(payload: SyntacticEvaluateRequest):
    try:
        return evaluate_syntactic(
            premises=payload.premises,
            conclusion=payload.conclusion,
            inferences=payload.inferences,
        )
    except ValueError as err:
        raise HTTPException(status_code=400, detail=str(err))
    except Exception as err:
        raise HTTPException(status_code=500, detail=str(err))


@app.post("/evaluate/semantic", response_model=SemanticEvaluateResponse)
def evaluate_semantic_endpoint(payload: SemanticEvaluateRequest):
    try:
        return evaluate_semantic(payload)
    except ValueError as err:
        raise HTTPException(status_code=400, detail=str(err))
    except Exception as err:
        raise HTTPException(status_code=500, detail=str(err))
