from shared.contracts import AssistantRequest
from .base_assistant import BasePolyaAssistant


class DevelopmentAssistant(BasePolyaAssistant):
    stage = "development"
    stage_title = "Desenvolvimento da Solução"
    stage_mission = (
        "Acompanhar a execução passo a passo da prova ou análise semântica. Quando os Agentes Raciocinadores "
        "(Avaliador e Diagnosticador) registrarem erros na última tentativa, transformar esses erros em dicas "
        "cirúrgicas e socráticas sem revelar o passo corrigido pronto."
    )

    def build_stage_fallback_hint(self, req: AssistantRequest) -> str:
        if req.last_diagnosis:
            notes = req.last_diagnosis.get("assistant_guidance_notes") or []
            primary = req.last_diagnosis.get("primary_error_type") or ""
            if notes:
                return (
                    f"Considerando o retorno recente do STI ({primary}), vale focar no seguinte ponto: "
                    f"{notes[0]} Revise esse passo específico antes de reenviar ao Avaliador — "
                    "o que precisa ser ajustado na regra ou conectivo que você utilizou?"
                )

        if req.last_evaluation_errors:
            joined = " ".join(req.last_evaluation_errors).lower()
            if "regra não encontrada" in joined or "inexistente" in joined:
                return (
                    "Na última avaliação do STI houve um problema com o nome da regra usada. "
                    "Confira a grafia exata das regras permitidas (ex.: Modus Ponens, Modus Tollens, "
                    "Silogismo Hipotético, Silogismo Disjuntivo, Simplificação). Qual regra descreve sua transição?"
                )
            if "referência" in joined or "depende de passo inválido" in joined:
                return (
                    "O Avaliador apontou um problema de dependência ou numeração nas referências. "
                    f"Lembre-se de que as premissas ocupam as linhas 1 a {len(req.premises)} e corrija primeiro "
                    "o passo inicial que falhou. Quais linhas exatas alimentam esse passo?"
                )
            if "erro semântico" in joined or "propagação" in joined or "conectivo" in joined:
                return (
                    "O Avaliador Semântico detectou inconsistência na avaliação de um conectivo ou propagação de valor-verdade. "
                    "Revise a tabela-verdade do conectivo principal da fórmula envolvida (lembre-se especialmente de quando "
                    "uma implicação é falsa). Qual combinação de valores-verdade você reavaliaria?"
                )
            return (
                "Olhando o erro retornado pelo Avaliador, compare a forma exata das linhas que você citou com "
                "o padrão exigido pela regra/propriedade escolhida. Todos os conectivos correspondem exatamente?"
            )

        rules_used = (req.reference_solution or {}).get("rules_used") or []
        if rules_used and req.mode == "syntactic":
            suggested = rules_used[(max(req.hint_number, 1) - 1) % len(rules_used)]
            return (
                f"Dica #{req.hint_number}: procure nas linhas já disponíveis um padrão onde a regra '{suggested}' "
                f"possa gerar um passo intermediário útil rumo a '{req.conclusion}'. Quais linhas se encaixam nela?"
            )

        return (
            f"Avance um passo por vez verificando cada conectivo com cuidado até se aproximar de '{req.conclusion}'. "
            "Qual é o próximo passo intermediário que você consegue justificar apenas com as linhas já válidas?"
        )
