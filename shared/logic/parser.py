from .expression import Expression

# Precedence from lowest (split first) to highest (bind tightest)
BINARY_PRECEDENCE = ("↔", "→", "∨", "∧")


def normalize_expression_str(input_str: str) -> str:
    """Normalizes common ASCII logical operators to canonical Unicode symbols."""
    normalized = input_str.strip()
    normalized = normalized.replace("<->", "↔").replace("->", "→").replace("~", "¬")
    normalized = normalized.replace("&&", "∧").replace("&", "∧").replace("^", "∧")
    normalized = normalized.replace("||", "∨")
    return normalized


def is_balanced(input_str: str) -> bool:
    """Verifies whether parentheses in an expression string are balanced."""
    depth = 0
    for char in input_str:
        if char == "(":
            depth += 1
        elif char == ")":
            depth -= 1
            if depth < 0:
                return False
    return depth == 0


def _strip_outer_parens(expr_str: str) -> str:
    """Strips redundant outer parentheses only when the opening '(' matches the final ')'."""
    s = expr_str.strip()
    while s.startswith("(") and s.endswith(")"):
        depth = 0
        wraps_entire = True
        for i, ch in enumerate(s):
            if ch == "(":
                depth += 1
            elif ch == ")":
                depth -= 1
                if depth == 0 and i < len(s) - 1:
                    wraps_entire = False
                    break
        if wraps_entire and depth == 0:
            s = s[1:-1].strip()
        else:
            break
    return s


def parse_expression(input_str: str) -> Expression:
    """Converts a propositional logic formula string into an Expression AST."""
    if not isinstance(input_str, str) or not input_str.strip():
        raise ValueError("Expressão lógica vazia.")

    cleaned = normalize_expression_str(input_str)
    if not is_balanced(cleaned):
        raise ValueError("Parênteses desbalanceados na expressão!")

    cleaned = _strip_outer_parens(cleaned)
    if not cleaned:
        raise ValueError("Expressão lógica vazia após remoção de parênteses.")

    # Split by lowest-precedence binary connective at parenthesis depth 0
    for target_op in BINARY_PRECEDENCE:
        depth = 0
        # Right-associative for '→' and '↔' (scan left-to-right); left-associative for '∨' and '∧' (scan right-to-left)
        indices = (
            range(len(cleaned))
            if target_op in ("→", "↔")
            else range(len(cleaned) - 1, -1, -1)
        )
        # Compute depth map left-to-right first
        depths = []
        d = 0
        for ch in cleaned:
            if ch == "(":
                d += 1
            elif ch == ")":
                d -= 1
            depths.append(d)

        for i in indices:
            if cleaned[i] == target_op and depths[i] == 0:
                p_left = cleaned[:i].strip()
                p_right = cleaned[i + 1 :].strip()
                if not p_left or not p_right:
                    raise ValueError(f"Operando ausente ao redor de '{target_op}' em '{cleaned}'.")
                left = parse_expression(p_left)
                right = parse_expression(p_right)
                return Expression(operator=target_op, left=left, right=right)

    # Unary negation (¬)
    if cleaned.startswith("¬"):
        p_inner = cleaned[1:].strip()
        if not p_inner:
            raise ValueError("Operando ausente após negação '¬'.")
        inner_expr = parse_expression(p_inner)
        return Expression(operator="¬", left=inner_expr)

    # Atomic proposition
    return Expression(left=cleaned)
