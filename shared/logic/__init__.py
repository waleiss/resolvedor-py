from .expression import Expression
from .parser import parse_expression, is_balanced, normalize_expression_str
from .filter_steps import filter_relevant_steps, extract_references
from .semantics import (
    MAX_TRUTH_TABLE_ATOMS,
    evaluate_expression,
    extract_atoms,
    extract_subformulas,
    format_valuation,
    generate_valuations,
    get_connective_name,
    parse_bool_value,
    truth_str,
)
from .rules import (
    Addition,
    Associativity,
    Commutativity,
    Conjunction,
    ConstructiveDilemma,
    DeMorgan,
    DisjunctiveSyllogism,
    Distributivity,
    DoubleNegation,
    Exportation,
    HypotheticalSyllogism,
    MaterialEquivalence,
    MaterialImplication,
    ModusPonens,
    ModusTollens,
    Simplification,
    Transposition,
)


def build_solver_rules():
    """Returns a fresh ordered list of syntactic inference/equivalence rules."""
    return [
        DisjunctiveSyllogism(),
        ModusTollens(),
        MaterialEquivalence(),
        ModusPonens(),
        HypotheticalSyllogism(),
        Transposition(),
        Associativity(),
        Commutativity(),
        Distributivity(),
        DeMorgan(),
        ConstructiveDilemma(),
        Exportation(),
        MaterialImplication(),
        Conjunction(),
        Simplification(),
        DoubleNegation(),
        Addition(),
    ]


def build_evaluator_rules_dict():
    """Returns a fresh dictionary mapping Portuguese rule names to rule verifiers."""
    return {
        "Silogismo Disjuntivo": DisjunctiveSyllogism(),
        "Modus Tollens": ModusTollens(),
        "Equivalência Material": MaterialEquivalence(),
        "Modus Ponens": ModusPonens(),
        "Silogismo Hipotético": HypotheticalSyllogism(),
        "Transposição": Transposition(),
        "Associatividade": Associativity(),
        "Comutatividade": Commutativity(),
        "Distributividade": Distributivity(),
        "De Morgan": DeMorgan(),
        "Dilema Construtivo": ConstructiveDilemma(),
        "Exportação": Exportation(),
        "Implicação Material": MaterialImplication(),
        "Conjunção": Conjunction(),
        "Simplificação": Simplification(),
        "Dupla Negação": DoubleNegation(),
        "Adição": Addition(),
    }


__all__ = [
    "Expression",
    "parse_expression",
    "is_balanced",
    "normalize_expression_str",
    "filter_relevant_steps",
    "extract_references",
    "MAX_TRUTH_TABLE_ATOMS",
    "evaluate_expression",
    "extract_atoms",
    "extract_subformulas",
    "format_valuation",
    "generate_valuations",
    "get_connective_name",
    "parse_bool_value",
    "truth_str",
    "build_solver_rules",
    "build_evaluator_rules_dict",
]
