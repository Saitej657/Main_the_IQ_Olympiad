"""Unique, paper-scoped diagram filenames to prevent cross-paper PNG overwrites."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Optional

from src.config import DIAGRAMS_OUTPUT_DIR

_SAFE = re.compile(r"[^A-Za-z0-9._-]+")


def sanitize_diagram_stem(stem: str) -> str:
    cleaned = _SAFE.sub("_", (stem or "").strip()).strip("._-")
    return cleaned or "diagram"


def scoped_question_id(
    paper_id: Optional[str],
    section: str,
    q_number: int,
    existing_id: Optional[str] = None,
) -> str:
    """
    Stable id used both as question_id and diagram basename.
    Always prefers {paper_id}_{SECTION}_{NNN} when paper_id is known.
    """
    sec = (section or "Q").upper()
    num = int(q_number or 0)
    if paper_id:
        pid = sanitize_diagram_stem(str(paper_id))
        return f"{pid}_{sec}_{num:03d}"

    if existing_id:
        existing = str(existing_id).strip()
        # Already paper-scoped (contains more than SECTION_NNN)
        if "_" in existing and not re.fullmatch(r"[A-Z]+_\d{3}", existing):
            return sanitize_diagram_stem(existing)
        return sanitize_diagram_stem(existing)

    return f"{sec}_{num:03d}"


def diagram_output_path(stem: str) -> Path:
    safe = sanitize_diagram_stem(stem)
    out_dir = Path(DIAGRAMS_OUTPUT_DIR)
    out_dir.mkdir(parents=True, exist_ok=True)
    return out_dir / f"{safe}.png"


def is_short_colliding_stem(stem: str) -> bool:
    """True for legacy names like THINK_001 that collide across papers."""
    return bool(re.fullmatch(r"[A-Z]+_\d{3}", sanitize_diagram_stem(stem)))
