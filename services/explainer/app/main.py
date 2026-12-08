from fastapi import FastAPI
from shared.contracts import ExplainRequest, ExplanationResponse
from .service import ExplainerService

app = FastAPI(
    title="STI Explainer Agent (Agente Explicador)",
    description="Microserviço do Agente Explicador: apresenta justificativas didáticas sob demanda via LLM.",
    version="1.0.0",
)

service = ExplainerService()


@app.get("/health")
def health():
    return {
        "status": "ok",
        "service": "explainer",
        "llm_configured": service.llm.is_configured(),
    }


@app.post("/explain", response_model=ExplanationResponse)
async def explain_endpoint(payload: ExplainRequest):
    return await service.explain(payload)
