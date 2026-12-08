from fastapi import FastAPI
from shared.contracts import DiagnoseRequest, DiagnosticReport
from .service import DiagnosticianService

app = FastAPI(
    title="STI Diagnostician Agent (Agente Diagnosticador)",
    description="Microserviço do Agente Diagnosticador: analisa passos não validados pelo Avaliador via LLM.",
    version="1.0.0",
)

service = DiagnosticianService()


@app.get("/health")
def health():
    return {
        "status": "ok",
        "service": "diagnostician",
        "llm_configured": service.llm.is_configured(),
    }


@app.post("/diagnose", response_model=DiagnosticReport)
async def diagnose_endpoint(payload: DiagnoseRequest):
    return await service.diagnose(payload)
