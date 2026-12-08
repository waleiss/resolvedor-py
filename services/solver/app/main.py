from fastapi import FastAPI, HTTPException
from shared.contracts import (
    SemanticSolveRequest,
    SemanticSolveResponse,
    SyntacticSolveRequest,
    SyntacticSolveResponse,
)
from .semantic_solver import solve_semantic
from .syntactic_solver import solve_syntactic

app = FastAPI(
    title="STI Solver Agent (Agente Resolvedor)",
    description="Microserviço do Agente Resolvedor: Dedução Natural Sintática (Σ ⊢ α) e Consequência Lógica Semântica (Σ ⊨ α).",
    version="1.0.0",
)


@app.get("/health")
def health():
    return {"status": "ok", "service": "solver"}


@app.post("/solve/syntactic", response_model=SyntacticSolveResponse)
def solve_syntactic_endpoint(payload: SyntacticSolveRequest):
    try:
        return solve_syntactic(payload.sentences, payload.conclusion)
    except ValueError as err:
        raise HTTPException(status_code=400, detail=str(err))
    except Exception as err:
        raise HTTPException(status_code=500, detail=str(err))


@app.post("/solve/semantic", response_model=SemanticSolveResponse)
def solve_semantic_endpoint(payload: SemanticSolveRequest):
    try:
        return solve_semantic(payload.sentences, payload.conclusion, method=payload.method)
    except ValueError as err:
        raise HTTPException(status_code=400, detail=str(err))
    except Exception as err:
        raise HTTPException(status_code=500, detail=str(err))
