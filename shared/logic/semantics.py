from itertools import product
from typing import Any, Dict, List, Sequence
from .expression import Expression

MAX_TRUTH_TABLE_ATOMS = 10

CONNECTIVE_NAMES = {
    "¬": "Negação (¬)",
    "∧": "Conjunção (∧)",
    "∨": "Disjunção (∨)",
    "→": "Implicação (→)",
    "↔": "Bi-implicação (↔)",
    None: "Proposição Atômica",
}


def get_connective_name(expr: Expression) -> str:
    """Returns the Portuguese name of the primary connective of an Expression."""
    return CONNECTIVE_NAMES.get(expr.operator, str(expr.operator))


def extract_atoms(expressions: Sequence[Expression]) -> List[str]:
    """Extracts sorted unique atomic proposition symbols from one or more Expressions."""
    atoms = set()

    def _walk(node: Expression) -> None:
        if node.operator is None:
            atoms.add(str(node.left))
            return
        if isinstance(node.left, Expression):
            _walk(node.left)
        if isinstance(node.right, Expression):
            _walk(node.right)

    for expr in expressions:
        _walk(expr)

    return sorted(atoms)


def extract_subformulas(expr: Expression) -> List[Expression]:
    """Extracts unique subformulas in bottom-up order (excluding bare atoms unless standalone)."""
    collected: List[Expression] = []

    def _walk(node: Expression) -> None:
        if node.operator is None:
            return
        if isinstance(node.left, Expression):
            _walk(node.left)
        if isinstance(node.right, Expression):
            _walk(node.right)
        if node not in collected:
            collected.append(node)

    _walk(expr)
    return collected


def evaluate_expression(expr: Expression, valuation: Dict[str, bool]) -> bool:
    """Evaluates a propositional logic Expression under a given truth valuation."""
    if expr.operator is None:
        atom = str(expr.left)
        if atom not in valuation:
            raise KeyError(f"Átomo proposicional '{atom}' ausente na valoração.")
        return bool(valuation[atom])

    if expr.operator == "¬":
        if not isinstance(expr.left, Expression):
            raise ValueError("Operando inválido para negação.")
        return not evaluate_expression(expr.left, valuation)

    if not isinstance(expr.left, Expression) or not isinstance(expr.right, Expression):
        raise ValueError(f"Operandos inválidos para o operador '{expr.operator}'.")

    left_val = evaluate_expression(expr.left, valuation)
    right_val = evaluate_expression(expr.right, valuation)

    if expr.operator == "∧":
        return left_val and right_val
    if expr.operator == "∨":
        return left_val or right_val
    if expr.operator == "→":
        return (not left_val) or right_val
    if expr.operator == "↔":
        return left_val == right_val

    raise ValueError(f"Operador lógico desconhecido: '{expr.operator}'.")


def generate_valuations(atoms: List[str]) -> List[Dict[str, bool]]:
    """
    Generates all 2^n truth valuations in textbook order (V first, F second).
    Raises ValueError if the number of atoms exceeds MAX_TRUTH_TABLE_ATOMS.
    """
    if len(atoms) > MAX_TRUTH_TABLE_ATOMS:
        raise ValueError(
            f"Número de átomos ({len(atoms)}) excede o limite de {MAX_TRUTH_TABLE_ATOMS} "
            "para tabela-verdade completa. Utilize o método de refutação semântica."
        )
    valuations: List[Dict[str, bool]] = []
    for combo in product((True, False), repeat=len(atoms)):
        valuations.append(dict(zip(atoms, combo)))
    return valuations


def truth_str(value: bool) -> str:
    """Formats a boolean value using Portuguese truth notation ('V' / 'F')."""
    return "V" if value else "F"


def parse_bool_value(raw: Any) -> bool:
    """Parses boolean truth representations ('V', 'F', 'T', 'True', 'False', 1, 0)."""
    if isinstance(raw, bool):
        return raw
    if isinstance(raw, (int, float)) and raw in (0, 1):
        return bool(raw)
    if isinstance(raw, str):
        token = raw.strip().upper()
        if token in ("V", "T", "TRUE", "1", "VERDADEIRO"):
            return True
        if token in ("F", "FALSE", "0", "FALSO"):
            return False
    raise ValueError(f"Valor lógico inválido: '{raw}'. Use V/F ou True/False.")


def format_valuation(valuation: Dict[str, bool]) -> str:
    """Formats a valuation dict cleanly, e.g. 'A=V, B=F'."""
    return ", ".join(f"{atom}={truth_str(val)}" for atom, val in valuation.items())
