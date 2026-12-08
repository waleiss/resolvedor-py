from fastapi import FastAPI
from shared.contracts import AssistantRequest, AssistantResponse
from .comprehension import ComprehensionAssistant
from .development import DevelopmentAssistant
from .planning import PlanningAssistant
from .verification import VerificationAssistant

app = FastAPI(
    title="STI Assistant Agents (Agentes Assistentes — Etapas de Polya)",
    description=(
        "Microserviço dos 4 Agentes Assistentes (Compreensão, Planejamento, Desenvolvimento, Verificação). "
        "Atua sob demanda com dicas socráticas usando erros dos Raciocinadores, nunca entregando a resposta pronta."
    ),
    version="1.0.0",
)

AGENTS = {
    "comprehension": ComprehensionAssistant(),
    "planning": PlanningAssistant(),
    "development": DevelopmentAssistant(),
    "verification": VerificationAssistant(),
}


@app.get("/health")
def health():
    any_agent = AGENTS["development"]
    return {
        "status": "ok",
        "service": "assistant",
        "stages": list(AGENTS.keys()),
        "llm_configured": any_agent.llm.is_configured(),
    }


@app.post("/assist", response_model=AssistantResponse)
async def assist_dispatch(payload: AssistantRequest):
    agent = AGENTS[payload.stage]
    return await agent.assist(payload)


@app.post("/assist/comprehension", response_model=AssistantResponse)
async def assist_comprehension(payload: AssistantRequest):
    return await AGENTS["comprehension"].assist(payload.model_copy(update={"stage": "comprehension"}))


@app.post("/assist/planning", response_model=AssistantResponse)
async def assist_planning(payload: AssistantRequest):
    return await AGENTS["planning"].assist(payload.model_copy(update={"stage": "planning"}))


@app.post("/assist/development", response_model=AssistantResponse)
async def assist_development(payload: AssistantRequest):
    return await AGENTS["development"].assist(payload.model_copy(update={"stage": "development"}))


@app.post("/assist/verification", response_model=AssistantResponse)
async def assist_verification(payload: AssistantRequest):
    return await AGENTS["verification"].assist(payload.model_copy(update={"stage": "verification"}))
