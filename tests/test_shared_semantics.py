import pytest
from shared.logic import (
    evaluate_expression,
    extract_atoms,
    extract_subformulas,
    generate_valuations,
    parse_bool_value,
    parse_expression,
)


def test_parse_expression_precedence_and_outer_parens():
    expr = parse_expression("Child ∧ Female → Girl")
    assert expr.operator == "→"
    assert expr.left.operator == "∧"
    assert str(expr.right) == "Girl"

    wrapped = parse_expression("(A → B)")
    assert wrapped.operator == "→"
    assert str(wrapped) == "A → B"


def test_parse_ascii_normalization():
    expr = parse_expression("(p -> q) && ~r")
    assert expr.operator == "∧"
    assert str(expr) == "(p → q) ∧ ¬r"


def test_extract_atoms_and_subformulas():
    e1 = parse_expression("A → B")
    e2 = parse_expression("¬B ∨ C")
    assert extract_atoms([e1, e2]) == ["A", "B", "C"]
    subs = extract_subformulas(e2)
    assert [str(s) for s in subs] == ["¬B", "¬B ∨ C"]


def test_evaluate_all_connectives():
    assert evaluate_expression(parse_expression("¬p"), {"p": True}) is False
    assert evaluate_expression(parse_expression("¬p"), {"p": False}) is True

    assert evaluate_expression(parse_expression("p ∧ q"), {"p": True, "q": True}) is True
    assert evaluate_expression(parse_expression("p ∧ q"), {"p": True, "q": False}) is False

    assert evaluate_expression(parse_expression("p ∨ q"), {"p": False, "q": False}) is False
    assert evaluate_expression(parse_expression("p ∨ q"), {"p": False, "q": True}) is True

    assert evaluate_expression(parse_expression("p → q"), {"p": True, "q": False}) is False
    assert evaluate_expression(parse_expression("p → q"), {"p": False, "q": False}) is True

    assert evaluate_expression(parse_expression("p ↔ q"), {"p": False, "q": False}) is True
    assert evaluate_expression(parse_expression("p ↔ q"), {"p": True, "q": False}) is False


def test_generate_valuations_and_bool_parser():
    vals = generate_valuations(["p", "q"])
    assert len(vals) == 4
    assert vals[0] == {"p": True, "q": True}
    assert vals[-1] == {"p": False, "q": False}

    assert parse_bool_value("V") is True
    assert parse_bool_value("f") is False
    with pytest.raises(ValueError):
        parse_bool_value("talvez")
