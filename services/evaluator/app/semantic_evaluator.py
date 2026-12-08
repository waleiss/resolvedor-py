import re
from typing import Dict, List, Optional, Tuple
from shared.contracts import (
    EvaluatedStep,
    SemanticCellError,
    SemanticEvaluateRequest,
    SemanticEvaluateResponse,
)
from shared.logic import (
    Expression,
    evaluate_expression,
    extract_atoms,
    format_valuation,
    generate_valuations,
    get_connective_name,
    parse_bool_value,
    parse_expression,
    truth_str,
)


def _normalize_verdict(raw: Optional[str]) -> Optional[bool]:
    if not raw:
        return None
    token = raw.strip().lower()
    if token in ("valido", "válido", "valid"):
        return True
    if token in ("invalido", "inválido", "invalid"):
        return False
    return None


def _compute_ground_truth(
    premises: List[Expression], conclusion: Expression, atoms: List[str]
) -> Tuple[bool, List[Dict[str, bool]]]:
    valuations = generate_valuations(atoms)
    counterexamples = [
        val
        for val in valuations
        if all(evaluate_expression(p, val) for p in premises)
        and (not evaluate_expression(conclusion, val))
    ]
    return len(counterexamples) == 0, counterexamples


def _evaluate_truth_table(
    payload: SemanticEvaluateRequest,
    premises: List[Expression],
    conclusion: Expression,
    atoms: List[str],
) -> SemanticEvaluateResponse:
    expected_is_valid, true_counterexamples = _compute_ground_truth(
        premises, conclusion, atoms
    )
    expected_valuations = generate_valuations(atoms)
    expected_keys = {tuple(v[a] for a in atoms) for v in expected_valuations}

    log: List[str] = []
    cell_errors: List[SemanticCellError] = []
    step_results: List[EvaluatedStep] = []
    connectives_with_errors: List[str] = []
    seen_keys = set()

    def _add_connective_error(expr: Expression) -> str:
        c_name = get_connective_name(expr)
        if c_name not in connectives_with_errors:
            connectives_with_errors.append(c_name)
        return c_name

    # Build lookup map from canonical formula string to parsed Expression
    premise_by_str = {str(p): p for p in premises}

    for row_idx, student_row in enumerate(payload.student_rows, start=1):
        try:
            parsed_val: Dict[str, bool] = {}
            missing_atoms = [a for a in atoms if a not in student_row.valuation]
            if missing_atoms:
                msg = f"Linha {row_idx} inválida: faltam átomos proposicionais {missing_atoms}."
                log.append(msg)
                step_results.append(
                    EvaluatedStep(
                        step_n=row_idx,
                        raw=str(student_row.valuation),
                        is_valid=False,
                        error_code="missing_atoms",
                        message=msg,
                    )
                )
                continue

            for a in atoms:
                parsed_val[a] = parse_bool_value(student_row.valuation[a])
        except ValueError as err:
            msg = f"Linha {row_idx} inválida: {err}"
            log.append(msg)
            step_results.append(
                EvaluatedStep(
                    step_n=row_idx,
                    raw=str(student_row.valuation),
                    is_valid=False,
                    error_code="invalid_truth_value",
                    message=msg,
                )
            )
            continue

        row_key = tuple(parsed_val[a] for a in atoms)
        if row_key in seen_keys:
            msg = f"Linha {row_idx} inválida: valoração duplicada ({format_valuation(parsed_val)})."
            log.append(msg)
            step_results.append(
                EvaluatedStep(
                    step_n=row_idx,
                    raw=format_valuation(parsed_val),
                    is_valid=False,
                    error_code="duplicate_valuation",
                    message=msg,
                )
            )
            continue
        seen_keys.add(row_key)

        row_has_error = False

        # Validate each submitted premise column
        for raw_formula, raw_val in student_row.premise_values.items():
            try:
                parsed_formula = parse_expression(raw_formula)
                got_bool = parse_bool_value(raw_val)
            except Exception as err:
                row_has_error = True
                msg = f"Linha {row_idx} inválida na fórmula '{raw_formula}': {err}"
                log.append(msg)
                continue

            target_expr = premise_by_str.get(str(parsed_formula), parsed_formula)
            expected_bool = evaluate_expression(target_expr, parsed_val)
            if got_bool != expected_bool:
                row_has_error = True
                c_name = _add_connective_error(target_expr)
                msg = (
                    f"Erro semântico na Linha {row_idx} ({format_valuation(parsed_val)}): "
                    f"em '{target_expr}' ({c_name}), esperado {truth_str(expected_bool)}, "
                    f"recebido {truth_str(got_bool)}."
                )
                log.append(msg)
                cell_errors.append(
                    SemanticCellError(
                        row_index=row_idx,
                        valuation=parsed_val,
                        formula=str(target_expr),
                        connective=c_name,
                        expected=expected_bool,
                        got=got_bool,
                        message=msg,
                    )
                )

        # Validate conclusion cell
        try:
            got_conc = parse_bool_value(student_row.conclusion_value)
            expected_conc = evaluate_expression(conclusion, parsed_val)
            if got_conc != expected_conc:
                row_has_error = True
                c_name = _add_connective_error(conclusion)
                msg = (
                    f"Erro semântico na Linha {row_idx} ({format_valuation(parsed_val)}): "
                    f"na conclusão '{conclusion}' ({c_name}), esperado {truth_str(expected_conc)}, "
                    f"recebido {truth_str(got_conc)}."
                )
                log.append(msg)
                cell_errors.append(
                    SemanticCellError(
                        row_index=row_idx,
                        valuation=parsed_val,
                        formula=str(conclusion),
                        connective=c_name,
                        expected=expected_conc,
                        got=got_conc,
                        message=msg,
                    )
                )
        except ValueError as err:
            row_has_error = True
            msg = f"Linha {row_idx} inválida no valor da conclusão: {err}"
            log.append(msg)

        if not row_has_error:
            msg = f"Linha {row_idx} válida ({format_valuation(parsed_val)})."
            log.append(msg)
            step_results.append(
                EvaluatedStep(
                    step_n=row_idx,
                    raw=format_valuation(parsed_val),
                    is_valid=True,
                    message=msg,
                )
            )
        else:
            step_results.append(
                EvaluatedStep(
                    step_n=row_idx,
                    raw=format_valuation(parsed_val),
                    is_valid=False,
                    error_code="semantic_cell_mismatch",
                    message=f"Linha {row_idx} contém erro(s) de avaliação de conectivo.",
                )
            )

    # Check completeness of 2^n rows (if student submitted rows)
    missing_rows_count = len(expected_keys - seen_keys)
    if payload.student_rows and missing_rows_count > 0:
        msg = (
            f"Tabela-verdade incompleta: faltam {missing_rows_count} de {len(expected_keys)} "
            "combinações de valoração."
        )
        log.append(msg)
        step_results.append(
            EvaluatedStep(
                raw="completude_tabela",
                is_valid=False,
                error_code="incomplete_truth_table",
                message=msg,
            )
        )
    elif not payload.student_rows and payload.student_verdict is None:
        msg = "Nenhuma linha de tabela-verdade ou veredito foi enviado."
        log.append(msg)
        step_results.append(
            EvaluatedStep(
                raw="vazio",
                is_valid=False,
                error_code="empty_submission",
                message=msg,
            )
        )

    # Check verdict
    student_verdict_bool = _normalize_verdict(payload.student_verdict)
    verdict_correct: Optional[bool] = None
    if student_verdict_bool is not None:
        verdict_correct = student_verdict_bool == expected_is_valid
        if verdict_correct:
            log.append("Veredito de consequência lógica correto.")
        else:
            expected_label = "VÁLIDO (Σ ⊨ α)" if expected_is_valid else "INVÁLIDO (Σ ⊭ α)"
            msg = (
                f"Veredito incorreto: o argumento é {expected_label}. "
                "Revise as linhas críticas (onde todas as premissas são V) e observe o valor da conclusão."
            )
            log.append(msg)
            step_results.append(
                EvaluatedStep(
                    raw=f"veredito={payload.student_verdict}",
                    is_valid=False,
                    error_code="wrong_verdict",
                    message=msg,
                )
            )

    # Check counterexample if provided
    if payload.student_counterexample is not None:
        try:
            ce_val = {a: parse_bool_value(payload.student_counterexample[a]) for a in atoms}
            all_prem_true = all(evaluate_expression(p, ce_val) for p in premises)
            conc_false = not evaluate_expression(conclusion, ce_val)
            if all_prem_true and conc_false:
                log.append(f"Contraexemplo válido: {format_valuation(ce_val)}.")
            else:
                msg = (
                    f"Contraexemplo inválido ({format_valuation(ce_val)}): um contraexemplo "
                    "precisa tornar TODAS as premissas verdadeiras (V) e a conclusão falsa (F)."
                )
                log.append(msg)
                step_results.append(
                    EvaluatedStep(
                        raw=format_valuation(ce_val),
                        is_valid=False,
                        error_code="invalid_counterexample",
                        message=msg,
                    )
                )
        except Exception as err:
            msg = f"Contraexemplo malformado: {err}"
            log.append(msg)
            step_results.append(
                EvaluatedStep(
                    raw=str(payload.student_counterexample),
                    is_valid=False,
                    error_code="malformed_counterexample",
                    message=msg,
                )
            )

    invalid_steps = [s for s in step_results if not s.is_valid]
    is_fully_correct = (
        len(invalid_steps) == 0
        and len(cell_errors) == 0
        and (verdict_correct is not False)
        and (len(payload.student_rows) > 0 or student_verdict_bool is not None)
        and (not payload.student_rows or missing_rows_count == 0)
    )

    if is_fully_correct:
        log.append("Conclusão alcançada com sucesso na análise semântica.")
    else:
        log.append("Análise semântica contém erros ou está incompleta.")

    return SemanticEvaluateResponse(
        success=True,
        method="truth_table",
        is_fully_correct=is_fully_correct,
        expected_is_valid=expected_is_valid,
        verdict_correct=verdict_correct,
        log=log,
        cell_errors=cell_errors,
        step_results=step_results,
        invalid_steps=invalid_steps,
        connectives_with_errors=connectives_with_errors,
    )


def _is_semantically_forced(
    ref_assignments: List[Tuple[Expression, bool]],
    target_expr: Expression,
    target_value: bool,
) -> bool:
    """
    Returns True iff every truth valuation satisfying all ref_assignments
    also forces evaluate_expression(target_expr, val) == target_value.
    """
    all_exprs = [e for e, _ in ref_assignments] + [target_expr]
    atoms = extract_atoms(all_exprs)
    for val in generate_valuations(atoms):
        if all(evaluate_expression(e, val) == v for e, v in ref_assignments):
            if evaluate_expression(target_expr, val) != target_value:
                return False
    return True


def _is_contradictory(ref_assignments: List[Tuple[Expression, bool]]) -> bool:
    """Returns True iff no truth valuation satisfies all ref_assignments simultaneously."""
    atoms = extract_atoms([e for e, _ in ref_assignments])
    for val in generate_valuations(atoms):
        if all(evaluate_expression(e, val) == v for e, v in ref_assignments):
            return False
    return True


def _evaluate_refutation(
    payload: SemanticEvaluateRequest,
    premises: List[Expression],
    conclusion: Expression,
    atoms: List[str],
) -> SemanticEvaluateResponse:
    """
    Evaluates step-by-step semantic refutation lines submitted as:
      (N) | v(expr) = V | Justificativa | refs
      (N) | CONTRADICAO | Justificativa | refs
    """
    expected_is_valid, _ = _compute_ground_truth(premises, conclusion, atoms)

    log: List[str] = []
    step_results: List[EvaluatedStep] = []
    connectives_with_errors: List[str] = []

    # Step number -> (Expression, assigned_bool)
    step_map: Dict[int, Tuple[Expression, bool]] = {}
    valid_steps = set()
    contradiction_proved = False

    for raw_line in payload.refutation_steps:
        line = raw_line.strip()
        if not line:
            continue

        parts = [p.strip() for p in line.split("|")]
        if len(parts) < 3:
            msg = (
                f"Passo semântico inválido (use '(N) | v(expr) = V/F | Justificativa | refs'): {line}"
            )
            log.append(msg)
            step_results.append(
                EvaluatedStep(
                    raw=line, is_valid=False, error_code="invalid_format", message=msg
                )
            )
            continue

        step_info = parts[0]
        assignment_str = parts[1]
        justification = parts[2]
        refs_str = parts[3] if len(parts) >= 4 else ""

        step_match = re.match(r"^\(?(\d+)\)?$", step_info)
        if not step_match:
            msg = f"Passo semântico inválido (número inválido): {line}"
            log.append(msg)
            step_results.append(
                EvaluatedStep(
                    raw=line,
                    is_valid=False,
                    error_code="invalid_step_number",
                    message=msg,
                )
            )
            continue

        step_n = int(step_match.group(1))
        refs = [int(n) for n in re.findall(r"\b\d+\b", refs_str)]

        # Check contradiction declaration
        norm_assign = assignment_str.lower().replace("ç", "c").replace("ã", "a")
        if "contradic" in norm_assign or "absurdo" in norm_assign or "⊥" in assignment_str:
            missing_refs = [r for r in refs if r not in step_map]
            if not refs or missing_refs:
                msg = f"Passo inválido (indique as linhas contraditórias em refs): {line}"
                log.append(msg)
                step_results.append(
                    EvaluatedStep(
                        step_n=step_n,
                        raw=line,
                        rule_name=justification,
                        refs=refs,
                        is_valid=False,
                        error_code="invalid_reference",
                        message=msg,
                    )
                )
                continue
            if any(r not in valid_steps for r in refs):
                msg = f"Passo inválido (depende de passo inválido): {line}"
                log.append(msg)
                step_results.append(
                    EvaluatedStep(
                        step_n=step_n,
                        raw=line,
                        rule_name=justification,
                        refs=refs,
                        is_valid=False,
                        error_code="depends_on_invalid_step",
                        message=msg,
                    )
                )
                continue

            ref_pairs = [step_map[r] for r in refs]
            if _is_contradictory(ref_pairs):
                valid_steps.add(step_n)
                contradiction_proved = True
                msg = f"Passo semântico válido (contradição confirmada): {line}"
                log.append(msg)
                step_results.append(
                    EvaluatedStep(
                        step_n=step_n,
                        raw=line,
                        expression="⊥",
                        rule_name=justification,
                        refs=refs,
                        is_valid=True,
                        message=msg,
                    )
                )
            else:
                msg = f"Passo semântico inválido (as linhas {refs} não formam contradição): {line}"
                log.append(msg)
                step_results.append(
                    EvaluatedStep(
                        step_n=step_n,
                        raw=line,
                        expression="⊥",
                        rule_name=justification,
                        refs=refs,
                        is_valid=False,
                        error_code="invalid_contradiction",
                        message=msg,
                    )
                )
            continue

        # Parse `v(expr) = V` or `expr = F`
        assign_match = re.match(r"^(?:v\((.+)\)|(.+?))\s*=\s*([VvFfTt]|True|False|1|0)$", assignment_str)
        if not assign_match:
            msg = f"Passo semântico inválido (atribuição não reconhecida em '{assignment_str}'): {line}"
            log.append(msg)
            step_results.append(
                EvaluatedStep(
                    step_n=step_n,
                    raw=line,
                    rule_name=justification,
                    refs=refs,
                    is_valid=False,
                    error_code="invalid_assignment_format",
                    message=msg,
                )
            )
            continue

        formula_raw = (assign_match.group(1) or assign_match.group(2)).strip()
        val_bool = parse_bool_value(assign_match.group(3))
        try:
            expr = parse_expression(formula_raw)
        except Exception as err:
            msg = f"Passo semântico inválido (erro de sintaxe: {err}): {line}"
            log.append(msg)
            step_results.append(
                EvaluatedStep(
                    step_n=step_n,
                    raw=line,
                    expression=formula_raw,
                    rule_name=justification,
                    refs=refs,
                    is_valid=False,
                    error_code="syntax_error",
                    message=msg,
                )
            )
            continue

        step_map[step_n] = (expr, val_bool)

        # Case A: No refs -> must be a premise (=V) or refutation hypothesis (conclusion = F)
        if not refs:
            is_premise_true = (expr in premises) and (val_bool is True)
            is_conclusion_false = (expr == conclusion) and (val_bool is False)
            if is_premise_true or is_conclusion_false:
                valid_steps.add(step_n)
                msg = f"Passo semântico válido: {line}"
                log.append(msg)
                step_results.append(
                    EvaluatedStep(
                        step_n=step_n,
                        raw=line,
                        expression=f"v({expr}) = {truth_str(val_bool)}",
                        rule_name=justification,
                        refs=[],
                        is_valid=True,
                        message=msg,
                    )
                )
            else:
                msg = (
                    f"Passo semântico inválido (sem referências, só é permitido assumir premissas = V "
                    f"ou a conclusão = F): {line}"
                )
                log.append(msg)
                step_results.append(
                    EvaluatedStep(
                        step_n=step_n,
                        raw=line,
                        expression=f"v({expr}) = {truth_str(val_bool)}",
                        rule_name=justification,
                        refs=[],
                        is_valid=False,
                        error_code="unjustified_assumption",
                        message=msg,
                    )
                )
            continue

        # Case B: Derived from referenced steps
        missing_refs = [r for r in refs if r not in step_map or r >= step_n]
        if missing_refs:
            msg = f"Passo semântico inválido (referência fora do intervalo: {missing_refs}): {line}"
            log.append(msg)
            step_results.append(
                EvaluatedStep(
                    step_n=step_n,
                    raw=line,
                    expression=f"v({expr}) = {truth_str(val_bool)}",
                    rule_name=justification,
                    refs=refs,
                    is_valid=False,
                    error_code="invalid_reference",
                    message=msg,
                )
            )
            continue

        if any(r not in valid_steps for r in refs):
            msg = f"Passo semântico inválido (depende de passo inválido): {line}"
            log.append(msg)
            step_results.append(
                EvaluatedStep(
                    step_n=step_n,
                    raw=line,
                    expression=f"v({expr}) = {truth_str(val_bool)}",
                    rule_name=justification,
                    refs=refs,
                    is_valid=False,
                    error_code="depends_on_invalid_step",
                    message=msg,
                )
            )
            continue

        ref_pairs = [step_map[r] for r in refs]
        if _is_semantically_forced(ref_pairs, expr, val_bool):
            valid_steps.add(step_n)
            msg = f"Passo semântico válido: {line}"
            log.append(msg)
            step_results.append(
                EvaluatedStep(
                    step_n=step_n,
                    raw=line,
                    expression=f"v({expr}) = {truth_str(val_bool)}",
                    rule_name=justification,
                    refs=refs,
                    is_valid=True,
                    message=msg,
                )
            )
        else:
            for ref_expr, _ in ref_pairs:
                if ref_expr.operator is not None:
                    c_name = get_connective_name(ref_expr)
                    if c_name not in connectives_with_errors:
                        connectives_with_errors.append(c_name)
            msg = (
                f"Passo semântico inválido (a valoração v({expr}) = {truth_str(val_bool)} "
                f"não é forçada semanticamente pelas linhas {refs}): {line}"
            )
            log.append(msg)
            step_results.append(
                EvaluatedStep(
                    step_n=step_n,
                    raw=line,
                    expression=f"v({expr}) = {truth_str(val_bool)}",
                    rule_name=justification,
                    refs=refs,
                    is_valid=False,
                    error_code="invalid_semantic_propagation",
                    message=msg,
                )
            )

    student_verdict_bool = _normalize_verdict(payload.student_verdict)
    verdict_correct: Optional[bool] = None
    if student_verdict_bool is not None:
        verdict_correct = student_verdict_bool == expected_is_valid
        if verdict_correct:
            log.append("Veredito de consequência lógica correto.")
        else:
            msg = "Veredito incorreto para a consequência lógica do argumento."
            log.append(msg)
            step_results.append(
                EvaluatedStep(
                    raw=f"veredito={payload.student_verdict}",
                    is_valid=False,
                    error_code="wrong_verdict",
                    message=msg,
                )
            )

    invalid_steps = [s for s in step_results if not s.is_valid]
    if expected_is_valid:
        goal_met = contradiction_proved and (verdict_correct is not False)
    else:
        goal_met = verdict_correct is True

    is_fully_correct = len(invalid_steps) == 0 and goal_met and len(step_results) > 0
    if is_fully_correct:
        log.append("Conclusão alcançada com sucesso via refutação semântica.")
    else:
        log.append("Refutação semântica incompleta ou contém passos inválidos.")

    return SemanticEvaluateResponse(
        success=True,
        method="refutation",
        is_fully_correct=is_fully_correct,
        expected_is_valid=expected_is_valid,
        verdict_correct=verdict_correct,
        log=log,
        cell_errors=[],
        step_results=step_results,
        invalid_steps=invalid_steps,
        connectives_with_errors=connectives_with_errors,
    )


def evaluate_semantic(payload: SemanticEvaluateRequest) -> SemanticEvaluateResponse:
    """Evaluates a student's semantic consequence analysis (Σ ⊨ α)."""
    premises = [parse_expression(p) for p in payload.premises]
    conclusion = parse_expression(payload.conclusion)
    atoms = extract_atoms(premises + [conclusion])

    if payload.method == "refutation":
        return _evaluate_refutation(payload, premises, conclusion, atoms)
    return _evaluate_truth_table(payload, premises, conclusion, atoms)
