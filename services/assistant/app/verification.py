from shared.contracts import AssistantRequest
from .base_assistant import BasePolyaAssistant


class VerificationAssistant(BasePolyaAssistant):
    stage = "verification"
    stage_title = "Verificação e Revisão"
    stage_mission = (
        "Ajudar o estudante a revisar criticamente a solução construída: conferir se todas as linhas estão "
        "justificadas, se a conclusão exata foi atingida (modo sintático) ou se todas as linhas críticas / "
        "contraexemplos confirmam o veredito de consequência lógica (modo semântico)."
    )

    def build_stage_fallback_hint(self, req: AssistantRequest) -> str:
        if req.mode == "semantic":
            if req.last_evaluation_errors:
                return (
                    "Na revisão da sua análise semântica, o Avaliador apontou um desvio no veredito ou contraexemplo. "
                    "Lembre-se do critério de consequência lógica: foque apenas nas linhas onde TODAS as premissas são V "
                    "e confira se a conclusão é F em alguma delas. O que você observa nessas linhas críticas?"
                )
            return (
                "Antes de finalizar sua verificação semântica, faça dois testes rápidos: (1) todas as 2^n combinações "
                "dos átomos estão presentes sem repetição? (2) em todas as linhas onde todas as premissas são V, "
                f"'{req.conclusion}' também resultou V? O que isso indica sobre a validade?"
            )

        if req.last_evaluation_errors:
            return (
                "Você está bem perto na etapa de verificação, mas o Avaliador indicou que algo ainda impede o fechamento. "
                f"Confira se a última linha válida coincide exatamente com '{req.conclusion}' e se nenhuma referência aponta "
                "para um passo anterior com erro. Qual linha merece uma última checagem?"
            )

        return (
            f"Para revisar sua prova antes de enviar ao STI, verifique se cada passo deriva apenas de linhas anteriores "
            f"válidas e se a última fórmula é exatamente '{req.conclusion}'. Há algum passo redundante ou referência "
            "que você queira conferir?"
        )
