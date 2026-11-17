"""
Enforce THINK visual MCQ coherence: stem, diagram kind/data, and options
must describe the same puzzle. Prevents cases like:
  stem = "3×3 grid of shapes and dots"
  diagram = triangle vertex/centre number puzzle
  options = "7-sided polygon with shaded dots"
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

from src.schemas.question import CanonicalQuestion, DiagramMetadata

NUMERIC_OPTION = __import__("re").compile(
    r"^\s*-?\d+(\.\d+)?\s*$|"
    r"^\s*figure\s*[1-4]\s*$|"
    r"^\s*[abcd]\s*$",
    __import__("re").IGNORECASE,
)

DOT_POLYGON_CUES = (
    "shaded dot",
    "shaded dots",
    "polygon",
    "sided polygon",
    "7-sided",
    "8-sided",
    "6-sided",
    "dot pattern",
)
GRID_DOT_CUES = (
    "3x3",
    "3×3",
    "3 x 3",
    "shapes and dots",
    "shape and dots",
    "grid below",
    "rows in the",
)
TRIANGLE_NUMBER_CUES = (
    "triangle",
    "vertex",
    "vertices",
    "centre",
    "center",
    "outer number",
    "hidden rule",
)
SHAPE_NUMBER_CUES = (
    "outer number",
    "centre number",
    "center number",
    "find the rule",
    "hidden rule",
    "corners",
)
POOL_KIND_STEM_HINTS: Dict[str, Tuple[str, ...]] = {
    "arrow_series": ("arrow", "figure series", "rotation", "next figure"),
    "counting_figures": ("count", "how many", "triangle", "square", "figure"),
    "matchstick": ("matchstick", "match stick", "sticks"),
    "paper_fold": ("fold", "punch", "hole", "paper"),
    "mirror_clock": ("clock", "mirror", "reflected"),
    "painted_cube": ("painted", "cube", "faces"),
    "dice_views": ("die", "dice", "opposite", "view"),
    "odd_one_out": ("odd one", "does not belong", "different"),
    "mirror_arrow": ("mirror", "arrow"),
    "cube_stacking": ("stack", "cubes", "blocks"),
    "shape_number": SHAPE_NUMBER_CUES,
    "triangle": TRIANGLE_NUMBER_CUES,
    "geometry_triangle": TRIANGLE_NUMBER_CUES,
}


def _options_blob(options: Any) -> str:
    if isinstance(options, dict):
        return " ".join(str(v) for v in options.values()).lower()
    if isinstance(options, list):
        return " ".join(str(v) for v in options).lower()
    return str(options or "").lower()


def _has_any(text: str, cues: Tuple[str, ...]) -> bool:
    return any(c in text for c in cues)


def _kind_of(diag: Optional[DiagramMetadata]) -> str:
    if not diag or not isinstance(diag.spec, dict):
        return ""
    return str(diag.spec.get("kind") or diag.type or "").lower()


def _looks_like_triangle_number_diagram(diag: Optional[DiagramMetadata]) -> bool:
    kind = _kind_of(diag)
    if kind in ("triangle", "geometry_triangle") or "triangle" in kind:
        return True
    desc = ((diag.description if diag else "") or "").lower()
    if "triangle" in desc and ("center" in desc or "centre" in desc or "vertex" in desc):
        return True
    data = (diag.spec or {}).get("data") if diag and isinstance(diag.spec, dict) else {}
    if isinstance(data, dict) and data.get("triangles"):
        return True
    return False


def _options_are_mostly_numeric(options: Any) -> bool:
    if not isinstance(options, dict) or len(options) < 2:
        return False
    hits = 0
    for val in options.values():
        s = str(val or "").strip()
        # Allow short numeric answers or "Figure N"
        if NUMERIC_OPTION.match(s) or s.isdigit():
            hits += 1
            continue
        # Also accept "12" embedded as primary answer
        digits = __import__("re").findall(r"-?\d+", s)
        if digits and len(s) <= 12:
            hits += 1
    return hits >= 3


def _options_describe_dot_polygons(options: Any) -> bool:
    blob = _options_blob(options)
    return _has_any(blob, DOT_POLYGON_CUES)


def verify_think_visual_coherence(
    question_text: str,
    options: Any,
    diag_meta: Optional[DiagramMetadata],
    *,
    section: str = "THINK",
) -> Tuple[bool, str]:
    """
    Return (ok, reason). ok=False means stem/diagram/options are inconsistent.
    """
    if (section or "").upper() != "THINK":
        return True, ""
    if not diag_meta:
        return True, ""

    q = (question_text or "").lower()
    opt_blob = _options_blob(options)
    kind = _kind_of(diag_meta)
    desc = (diag_meta.description or "").lower()

    # Classic failure: shapes/dots / 3x3 grid stem + polygon-dot options + triangle diagram
    if _looks_like_triangle_number_diagram(diag_meta):
        if _options_describe_dot_polygons(options):
            return (
                False,
                "Triangle number diagram paired with polygon/shaded-dot options.",
            )
        if _has_any(q, GRID_DOT_CUES) and not _has_any(q, TRIANGLE_NUMBER_CUES):
            return (
                False,
                "Stem describes a shapes/dots grid but diagram is a triangle number puzzle.",
            )
        if not _options_are_mostly_numeric(options) and _has_any(
            opt_blob, ("polygon", "shaded", "sided")
        ):
            return (
                False,
                "Triangle number puzzle requires numeric (or Figure-N) options.",
            )

    if kind in ("shape_number",) or "shape_number" in kind:
        if _options_describe_dot_polygons(options):
            return False, "Shape-number diagram paired with polygon/dot options."
        if _has_any(q, GRID_DOT_CUES) and not _has_any(q, SHAPE_NUMBER_CUES + TRIANGLE_NUMBER_CUES):
            return False, "Stem describes shapes/dots grid but diagram is shape-number."

    # Stem says 3x3 shapes/dots but diagram is not a tile/dot matrix builder
    if _has_any(q, GRID_DOT_CUES) and kind in (
        "triangle",
        "geometry_triangle",
        "shape_number",
        "arrow_series",
        "matchstick",
        "paper_fold",
        "mirror_clock",
        "dice_views",
        "painted_cube",
    ):
        if not _has_any(q, POOL_KIND_STEM_HINTS.get(kind, ())):
            return (
                False,
                f"Stem describes a shapes/dots grid but diagram kind is '{kind}'.",
            )

    # Options describe polygons/dots but stem/diagram are not that puzzle
    if _options_describe_dot_polygons(options):
        if _looks_like_triangle_number_diagram(diag_meta) or kind in (
            "shape_number",
            "counting_figures",
            "dice_views",
            "mirror_clock",
        ):
            return (
                False,
                "Options describe polygons with shaded dots but diagram is a different puzzle type.",
            )

    # Pool kinds should share vocabulary with the stem
    hints = POOL_KIND_STEM_HINTS.get(kind)
    if hints and kind not in ("counting_figures",):  # counting stems vary
        if not _has_any(q, hints) and not _has_any(desc, hints):
            # Soft: only fail when options are also clearly unrelated
            if _options_describe_dot_polygons(options) or _has_any(q, GRID_DOT_CUES):
                return (
                    False,
                    f"Diagram kind '{kind}' is not reflected in the question stem.",
                )

    return True, ""


def verify_question_think_visual(question: CanonicalQuestion) -> Tuple[bool, str]:
    if not question.diagram_required and not question.diagram:
        return True, ""
    return verify_think_visual_coherence(
        question.question or "",
        question.options,
        question.diagram,
        section=question.section or "",
    )


def coherence_errors_for_paper(questions: List[CanonicalQuestion]) -> List[str]:
    errors: List[str] = []
    for q in questions:
        if (q.section or "").upper() != "THINK":
            continue
        if not q.diagram_required and not q.diagram:
            continue
        ok, reason = verify_question_think_visual(q)
        if not ok:
            errors.append(
                f"Question {q.q_number} ({q.question_id}) THINK visual incoherence: {reason}"
            )
    return errors
