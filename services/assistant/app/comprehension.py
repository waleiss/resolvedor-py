from shared.contracts import AssistantRequest
from .base_assistant import BasePolyaAssistant


class ComprehensionAssistant(BasePolyaAssistant):
    stage = "comprehension"
    stage_title = "Compreensão do Problema"
    stage_mission = (
        "Ajudar o estudante a interpretar o enunciado, identificar claramente as premissas (dados de entrada), "
        "a conclusão-alvo (objetivo), os conectivos principais e o formato esperado — verificando se ele "
        "compreendeu o que precisa ser provado ou verificado semanticamente."
    )

    def build_stage_fallback_hint(self, req: AssistantRequest) -> str:
        if req.last_evaluation_errors:
            joined = " ".join(req.last_evaluation_errors).lower()
            if "formato" in joined or "sintaxe" in joined:
                if req.mode == "syntactic":
                    return (
                        "Notei no retorno do Avaliador que houve um detalhe de formato ou sintaxe. "
                        "Verifique se cada linha segue exatamente '(N) | expressão | Regra | linhas' "
                        "e se os parênteses estão balanceados. Qual premissa você quer usar primeiro?"
                    )
                return (
                    "Notei no retorno do Avaliador um detalhe de sintaxe ou preenchimento na sua análise semântica. "
                    "Confirme os átomos proposicionais presentes e o formato dos valores (V/F). "
                    "Quais proposições atômicas você identificou no argumento?"
                )

        if req.mode == "semantic":
            return (
                f"Para compreender bem este argumento, temos {len(req.premises)} premissa(s) e queremos testar "
                f"se '{req.conclusion}' é consequência lógica delas (Σ ⊨ {req.conclusion}). "
                "Comece listando todas as proposições atômicas distintas que aparecem no argumento. Quais são elas?"
            )

        return (
            f"Vamos começar entendendo os dados do problema: você recebeu {len(req.premises)} premissa(s) "
            f"(linhas 1 a {len(req.premises)}) e o objetivo é derivar '{req.conclusion}'. "
            "Observe qual é o conectivo principal de cada premissa e onde a conclusão aparece. O que mais chama sua atenção?"
        )
