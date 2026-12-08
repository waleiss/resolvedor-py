import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Literal, Optional
from shared.contracts import ReasoningMode
from shared.logic import extract_atoms, parse_bool_value, parse_expression

TRUTH_TOKENS = {"v", "f", "t", "true", "false", "1", "0", "verdadeiro", "falso"}


@dataclass
class ClassifiedSubmission:
    mode: ReasoningMode
    semantic_method: Optional[Literal["truth_table", "refutation"]] = None
    syntactic_inferences: List[str] = field(default_factory=list)
    semantic_payload: Optional[Dict[str, Any]] = None
    detection_reason: str = ""


def _is_truth_token(text: str) -> bool:
    return text.strip().lower() in TRUTH_TOKENS


def _is_separator_row(line: str) -> bool:
    cleaned = line.replace("|", "").replace("-", "").replace(":", "").replace("+", "").strip()
    return cleaned == ""


def _extract_verdict(line: str) -> Optional[Literal["valido", "invalido"]]:
    stripped = line.strip()
    if "|" in stripped and not stripped.lower().startswith(("veredito", "conclus")):
        return None
    norm = (
        stripped.lower()
        .replace("á", "a")
        .replace("ã", "a")
        .replace("é", "e")
        .replace("í", "i")
        .replace("ó", "o")
    )
    # Match explicit verdict statements
    if re.match(r"^(?:veredito|conclusao|resultado|argumento)?\s*[:\-]?\s*(?:argumento\s+)?invalido\b", norm):
        return "invalido"
    if re.match(r"^(?:veredito|conclusao|resultado|argumento)?\s*[:\-]?\s*(?:argumento\s+)?valido\b", norm):
        return "valido"
    if "nao e consequencia logica" in norm or "⊭" in stripped:
        return "invalido"
    if "e consequencia logica" in norm or "⊨" in stripped:
        return "valido"
    return None


def _extract_counterexample(line: str) -> Optional[Dict[str, str]]:
    stripped = line.strip()
    norm = stripped.lower().replace("-", "")
    if not norm.startswith("contraexemplo"):
        return None
    body = re.sub(r"^contra-?exemplo\s*[:\-]?\s*", "", stripped, flags=re.IGNORECASE)
    pairs = re.findall(r"([A-Za-z][A-Za-z0-9_]*)\s*=\s*([VvFfTt]|True|False|1|0)", body)
    if not pairs:
        return None
    return {atom: val for atom, val in pairs}


def _is_refutation_line(line: str) -> bool:
    stripped = line.strip()
    if "|" not in stripped:
        return False
    parts = [p.strip() for p in stripped.split("|")]
    if len(parts) < 2:
        return False
    col2 = parts[1]
    norm_col2 = col2.lower().replace("ç", "c").replace("ã", "a")
    if "contradic" in norm_col2 or "absurdo" in norm_col2 or "⊥" in col2:
        return True
    if re.match(r"^v\(.+\)\s*=\s*([VvFfTt]|True|False|1|0)$", col2):
        return True
    if re.match(r"^.+?=\s*([VvFfTt]|True|False|1|0)$", col2) and re.match(r"^\(?\d+\)?$", parts[0]):
        return True
    return False


def _parse_kv_pairs(text: str) -> Dict[str, str]:
    """Parses comma/semicolon-separated `formula = V/F` assignments."""
    result: Dict[str, str] = {}
    for chunk in re.split(r"[,;]", text):
        chunk = chunk.strip()
        if "=" not in chunk:
            continue
        lhs, rhs = chunk.rsplit("=", 1)
        lhs = lhs.strip()
        rhs = rhs.strip()
        if lhs and _is_truth_token(rhs):
            result[lhs] = rhs
    return result


def _try_parse_truth_table(
    premises: List[str],
    conclusion: str,
    table_lines: List[str],
    atoms: List[str],
) -> Optional[List[Dict[str, Any]]]:
    """
    Parses textual truth tables submitted in either:
    1) Pipe-delimited table with header:
         p | q | p → q | p | q
         V | V | V | V | V
    2) Pipe-delimited truth-only rows (inferred columns: atoms + premises + conclusion):
         V | V | V | V | V
    3) Key=Value rows:
         p=V, q=V | p → q=V, p=V | q=V
    """
    non_sep = [ln.strip() for ln in table_lines if ln.strip() and not _is_separator_row(ln)]
    if not non_sep:
        return None

    parsed_premises = [parse_expression(p) for p in premises]
    premise_canonical = [str(p) for p in parsed_premises]
    conclusion_canonical = str(parse_expression(conclusion))

    # Format 3: Key=Value rows (e.g. "p=V, q=V | p → q=V | q=V")
    if all("=" in ln for ln in non_sep):
        rows: List[Dict[str, Any]] = []
        for ln in non_sep:
            all_pairs: Dict[str, str] = {}
            for section in ln.split("|"):
                all_pairs.update(_parse_kv_pairs(section))
            if not all_pairs:
                return None

            valuation: Dict[str, str] = {}
            premise_values: Dict[str, str] = {}
            conclusion_value: Optional[str] = None

            for raw_k, raw_v in all_pairs.items():
                try:
                    k_canon = str(parse_expression(raw_k))
                except Exception:
                    k_canon = raw_k.strip()

                if k_canon in atoms and k_canon not in valuation:
                    valuation[k_canon] = raw_v
                if k_canon in premise_canonical:
                    premise_values[k_canon] = raw_v
                if k_canon == conclusion_canonical:
                    conclusion_value = raw_v

            if not valuation:
                return None
            if conclusion_value is None and conclusion_canonical in valuation:
                conclusion_value = valuation[conclusion_canonical]
            if conclusion_value is None:
                return None

            rows.append(
                {
                    "valuation": valuation,
                    "premise_values": premise_values,
                    "conclusion_value": conclusion_value,
                }
            )
        return rows if rows else None

    # Format 1 & 2: Pipe-delimited table
    split_rows = [[cell.strip() for cell in ln.strip("|").split("|")] for ln in non_sep]
    if any(len(cols) < len(atoms) + 1 for cols in split_rows):
        return None

    first_row = split_rows[0]
    first_row_is_values = all(_is_truth_token(cell) for cell in first_row)

    headers: List[str]
    data_rows: List[List[str]]
    if first_row_is_values:
        # Infer column headers: atoms + premises + conclusion (or atoms + non-atomic premises + conclusion)
        expected_full = atoms + premise_canonical + [conclusion_canonical]
        non_atomic_premises = [p for p in premise_canonical if p not in atoms]
        expected_compact = atoms + non_atomic_premises + [conclusion_canonical]
        if len(first_row) == len(expected_full):
            headers = expected_full
        elif len(first_row) == len(expected_compact):
            headers = expected_compact
        else:
            # Map first len(atoms) to atoms, last to conclusion, middle to premises in order
            middle_count = len(first_row) - len(atoms) - 1
            headers = atoms + premise_canonical[: max(0, middle_count)] + [conclusion_canonical]
        data_rows = split_rows
    else:
        headers = first_row
        data_rows = split_rows[1:]

    if not data_rows:
        return None
    if not all(len(r) == len(headers) and all(_is_truth_token(c) for c in r) for r in data_rows):
        return None

    canonical_headers: List[str] = []
    for h in headers:
        try:
            canonical_headers.append(str(parse_expression(h)))
        except Exception:
            canonical_headers.append(h.strip())

    parsed_rows: List[Dict[str, Any]] = []
    for cells in data_rows:
        valuation: Dict[str, str] = {}
        premise_values: Dict[str, str] = {}
        conclusion_value: Optional[str] = None

        # Assign atom valuations from first occurrences of each atom
        for idx, (col_name, val_str) in enumerate(zip(canonical_headers, cells)):
            if col_name in atoms and col_name not in valuation:
                valuation[col_name] = val_str

        # Last column is treated as conclusion if it matches conclusion (or fallback last col)
        last_idx = len(canonical_headers) - 1
        if canonical_headers[last_idx] == conclusion_canonical:
            conclusion_value = cells[last_idx]
        else:
            for idx in range(last_idx, -1, -1):
                if canonical_headers[idx] == conclusion_canonical:
                    conclusion_value = cells[idx]
                    break
        if conclusion_value is None:
            conclusion_value = cells[last_idx]

        # Middle / matching columns map to premises (prefer later columns when an atom is also a premise)
        for idx, (col_name, val_str) in enumerate(zip(canonical_headers, cells)):
            if idx == last_idx and col_name == conclusion_canonical and col_name not in premise_canonical:
                continue
            if col_name in premise_canonical:
                # If col appears both as atom column and later premise column, later overwrites intentionally
                premise_values[col_name] = val_str

        parsed_rows.append(
            {
                "valuation": valuation,
                "premise_values": premise_values,
                "conclusion_value": conclusion_value,
            }
        )

    return parsed_rows if parsed_rows else None


def parse_and_classify_submission(
    premises: List[str],
    conclusion: str,
    lines: List[str],
) -> ClassifiedSubmission:
    """
    Função de Interpretação do Agente Mediador para o input único 'Sua Solução Final:'.
    Detecta automaticamente se o estudante enviou:
      1. Prova Sintática (Dedução Natural: Σ ⊢ α)
      2. Consequência Lógica Semântica (Tabela-Verdade, Refutação Semântica ou Contraexemplo: Σ ⊨ α)
    """
    cleaned_lines = [str(ln).strip() for ln in lines if str(ln).strip()]
    if not cleaned_lines:
        return ClassifiedSubmission(
            mode="syntactic",
            syntactic_inferences=[],
            detection_reason="Entrada vazia; padrão sintático.",
        )

    parsed_premises = [parse_expression(p) for p in premises]
    parsed_conclusion = parse_expression(conclusion)
    atoms = extract_atoms(parsed_premises + [parsed_conclusion])

    verdict: Optional[Literal["valido", "invalido"]] = None
    counterexample: Optional[Dict[str, str]] = None
    body_lines: List[str] = []

    for ln in cleaned_lines:
        ce = _extract_counterexample(ln)
        if ce is not None:
            counterexample = ce
            continue
        v = _extract_verdict(ln)
        if v is not None:
            verdict = v
            continue
        body_lines.append(ln)

    # 1. Check Semantic Refutation (lines with v(expr)=V/F or CONTRADICAO)
    refutation_matches = [ln for ln in body_lines if _is_refutation_line(ln)]
    if refutation_matches:
        payload: Dict[str, Any] = {
            "premises": premises,
            "conclusion": conclusion,
            "method": "refutation",
            "refutation_steps": body_lines,
        }
        if verdict is not None:
            payload["student_verdict"] = verdict
        if counterexample is not None:
            payload["student_counterexample"] = counterexample
        return ClassifiedSubmission(
            mode="semantic",
            semantic_method="refutation",
            semantic_payload=payload,
            detection_reason="Detectados passos de atribuição de valor-verdade / refutação semântica (Σ ⊨ α).",
        )

    # 2. Check Truth Table (pipe table or key=value rows)
    parsed_table = _try_parse_truth_table(premises, conclusion, body_lines, atoms)
    if parsed_table is not None:
        payload = {
            "premises": premises,
            "conclusion": conclusion,
            "method": "truth_table",
            "student_rows": parsed_table,
        }
        if verdict is not None:
            payload["student_verdict"] = verdict
        if counterexample is not None:
            payload["student_counterexample"] = counterexample
        return ClassifiedSubmission(
            mode="semantic",
            semantic_method="truth_table",
            semantic_payload=payload,
            detection_reason=f"Detectada tabela-verdade com {len(parsed_table)} linha(s) de valoração (Σ ⊨ α).",
        )

    # 3. Check Verdict / Counterexample-only semantic submission
    if (verdict is not None or counterexample is not None) and not body_lines:
        payload = {
            "premises": premises,
            "conclusion": conclusion,
            "method": "truth_table",
            "student_rows": [],
        }
        if verdict is not None:
            payload["student_verdict"] = verdict
        if counterexample is not None:
            payload["student_counterexample"] = counterexample
        return ClassifiedSubmission(
            mode="semantic",
            semantic_method="truth_table",
            semantic_payload=payload,
            detection_reason="Detectado veredito/contraexemplo de consequência lógica semântica (Σ ⊨ α).",
        )

    # 4. Default: Syntactic Proof (Dedução Natural: Σ ⊢ α)
    return ClassifiedSubmission(
        mode="syntactic",
        syntactic_inferences=cleaned_lines,
        detection_reason="Detectados passos de prova por dedução natural / regras de inferência (Σ ⊢ α).",
    )
