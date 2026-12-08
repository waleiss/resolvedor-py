from typing import List
from pydantic import BaseModel, Field
from shared.contracts import (
    DiagnoseRequest,
    DiagnosticReport,
    PolyaStage,
    StepDiagnosis,
)
from shared.llm_client import LLMClient


class _LLMDiagnosticSchema(BaseModel):
    summary: str
    primary_error_type: str
    step_diagnoses: List[StepDiagnosis] = Field(default_factory=list)
    recommended_polya_stage: PolyaStage = "development"
    assistant_guidance_notes: List[str] = Field(default_factory=list)


class DiagnosticianService:
    """
    Agente Diagnosticador (Slide 6):
    Verifica exclusivamente os passos NÃO validados pelo Avaliador, via LLM,
    produzindo diagnóstico pedagógico estruturado para o Modelador do Estudante
    e para os Agentes Assistentes (sem entregar a resposta pronta).
    """

    def __init__(self, llm_client: LLMClient | None = None):
        self.llm = llm_client or LLMClient(
            provider_env="DIAGNOSTICIAN_LLM_PROVIDER",
            model_env="DIAGNOSTICIAN_LLM_MODEL",
            api_key_env="DIAGNOSTICIAN_API_KEY",
            base_url_env="DIAGNOSTICIAN_BASE_URL",
        )

    @staticmethod
    def _build_prompt(req: DiagnoseRequest) -> str:
        premises_fmt = "\n".join(f"({i + 1}) {p}" for i, p in enumerate(req.premises))
        invalid_fmt = "\n".join(str(s) for s in req.invalid_steps) or "(nenhum passo detalhado)"
        eval_log_fmt = "\n".join(req.evaluation_log) or "(vazio)"
        connectives_fmt = ", ".join(req.connectives_with_errors) or "nenhum"

        return f"""Você é o Agente Diagnosticador de um Sistema Tutor Inteligente de Lógica Proposicional.
Analise APENAS os passos NÃO validados pelo Avaliador Simbólico e produza um diagnóstico pedagógico estruturado em português do Brasil.

Regras:
- Identifique a causa-raiz conceitual de cada passo inválido (ex.: confusão de conectivo, inversão da implicação, regra inexistente, referência a linha incorreta, contraexemplo inválido).
- NÃO gere a resposta final nem passos prontos da prova.
- Em `recommended_polya_stage`, escolha uma etapa: comprehension, planning, development ou verification.
- Em `assistant_guidance_notes`, escreva 1 a 3 orientações internas curtas para que o Agente Assistente dê dicas socráticas focadas exatamente nesses erros quando o estudante pedir ajuda.

Modo de resolução: {req.mode}
Premissas:
{premises_fmt}
Conclusão: {req.conclusion}
Conectivos com erro (se semântico): {connectives_fmt}

Tentativa do estudante:
{req.student_attempt or "(não informada)"}

Passos rejeitados pelo Avaliador:
{invalid_fmt}

Log completo do Avaliador:
{eval_log_fmt}
"""

    @staticmethod
    def _build_fallback_report(req: DiagnoseRequest) -> DiagnosticReport:
        step_diagnoses: List[StepDiagnosis] = []
        guidance_notes: List[str] = []
        primary_error = "conclusão não alcançada"
        recommended_stage: PolyaStage = "development"

        for idx, step in enumerate(req.invalid_steps, start=1):
            code = str(step.get("error_code") or "")
            step_ref = str(step.get("step_n") or idx)
            rule_name = str(step.get("rule_name") or "")
            raw = str(step.get("raw") or "")

            if code == "unknown_rule":
                primary_error = "regra inexistente"
                recommended_stage = "planning"
                step_diagnoses.append(
                    StepDiagnosis(
                        step_ref=f"Passo {step_ref}",
                        error_category="regra inexistente",
                        root_cause=f"A regra '{rule_name}' não pertence ao conjunto formal de regras de inferência/equivalência suportadas.",
                        concept_to_review="Nomenclatura e definição das regras de inferência",
                        pedagogical_focus="Orientar o estudante a consultar o nome exato e a forma das regras permitidas.",
                    )
                )
                guidance_notes.append(
                    f"Lembrar o estudante de conferir o nome exato da regra (evitar '{rule_name}')."
                )
            elif code in ("invalid_reference", "depends_on_invalid_step"):
                primary_error = "uso incorreto de referência a linhas anteriores"
                recommended_stage = "development"
                step_diagnoses.append(
                    StepDiagnosis(
                        step_ref=f"Passo {step_ref}",
                        error_category="uso incorreto de referência a linhas anteriores",
                        root_cause="O passo referencia uma linha inexistente, futura ou que já foi considerada inválida anteriormente.",
                        concept_to_review="Encadeamento e dependência válida entre linhas da prova",
                        pedagogical_focus="Pedir ao estudante que revise os números das linhas e corrija o primeiro passo inválido antes dos dependentes.",
                    )
                )
                guidance_notes.append(
                    "Direcionar a dica para corrigir primeiro o passo-base inválido e revisar a numeração das premissas."
                )
            elif code in ("invalid_format", "syntax_error", "invalid_step_number", "invalid_assignment_format"):
                primary_error = "erro de sintaxe ou formatação"
                recommended_stage = "comprehension"
                step_diagnoses.append(
                    StepDiagnosis(
                        step_ref=f"Passo {step_ref}",
                        error_category="erro de sintaxe ou formatação",
                        root_cause=f"O passo '{raw}' não segue o formato formal esperado ou possui fórmula malformada.",
                        concept_to_review="Sintaxe de fórmulas proposicionais e formato de entrada",
                        pedagogical_focus="Esclarecer o formato de escrita esperado e o balanceamento de parênteses/conectivos.",
                    )
                )
                guidance_notes.append(
                    "Ajudar o estudante a verificar a sintaxe da fórmula e o formato esperado dos passos."
                )
            elif code == "semantic_cell_mismatch":
                primary_error = "erro na semântica de conectivo"
                recommended_stage = "development"
                conns = ", ".join(req.connectives_with_errors) or "conectivos lógicos"
                step_diagnoses.append(
                    StepDiagnosis(
                        step_ref=f"Linha {step_ref}",
                        error_category="erro na semântica de conectivo",
                        root_cause=f"Avaliação incorreta de tabela-verdade envolvendo {conns}.",
                        concept_to_review=f"Tabela-verdade de {conns}",
                        pedagogical_focus="Conduzir o estudante a revisar as condições em que o conectivo é verdadeiro ou falso.",
                    )
                )
                guidance_notes.append(
                    f"Focar a dica na definição semântica de {conns}, sem revelar os valores da célula."
                )
            elif code in ("wrong_verdict", "invalid_counterexample", "incomplete_truth_table"):
                primary_error = "erro na definição de consequência lógica"
                recommended_stage = "verification"
                step_diagnoses.append(
                    StepDiagnosis(
                        step_ref=f"Verificação {step_ref}",
                        error_category="erro na definição de consequência lógica",
                        root_cause="Equívoco ao verificar se existe interpretação onde todas as premissas são V e a conclusão é F.",
                        concept_to_review="Definição de Consequência Lógica (Σ ⊨ α) e Contraexemplo",
                        pedagogical_focus="Revisar o conceito de linha crítica e condição de contraexemplo.",
                    )
                )
                guidance_notes.append(
                    "Pedir ao estudante que cheque apenas as linhas onde TODAS as premissas são V e observe a conclusão."
                )
            elif code in ("invalid_semantic_propagation", "invalid_contradiction", "unjustified_assumption"):
                primary_error = "propagação semântica inválida"
                recommended_stage = "development"
                conns = ", ".join(req.connectives_with_errors) or "conectivo principal"
                step_diagnoses.append(
                    StepDiagnosis(
                        step_ref=f"Passo {step_ref}",
                        error_category="propagação semântica inválida",
                        root_cause="A valoração atribuída não é unicamente forçada pelas linhas referenciadas na refutação.",
                        concept_to_review=f"Condições forçadas de verdade/falsidade em {conns}",
                        pedagogical_focus="Questionar se existe outra combinação de valores-verdade que satisfaça as fórmulas referenciadas.",
                    )
                )
                guidance_notes.append(
                    "Perguntar ao estudante se a valoração concluída é realmente a única possível para satisfazer as linhas citadas."
                )
            else:
                primary_error = "aplicação inválida de regra"
                recommended_stage = "development"
                step_diagnoses.append(
                    StepDiagnosis(
                        step_ref=f"Passo {step_ref}",
                        error_category="aplicação inválida de regra",
                        root_cause=f"A regra '{rule_name or 'informada'}' não se aplica às fórmulas referenciadas ou não gera a expressão escrita.",
                        concept_to_review=f"Estrutura formal da regra {rule_name or 'de inferência'}",
                        pedagogical_focus="Comparar o conectivo principal das linhas referenciadas com o padrão exigido pela regra.",
                    )
                )
                guidance_notes.append(
                    f"Incentivar o estudante a revisar o esquema formal da regra '{rule_name or 'aplicada'}' e conferir os conectivos das linhas citadas."
                )

        if not step_diagnoses:
            step_diagnoses.append(
                StepDiagnosis(
                    step_ref="Prova",
                    error_category="conclusão não alcançada",
                    root_cause="Os passos enviados ainda não derivam ou comprovam a conclusão-alvo.",
                    concept_to_review="Planejamento de passos intermediários até a conclusão",
                    pedagogical_focus="Ajudar o estudante a conectar os resultados parciais com a conclusão alvo.",
                )
            )
            guidance_notes.append(
                "Ajudar o estudante a observar onde a conclusão aparece nas premissas e qual passo falta para alcançá-la."
            )

        # Deduplicate guidance notes
        unique_notes = list(dict.fromkeys(guidance_notes))
        summary = (
            f"Foram identificados {len(step_diagnoses)} ponto(s) de dificuldade na tentativa "
            f"({req.mode}), com foco principal em '{primary_error}'."
        )

        return DiagnosticReport(
            success=True,
            mode=req.mode,
            summary=summary,
            primary_error_type=primary_error,
            step_diagnoses=step_diagnoses,
            recommended_polya_stage=recommended_stage,
            assistant_guidance_notes=unique_notes,
            provider="fallback",
            model="deterministic",
        )

    async def diagnose(self, req: DiagnoseRequest) -> DiagnosticReport:
        if not self.llm.is_configured():
            return self._build_fallback_report(req)

        try:
            parsed = await self.llm.generate_structured(
                prompt=self._build_prompt(req),
                schema=_LLMDiagnosticSchema,
                temperature=0.2,
            )
            return DiagnosticReport(
                success=True,
                mode=req.mode,
                summary=parsed.summary,
                primary_error_type=parsed.primary_error_type,
                step_diagnoses=parsed.step_diagnoses,
                recommended_polya_stage=parsed.recommended_polya_stage,
                assistant_guidance_notes=parsed.assistant_guidance_notes,
                provider=self.llm.provider,
                model=self.llm.model,
            )
        except Exception as err:
            print(f"[DiagnosticianService] Fallback ativado por erro na LLM: {err}")
            return self._build_fallback_report(req)
