import re
import time
from typing import List
from shared.contracts import SyntacticSolveResponse
from shared.logic import build_solver_rules, filter_relevant_steps, parse_expression


def extract_solver_steps(log: List[str]) -> List[str]:
    """Extracts only derived inference lines below the separator bar."""
    separator_index = -1
    for i, line in enumerate(log):
        if isinstance(line, str) and line.startswith("---"):
            separator_index = i
            break
    if separator_index >= 0:
        return [line for line in log[separator_index + 1 :] if isinstance(line, str) and line.strip()]
    return [line for line in log if isinstance(line, str) and line.strip()]


def extract_rules_used(steps: List[str]) -> List[str]:
    """Extracts unique rule names appearing in syntactic solver steps."""
    rules_used: List[str] = []
    for step in steps:
        if "|" in step:
            parts = [p.strip() for p in step.split("|")]
            candidate = parts[2] if len(parts) >= 3 else ""
        else:
            parts = [p.strip() for p in re.split(r"\s{2,}", step.strip())]
            candidate = parts[1] if len(parts) >= 2 else ""
        if candidate and candidate not in rules_used:
            rules_used.append(candidate)
    return rules_used


def solve_syntactic(
    sentences: List[str],
    conclusion: str,
    time_limit: float = 10.0,
) -> SyntacticSolveResponse:
    """Runs the symbolic syntactic forward-chaining inference solver (Σ ⊢ α)."""
    memory = [parse_expression(sentence) for sentence in sentences]
    conclusion_expr = parse_expression(conclusion)

    problem = "Problema: " + ", ".join(str(expr) for expr in memory) + f" ⊢ {conclusion_expr}"
    log: List[str] = [problem]
    for expr in memory:
        log.append(f"({len(log)}) {expr}")
    log.append("---------------------------------------------------------")

    rules = build_solver_rules()
    start_time = time.time()
    reached = conclusion_expr in memory

    while not reached:
        if time.time() - start_time > time_limit:
            log.append("Tempo limite excedido. A conclusão não foi alcançada.")
            break
        progress = False
        for rule in rules:
            if conclusion_expr not in memory:
                before_len = len(memory)
                rule.update(memory, log, conclusion_expr)
                if len(memory) > before_len:
                    progress = True
            if conclusion_expr in memory:
                reached = True
                break
        if not progress and not reached:
            # One extra pass in case rules depend on newly added items in reverse order
            for rule in rules:
                if conclusion_expr not in memory:
                    before_len = len(memory)
                    rule.update(memory, log, conclusion_expr)
                    if len(memory) > before_len:
                        progress = True
                if conclusion_expr in memory:
                    reached = True
                    break
            if not progress:
                log.append("Não foi possível derivar a conclusão com as regras disponíveis.")
                break

    if reached:
        relevant_indices = filter_relevant_steps(log, len(log) - 1)
        log = [step for i, step in enumerate(log) if i in relevant_indices]

    steps = extract_solver_steps(log)
    rules_used = extract_rules_used(steps)

    return SyntacticSolveResponse(
        success=reached,
        problem=problem,
        log=log,
        steps=steps,
        rules_used=rules_used,
        conclusion_reached=reached,
    )
