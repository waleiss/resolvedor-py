from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple
from shared.contracts import (
    RefutationStep,
    SemanticMethod,
    SemanticSolveResponse,
    TruthTableRow,
)
from shared.logic import (
    Expression,
    MAX_TRUTH_TABLE_ATOMS,
    evaluate_expression,
    extract_atoms,
    format_valuation,
    generate_valuations,
    parse_expression,
    truth_str,
)


def _solve_by_truth_table(
    premises: List[Expression],
    conclusion: Expression,
    atoms: List[str],
    problem: str,
) -> SemanticSolveResponse:
    valuations = generate_valuations(atoms)
    rows: List[TruthTableRow] = []
    critical_row_indices: List[int] = []
    counterexamples: List[Dict[str, bool]] = []

    log: List[str] = [
        problem,
        f"Método: Tabela-Verdade ({len(atoms)} átomo(s), {len(valuations)} interpretações)",
        f"Átomos proposicionais: {', '.join(atoms)}",
        "---------------------------------------------------------",
    ]

    for idx, valuation in enumerate(valuations, start=1):
        premise_values: Dict[str, bool] = {}
        for p in premises:
            premise_values[str(p)] = evaluate_expression(p, valuation)
        conclusion_val = evaluate_expression(conclusion, valuation)

        all_premises_true = all(premise_values.values())
        is_counterexample = all_premises_true and (not conclusion_val)

        if all_premises_true:
            critical_row_indices.append(idx)
        if is_counterexample:
            counterexamples.append(valuation)

        rows.append(
            TruthTableRow(
                row_index=idx,
                valuation=valuation,
                premise_values=premise_values,
                conclusion_value=conclusion_val,
                all_premises_true=all_premises_true,
                is_counterexample=is_counterexample,
            )
        )

        prem_summary = ", ".join(
            f"{k}={truth_str(v)}" for k, v in premise_values.items()
        )
        tag = ""
        if is_counterexample:
            tag = " [CONTRAEXEMPLO]"
        elif all_premises_true:
            tag = " [LINHA CRÍTICA - VÁLIDA]"
        log.append(
            f"Linha {idx}: {format_valuation(valuation)} | Premissas: {prem_summary} | "
            f"Conclusão ({conclusion})={truth_str(conclusion_val)}{tag}"
        )

    is_valid = len(counterexamples) == 0
    if is_valid:
        if critical_row_indices:
            verdict = (
                f"Argumento VÁLIDO (Σ ⊨ {conclusion}): em todas as "
                f"{len(critical_row_indices)} linha(s) crítica(s) onde todas as premissas "
                "são verdadeiras, a conclusão também é verdadeira."
            )
        else:
            verdict = (
                f"Argumento VÁLIDO por vacuidade (Σ ⊨ {conclusion}): não existe valoração "
                "que torne todas as premissas simultaneamente verdadeiras."
            )
    else:
        ce_preview = "; ".join(format_valuation(ce) for ce in counterexamples[:3])
        verdict = (
            f"Argumento INVÁLIDO (Σ ⊭ {conclusion}): encontrado(s) {len(counterexamples)} "
            f"contraexemplo(s) onde todas as premissas são V e a conclusão é F ({ce_preview})."
        )

    log.append("---------------------------------------------------------")
    log.append(verdict)

    return SemanticSolveResponse(
        success=True,
        problem=problem,
        method_used="truth_table",
        atoms=atoms,
        is_valid=is_valid,
        verdict=verdict,
        counterexamples=counterexamples,
        critical_row_indices=critical_row_indices,
        truth_table=rows,
        refutation_steps=[],
        log=log,
    )


@dataclass
class _BranchState:
    name: str
    # Maps canonical formula string -> (Expression, truth_value, step_n)
    assigned: Dict[str, Tuple[Expression, bool, int]] = field(default_factory=dict)
    # Tracks which compound formula strings have already been fully decomposed
    expanded: set = field(default_factory=set)

    def clone(self, new_name: str) -> "_BranchState":
        return _BranchState(
            name=new_name,
            assigned=dict(self.assigned),
            expanded=set(self.expanded),
        )


def _solve_by_refutation(
    premises: List[Expression],
    conclusion: Expression,
    atoms: List[str],
    problem: str,
) -> SemanticSolveResponse:
    """
    Semantic refutation (signed analytic tableau / reductio ad absurdum).
    Assumes all premises = V and conclusion = F, propagating forced values
    step-by-step and branching only when strictly necessary.
    """
    steps: List[RefutationStep] = []
    counterexamples: List[Dict[str, bool]] = []
    step_counter = 0

    def record(
        formula_str: str,
        value: bool,
        justification: str,
        branch_name: str,
        refs: Optional[List[int]] = None,
    ) -> int:
        nonlocal step_counter
        step_counter += 1
        steps.append(
            RefutationStep(
                step_n=step_counter,
                formula=formula_str,
                assigned_value=value,
                justification=justification,
                branch=branch_name,
                refs=refs or [],
            )
        )
        return step_counter

    def assign(
        state: _BranchState,
        expr: Expression,
        value: bool,
        justification: str,
        refs: Optional[List[int]] = None,
    ) -> Tuple[bool, Optional[int]]:
        """
        Assigns truth value to expr in state.
        Returns (contradiction_found, step_n).
        """
        key = str(expr)
        if key in state.assigned:
            _, existing_val, existing_step = state.assigned[key]
            if existing_val != value:
                s_num = record(
                    key,
                    value,
                    f"Contradição: {key} deveria ser {truth_str(value)} ({justification}), "
                    f"mas já foi atribuído {truth_str(existing_val)} no passo ({existing_step}). Ramo fechado.",
                    state.name,
                    refs=(refs or []) + [existing_step],
                )
                return True, s_num
            return False, existing_step

        s_num = record(key, value, justification, state.name, refs=refs)
        state.assigned[key] = (expr, value, s_num)
        return False, s_num

    initial_state = _BranchState(name="principal")
    initial_contradiction = False

    for idx, p in enumerate(premises, start=1):
        contradicted, _ = assign(
            initial_state,
            p,
            True,
            f"Premissa ({idx}) assumida verdadeira (V)",
        )
        if contradicted:
            initial_contradiction = True
            break

    if not initial_contradiction:
        contradicted, _ = assign(
            initial_state,
            conclusion,
            False,
            "Hipótese de refutação: assumimos a conclusão falsa (F) para buscar contraexemplo",
        )
        if contradicted:
            initial_contradiction = True

    def explore(state: _BranchState) -> None:
        # Phase 1: Exhaust all deterministic (non-branching & unit) propagations
        changed = True
        while changed:
            changed = False
            for key, (expr, val, src_step) in list(state.assigned.items()):
                if expr.operator is None or key in state.expanded:
                    continue

                op = expr.operator
                if op == "¬" and isinstance(expr.left, Expression):
                    state.expanded.add(key)
                    c, _ = assign(
                        state,
                        expr.left,
                        not val,
                        f"Pela semântica da negação em {key}={truth_str(val)}",
                        refs=[src_step],
                    )
                    if c:
                        return
                    changed = True
                    continue

                if not isinstance(expr.left, Expression) or not isinstance(expr.right, Expression):
                    continue

                left, right = expr.left, expr.right
                l_key, r_key = str(left), str(right)
                l_info = state.assigned.get(l_key)
                r_info = state.assigned.get(r_key)

                # Deterministic alpha rules
                if op == "∧" and val is True:
                    state.expanded.add(key)
                    c1, _ = assign(state, left, True, f"Conjunção verdadeira ({key}=V) exige ambos operandos V", [src_step])
                    if c1:
                        return
                    c2, _ = assign(state, right, True, f"Conjunção verdadeira ({key}=V) exige ambos operandos V", [src_step])
                    if c2:
                        return
                    changed = True
                elif op == "∨" and val is False:
                    state.expanded.add(key)
                    c1, _ = assign(state, left, False, f"Disjunção falsa ({key}=F) exige ambos operandos F", [src_step])
                    if c1:
                        return
                    c2, _ = assign(state, right, False, f"Disjunção falsa ({key}=F) exige ambos operandos F", [src_step])
                    if c2:
                        return
                    changed = True
                elif op == "→" and val is False:
                    state.expanded.add(key)
                    c1, _ = assign(state, left, True, f"Implicação falsa ({key}=F) exige antecedente V", [src_step])
                    if c1:
                        return
                    c2, _ = assign(state, right, False, f"Implicação falsa ({key}=F) exige consequente F", [src_step])
                    if c2:
                        return
                    changed = True

                # Unit propagation on beta rules when one side is already determined
                elif op == "→" and val is True:
                    if l_info and l_info[1] is True:
                        state.expanded.add(key)
                        c, _ = assign(
                            state,
                            right,
                            True,
                            f"Como {key}=V e {l_key}=V, o consequente {r_key} deve ser V",
                            [src_step, l_info[2]],
                        )
                        if c:
                            return
                        changed = True
                    elif r_info and r_info[1] is False:
                        state.expanded.add(key)
                        c, _ = assign(
                            state,
                            left,
                            False,
                            f"Como {key}=V e {r_key}=F, o antecedente {l_key} deve ser F",
                            [src_step, r_info[2]],
                        )
                        if c:
                            return
                        changed = True
                    elif (l_info and l_info[1] is False) or (r_info and r_info[1] is True):
                        state.expanded.add(key)

                elif op == "∨" and val is True:
                    if l_info and l_info[1] is False:
                        state.expanded.add(key)
                        c, _ = assign(
                            state,
                            right,
                            True,
                            f"Como {key}=V e {l_key}=F, o outro termo {r_key} deve ser V",
                            [src_step, l_info[2]],
                        )
                        if c:
                            return
                        changed = True
                    elif r_info and r_info[1] is False:
                        state.expanded.add(key)
                        c, _ = assign(
                            state,
                            left,
                            True,
                            f"Como {key}=V e {r_key}=F, o outro termo {l_key} deve ser V",
                            [src_step, r_info[2]],
                        )
                        if c:
                            return
                        changed = True
                    elif (l_info and l_info[1] is True) or (r_info and r_info[1] is True):
                        state.expanded.add(key)

                elif op == "∧" and val is False:
                    if l_info and l_info[1] is True:
                        state.expanded.add(key)
                        c, _ = assign(
                            state,
                            right,
                            False,
                            f"Como {key}=F e {l_key}=V, o outro termo {r_key} deve ser F",
                            [src_step, l_info[2]],
                        )
                        if c:
                            return
                        changed = True
                    elif r_info and r_info[1] is True:
                        state.expanded.add(key)
                        c, _ = assign(
                            state,
                            left,
                            False,
                            f"Como {key}=F e {r_key}=V, o outro termo {l_key} deve ser F",
                            [src_step, r_info[2]],
                        )
                        if c:
                            return
                        changed = True
                    elif (l_info and l_info[1] is False) or (r_info and r_info[1] is False):
                        state.expanded.add(key)

                elif op == "↔":
                    if l_info:
                        state.expanded.add(key)
                        expected_r = l_info[1] if val else (not l_info[1])
                        c, _ = assign(
                            state,
                            right,
                            expected_r,
                            f"Como {key}={truth_str(val)} e {l_key}={truth_str(l_info[1])}, {r_key} deve ser {truth_str(expected_r)}",
                            [src_step, l_info[2]],
                        )
                        if c:
                            return
                        changed = True
                    elif r_info:
                        state.expanded.add(key)
                        expected_l = r_info[1] if val else (not r_info[1])
                        c, _ = assign(
                            state,
                            left,
                            expected_l,
                            f"Como {key}={truth_str(val)} e {r_key}={truth_str(r_info[1])}, {l_key} deve ser {truth_str(expected_l)}",
                            [src_step, r_info[2]],
                        )
                        if c:
                            return
                        changed = True

        # Phase 2: Find first unexpanded branching (beta) formula
        beta_candidate = None
        for key, (expr, val, src_step) in state.assigned.items():
            if expr.operator is not None and key not in state.expanded:
                beta_candidate = (key, expr, val, src_step)
                break

        if beta_candidate is None:
            # Open branch -> build counterexample valuation
            valuation: Dict[str, bool] = {}
            for atom in atoms:
                if atom in state.assigned:
                    valuation[atom] = state.assigned[atom][1]
                else:
                    valuation[atom] = False
            # Confirm it is genuinely a counterexample
            if all(evaluate_expression(p, valuation) for p in premises) and (
                not evaluate_expression(conclusion, valuation)
            ):
                if valuation not in counterexamples:
                    counterexamples.append(valuation)
                    record(
                        format_valuation(valuation),
                        False,
                        f"Ramo aberto consistente! Contraexemplo encontrado: {format_valuation(valuation)}",
                        state.name,
                    )
            return

        key, expr, val, src_step = beta_candidate
        left, right = expr.left, expr.right
        state.expanded.add(key)

        branches_spec: List[Tuple[str, List[Tuple[Expression, bool, str]]]] = []
        if expr.operator == "→" and val is True:
            branches_spec = [
                (f"{state.name}.1", [(left, False, f"Ramificação de {key}=V (caso 1: antecedente F)")]),
                (f"{state.name}.2", [(right, True, f"Ramificação de {key}=V (caso 2: consequente V)")]),
            ]
        elif expr.operator == "∨" and val is True:
            branches_spec = [
                (f"{state.name}.1", [(left, True, f"Ramificação de {key}=V (caso 1: termo esquerdo V)")]),
                (f"{state.name}.2", [(right, True, f"Ramificação de {key}=V (caso 2: termo direito V)")]),
            ]
        elif expr.operator == "∧" and val is False:
            branches_spec = [
                (f"{state.name}.1", [(left, False, f"Ramificação de {key}=F (caso 1: termo esquerdo F)")]),
                (f"{state.name}.2", [(right, False, f"Ramificação de {key}=F (caso 2: termo direito F)")]),
            ]
        elif expr.operator == "↔" and val is True:
            branches_spec = [
                (
                    f"{state.name}.1",
                    [
                        (left, True, f"Ramificação de {key}=V (caso 1: ambos V)"),
                        (right, True, f"Ramificação de {key}=V (caso 1: ambos V)"),
                    ],
                ),
                (
                    f"{state.name}.2",
                    [
                        (left, False, f"Ramificação de {key}=V (caso 2: ambos F)"),
                        (right, False, f"Ramificação de {key}=V (caso 2: ambos F)"),
                    ],
                ),
            ]
        elif expr.operator == "↔" and val is False:
            branches_spec = [
                (
                    f"{state.name}.1",
                    [
                        (left, True, f"Ramificação de {key}=F (caso 1: esquerdo V, direito F)"),
                        (right, False, f"Ramificação de {key}=F (caso 1: esquerdo V, direito F)"),
                    ],
                ),
                (
                    f"{state.name}.2",
                    [
                        (left, False, f"Ramificação de {key}=F (caso 2: esquerdo F, direito V)"),
                        (right, True, f"Ramificação de {key}=F (caso 2: esquerdo F, direito V)"),
                    ],
                ),
            ]

        for b_name, assignments in branches_spec:
            b_state = state.clone(b_name)
            contradicted = False
            for target_expr, target_val, reason in assignments:
                c, _ = assign(b_state, target_expr, target_val, reason, refs=[src_step])
                if c:
                    contradicted = True
                    break
            if not contradicted:
                explore(b_state)

    if not initial_contradiction:
        explore(initial_state)

    is_valid = len(counterexamples) == 0
    if is_valid:
        verdict = (
            f"Argumento VÁLIDO (Σ ⊨ {conclusion}): todos os ramos da refutação semântica "
            "levaram a contradição, provando que é impossível tornar todas as premissas V e a conclusão F."
        )
    else:
        ce_preview = "; ".join(format_valuation(ce) for ce in counterexamples[:3])
        verdict = (
            f"Argumento INVÁLIDO (Σ ⊭ {conclusion}): a refutação encontrou contraexemplo "
            f"consistente ({ce_preview})."
        )

    log = [
        problem,
        "Método: Refutação Semântica (Redução ao Absurdo)",
        f"Átomos proposicionais: {', '.join(atoms)}",
        "---------------------------------------------------------",
    ]
    for st in steps:
        ref_str = f" [refs: {', '.join(map(str, st.refs))}]" if st.refs else ""
        log.append(
            f"({st.step_n}) [{st.branch}] v({st.formula}) = {truth_str(st.assigned_value)} | "
            f"{st.justification}{ref_str}"
        )
    log.append("---------------------------------------------------------")
    log.append(verdict)

    return SemanticSolveResponse(
        success=True,
        problem=problem,
        method_used="refutation",
        atoms=atoms,
        is_valid=is_valid,
        verdict=verdict,
        counterexamples=counterexamples,
        critical_row_indices=[],
        truth_table=[],
        refutation_steps=steps,
        log=log,
    )


def solve_semantic(
    sentences: List[str],
    conclusion: str,
    method: SemanticMethod = "auto",
) -> SemanticSolveResponse:
    """Solves logical consequence (Σ ⊨ α) via Truth Table or Semantic Refutation."""
    premises = [parse_expression(s) for s in sentences]
    conclusion_expr = parse_expression(conclusion)
    atoms = extract_atoms(premises + [conclusion_expr])

    problem = (
        "Problema (Consequência Lógica): "
        + ", ".join(str(p) for p in premises)
        + f" ⊨ {conclusion_expr}"
    )

    chosen = method
    if chosen == "auto":
        chosen = "truth_table" if len(atoms) <= MAX_TRUTH_TABLE_ATOMS else "refutation"

    if chosen == "truth_table":
        return _solve_by_truth_table(premises, conclusion_expr, atoms, problem)

    return _solve_by_refutation(premises, conclusion_expr, atoms, problem)
