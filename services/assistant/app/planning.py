from shared.contracts import AssistantRequest
from .base_assistant import BasePolyaAssistant


class PlanningAssistant(BasePolyaAssistant):
    stage = "planning"
    stage_title = "Planejamento da Estratégia"
    stage_mission = (
        "Ajudar o estudante a elaborar um plano de ataque antes de escrever os detalhes: "
        "escolher quais regras de inferência/equivalência (no modo sintático) ou qual estratégia semântica "
        "(tabela-verdade vs refutação assumindo premissas V e conclusão F) conecta as premissas à conclusão."
    )

    def build_stage_fallback_hint(self, req: AssistantRequest) -> str:
        if req.last_diagnosis:
            notes = req.last_diagnosis.get("assistant_guidance_notes") or []
            if notes:
                return (
                    f"Olhando a sua última tentativa no STI, um bom ajuste de estratégia agora é: {notes[0]} "
                    "Qual regra ou passo inicial você acha que destrava o caminho até a conclusão?"
                )

        if req.mode == "semantic":
            return (
                f"Para planejar a verificação semântica de '{req.conclusion}', você pode montar a tabela-verdade "
                "focando nas linhas críticas (onde todas as premissas são V), ou testar por refutação assumindo "
                "as premissas V e a conclusão F. Qual abordagem faz mais sentido para o tamanho deste argumento?"
            )

        rules_used = (req.reference_solution or {}).get("rules_used") or []
        if rules_used:
            suggested = rules_used[(max(req.hint_number, 1) - 1) % len(rules_used)]
            return (
                f"Para traçar seu plano até '{req.conclusion}', pense de trás para frente ou procure pares de "
                f"premissas que compartilham uma mesma proposição. Investigar onde '{suggested}' pode se encaixar "
                "é um bom ponto de partida — quais linhas combinariam com ela?"
            )

        return (
            f"Trace um plano identificando onde '{req.conclusion}' aparece nas premissas e o que você precisa "
            "obter antes para isolá-la. Qual par de premissas parece mais promissor para o primeiro passo?"
        )
