import re
from typing import List
from shared.contracts import EvaluatedStep, SyntacticEvaluateResponse
from shared.logic import build_evaluator_rules_dict, parse_expression


def _extract_ref_numbers(refs_str: str) -> List[int]:
    return [int(num) for num in re.findall(r"\b\d+\b", refs_str)]


def evaluate_syntactic(
    premises: List[str],
    conclusion: str,
    inferences: List[str],
) -> SyntacticEvaluateResponse:
    """
    Evaluates student syntactic proof steps (Σ ⊢ α) against the 17 propositional
    logic rules. Preserves the exact log strings expected by the existing webapp
    while also returning structured step-by-step error metadata for the Diagnostician
    and Student Model.
    """
    rules_dict = build_evaluator_rules_dict()
    memory = [parse_expression(p) for p in premises]
    conclusion_expr = parse_expression(conclusion)

    # Premises (1..len(premises)) are valid by definition
    valid_steps = set(range(1, len(memory) + 1))
    # Map step_number -> Expression so out-of-order or skipped numbers stay safe
    step_expressions = {idx + 1: expr for idx, expr in enumerate(memory)}

    log: List[str] = []
    step_results: List[EvaluatedStep] = []
    rules_attempted: List[str] = []
    conclusion_reached = False

    for raw_inference in inferences:
        inference = raw_inference.strip()
        if not inference:
            continue

        parts = [p.strip() for p in inference.split("|")]
        if len(parts) != 4:
            msg = (
                f"Inferência inválida (formato incorreto; use '(N) | expressão | Regra | linhas'): "
                f"{inference}"
            )
            log.append(msg)
            step_results.append(
                EvaluatedStep(
                    raw=inference,
                    is_valid=False,
                    error_code="invalid_format",
                    message=msg,
                )
            )
            continue

        step_info, expression_str, rule_name, refs_str = parts
        step_match = re.match(r"^\(?(\d+)\)?$", step_info)
        if not step_match:
            msg = f"Inferência inválida (número do passo inválido): {inference}"
            log.append(msg)
            step_results.append(
                EvaluatedStep(
                    raw=inference,
                    expression=expression_str,
                    rule_name=rule_name,
                    is_valid=False,
                    error_code="invalid_step_number",
                    message=msg,
                )
            )
            continue

        step_number = int(step_match.group(1))
        if rule_name and rule_name not in rules_attempted:
            rules_attempted.append(rule_name)

        try:
            new_expr = parse_expression(expression_str)
        except Exception as parse_err:
            msg = f"Inferência inválida (erro de sintaxe na expressão: {parse_err}): {inference}"
            log.append(msg)
            step_results.append(
                EvaluatedStep(
                    step_n=step_number,
                    raw=inference,
                    expression=expression_str,
                    rule_name=rule_name,
                    is_valid=False,
                    error_code="syntax_error",
                    message=msg,
                )
            )
            continue

        memory.append(new_expr)
        step_expressions[step_number] = new_expr
        references = _extract_ref_numbers(refs_str)

        # Check invalid/out-of-range references
        missing_refs = [ref for ref in references if ref <= 0 or ref not in step_expressions or ref >= step_number]
        if missing_refs:
            msg = (
                f"Inferência inválida (referência fora do intervalo: {missing_refs}): {inference}"
            )
            log.append(msg)
            step_results.append(
                EvaluatedStep(
                    step_n=step_number,
                    raw=inference,
                    expression=str(new_expr),
                    rule_name=rule_name,
                    refs=references,
                    is_valid=False,
                    error_code="invalid_reference",
                    message=msg,
                )
            )
            continue

        depends_on_invalid = any(ref not in valid_steps for ref in references)
        if depends_on_invalid:
            msg = f"Inferência inválida (depende de passo inválido): {inference}"
            log.append(msg)
            step_results.append(
                EvaluatedStep(
                    step_n=step_number,
                    raw=inference,
                    expression=str(new_expr),
                    rule_name=rule_name,
                    refs=references,
                    is_valid=False,
                    error_code="depends_on_invalid_step",
                    message=msg,
                )
            )
            continue

        if rule_name not in rules_dict:
            msg = f"Inferência inválida (regra não encontrada: {rule_name}): {inference}"
            log.append(msg)
            step_results.append(
                EvaluatedStep(
                    step_n=step_number,
                    raw=inference,
                    expression=str(new_expr),
                    rule_name=rule_name,
                    refs=references,
                    is_valid=False,
                    error_code="unknown_rule",
                    message=msg,
                )
            )
            continue

        rule = rules_dict[rule_name]
        referenced_expressions = [step_expressions[ref] for ref in references]

        if rule.verify(referenced_expressions, new_expr):
            valid_steps.add(step_number)
            msg = f"Inferência válida: {inference}"
            log.append(msg)
            step_results.append(
                EvaluatedStep(
                    step_n=step_number,
                    raw=inference,
                    expression=str(new_expr),
                    rule_name=rule_name,
                    refs=references,
                    is_valid=True,
                    message=msg,
                )
            )
            if new_expr == conclusion_expr:
                conclusion_reached = True
        else:
            msg = f"Inferência inválida: {inference}"
            log.append(msg)
            step_results.append(
                EvaluatedStep(
                    step_n=step_number,
                    raw=inference,
                    expression=str(new_expr),
                    rule_name=rule_name,
                    refs=references,
                    is_valid=False,
                    error_code="invalid_rule_application",
                    message=msg,
                )
            )

    if conclusion_reached:
        log.append("Conclusão alcançada com sucesso.")
    else:
        log.append("Conclusão não alcançada.")

    invalid_steps = [s for s in step_results if not s.is_valid]
    is_fully_correct = conclusion_reached and len(invalid_steps) == 0 and len(step_results) > 0

    return SyntacticEvaluateResponse(
        success=True,
        is_fully_correct=is_fully_correct,
        conclusion_reached=conclusion_reached,
        log=log,
        step_results=step_results,
        invalid_steps=invalid_steps,
        rules_attempted=rules_attempted,
    )
