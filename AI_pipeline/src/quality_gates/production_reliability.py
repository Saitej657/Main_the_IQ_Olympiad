"""
Production reliability gates for Olympiad papers.

Catches defects that leave a numerically “correct” key but fail assessment quality:
- painted-cube category omitted
- unclear exclusion rules
- claim/evaluation stems with numeric-only options
- near-duplicate claim + counterexample tasks
- recursive / subscript notation left raw in stems
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Tuple

from src.schemas.question import CanonicalQuestion

_PAINTED_CUBE_CATEGORY = re.compile(
    r"(?:exactly\s+\d+|no)\s+faces?\s+painted|"
    r"have\s+(?:exactly\s+\d+|no)\s+face|"
    r"\bcorners?\b.*painted|painted.*\bcorners?\b|"
    r"\bedges?\b.*painted|unpainted\s+interior|"
    r"face-centr|faces?\s+painted\?",
    re.I,
)

_VAGUE_PAINTED_ASK = re.compile(
    r"painted-face count|painted face count|how many .+ are painted\?$|"
    r"what value must the painted",
    re.I,
)

_EXCLUSION_CUE = re.compile(
    r"\b(?:exclu\w+|except|among the (?:rest|remaining)|if the lowest value is excluded)\b",
    re.I,
)

_EXCLUSION_HAS_REFERENT = re.compile(
    r"exclu\w+\s+(?:from|of)\s+\w+|"
    r"if\s+[A-Z][a-z]+\s+is\s+excluded|"
    r"exclu\w+\s+\([^)]+\)|"
    r"drop all .{5,80}|"
    r"exclu\w+ .{0,40}(group|team|value of|reading|row|column|score)",
    re.I,
)

_CLAIM_EVAL_CUE = re.compile(
    r"\bstudent claims\b|\bevaluates? this claim\b|\bdoes this example support the claim\b|"
    r"\bvalid counterexample\b|\bdisproves? the .{0,40}claim\b|"
    r"\bjudge whether .{0,80}sufficient\b|"
    r"\btreat the claim as universal\b|"
    r"\bmakes the following claim\b",
    re.I,
)

_CLAIM_COUNTEREXAMPLE_FAMILY = re.compile(
    r"product of two positive integers.{0,100}divisible by 12.{0,160}"
    r"(?:multiple of 6|divisible by 6)",
    re.I | re.S,
)

_NUMERIC_OPTION = re.compile(r"^\s*-?\d+(?:\.\d+)?\s*$")

_RAW_RECURSIVE_NOTATION = re.compile(
    r"[A-Za-z]_\{[^}]+\}|[A-Za-z]_\d+[A-Za-z]?|"
    r"\\frac\{[^{}]*\\frac|"
    r"P_\d+\s*=\s*\(",
)


def _options_list(options: Any) -> List[str]:
    if isinstance(options, dict):
        return [str(v or "") for v in options.values()]
    if isinstance(options, list):
        return [str(v or "") for v in options]
    return []


def _mostly_numeric_options(options: Any) -> bool:
    vals = _options_list(options)
    if len(vals) < 3:
        return False
    hits = sum(1 for v in vals if _NUMERIC_OPTION.match(v.strip()))
    return hits >= 3


def validate_painted_cube_category(question: CanonicalQuestion) -> List[str]:
    errors: List[str] = []
    kind = ""
    ask_faces = None
    if question.diagram and isinstance(question.diagram.spec, dict):
        kind = str(question.diagram.spec.get("kind") or "").lower()
        data = question.diagram.spec.get("data") or {}
        if isinstance(data, dict) and "ask_faces" in data:
            ask_faces = data.get("ask_faces")
    topic = (question.topic or "").lower()
    is_painted = (
        kind == "painted_cube"
        or "painted cube" in topic
        or (
            "painted" in (question.question or "").lower()
            and "cube" in (question.question or "").lower()
            and "cut into unit" in (question.question or "").lower()
        )
    )
    if not is_painted:
        return errors

    stem = question.question or ""
    if _VAGUE_PAINTED_ASK.search(stem) or not _PAINTED_CUBE_CATEGORY.search(stem):
        errors.append(
            "Painted-cube stem must name the counted category "
            "(e.g. 'exactly 1 face painted', 'exactly 2 faces painted', corners, or unpainted interior)."
        )
        return errors
    if ask_faces is not None:
        n = int(ask_faces)
        if n == 0:
            ok_cat = bool(re.search(r"no\s+faces?\s+painted|unpainted", stem, re.I))
        else:
            ok_cat = bool(
                re.search(
                    rf"(?:exactly\s+{n}|have\s+exactly\s+{n})\s+faces?\s+painted|"
                    rf"have\s+exactly\s+{n}\s+face",
                    stem,
                    re.I,
                )
            )
        if not ok_cat:
            errors.append(
                f"Painted-cube diagram asks for ask_faces={n} but stem does not state that category."
            )
    return errors


def validate_exclusion_clarity(question: CanonicalQuestion) -> List[str]:
    errors: List[str] = []
    stem = question.question or ""
    if not _EXCLUSION_CUE.search(stem):
        return errors
    # Classic defect: "If the lowest value is excluded from the end-of-day reading comparison"
    # while the ask is about interval increases — exclusion does not name what changes.
    if re.search(
        r"if the lowest value is excluded from the end-of-day reading comparison",
        stem,
        re.I,
    ):
        errors.append(
            "Exclusion rule is unclear: 'lowest value is excluded from the end-of-day reading comparison' "
            "does not specify how the interval-increase question changes."
        )
        return errors
    if not _EXCLUSION_HAS_REFERENT.search(stem):
        errors.append(
            "Exclusion wording is present but does not name what is removed from which set "
            "(e.g. 'If Team C is excluded' or 'drop all scores equal to the lowest value')."
        )
    return errors


def validate_claim_option_modality(question: CanonicalQuestion) -> List[str]:
    errors: List[str] = []
    stem = question.question or ""
    if not _CLAIM_EVAL_CUE.search(stem):
        return errors
    if _mostly_numeric_options(question.options):
        errors.append(
            "Claim/evaluation stem paired with numeric-only options. "
            "Use evaluative options (correct/incorrect, Yes/No, which student) "
            "or rewrite the stem as a pure numeric ask without claim framing."
        )
    return errors


def validate_recursive_notation(question: CanonicalQuestion) -> List[str]:
    errors: List[str] = []
    blob = " ".join(
        [
            question.question or "",
            *(_options_list(question.options)),
        ]
    )
    # Allow already-unicode subscripts; fail on raw TeX-like recursive forms common in CREATE
    if re.search(r"[xyP]_\{n", blob) or re.search(r"\bP_\d+\s*=", blob):
        errors.append(
            "Recursive/subscript notation is left in raw form (e.g. x_{n+1} or P_1). "
            "Use Unicode subscripts (xₙ₊₁, P₁) or plain words ('next x', 'position 1')."
        )
    if re.search(r"\\frac\{[^{}]*\\frac", blob):
        errors.append("Nested LaTeX \\frac is not allowed in stems/options.")
    return errors


def validate_question_reliability(question: CanonicalQuestion) -> Tuple[bool, List[str]]:
    errors: List[str] = []
    errors.extend(validate_painted_cube_category(question))
    errors.extend(validate_exclusion_clarity(question))
    errors.extend(validate_claim_option_modality(question))
    errors.extend(validate_recursive_notation(question))
    return len(errors) == 0, errors


def claim_counterexample_archetype(text: str) -> Optional[str]:
    """Return a shared archetype id for claim-eval / counterexample near-dupes."""
    t = text or ""
    if _CLAIM_COUNTEREXAMPLE_FAMILY.search(t):
        return "product12_implies_multiple_of_6"
    if re.search(r"valid counterexample (?:to|that disproves) .{0,40}claim", t, re.I):
        return "generic_counterexample_search"
    if re.search(r"which statement correctly evaluates this claim", t, re.I):
        return "generic_claim_evaluation"
    if re.search(r"does this example support the claim", t, re.I):
        return "claim_example_support"
    return None


def coherence_errors_for_claim_dupes(questions: List[CanonicalQuestion]) -> List[str]:
    """At most one question per claim/counterexample archetype family per paper."""
    seen: Dict[str, int] = {}
    errors: List[str] = []
    # Stronger rule: claim-eval and counterexample on the SAME mathematical claim collide
    product12_idxs: List[int] = []
    for q in questions:
        arch = claim_counterexample_archetype(q.question or "")
        if not arch:
            continue
        n = int(q.q_number or 0)
        if arch == "product12_implies_multiple_of_6":
            product12_idxs.append(n)
        if arch in seen:
            errors.append(
                f"Questions {seen[arch]} and {n} share claim/counterexample archetype '{arch}'. "
                f"Keep only one such task per paper."
            )
        else:
            seen[arch] = n
    if len(product12_idxs) >= 2:
        errors.append(
            f"Questions {product12_idxs} are near-duplicate claim/counterexample tasks "
            f"about 'product divisible by 12 ⇒ multiple of 6'."
        )
    # Also: at most one of {generic_claim_evaluation, generic_counterexample_search}
    if "generic_claim_evaluation" in seen and "generic_counterexample_search" in seen:
        errors.append(
            f"Questions {seen['generic_claim_evaluation']} and "
            f"{seen['generic_counterexample_search']} are paired claim-eval + counterexample "
            f"tasks — use only one DECIDE claim archetype per paper."
        )
    return errors
