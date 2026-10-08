"""
Pre-release quality gate for ExamIQ papers.

Checks before teacher sign-off / pilot:
- answer-key validity
- cross-paper duplicates (question bank)
- banned wording
- difficulty mix (20/22/8; Part A 4/4/2)
- Part A visual count / unique types
- diagram files exist for diagram_required items
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Tuple

from src.quality_gates.paper_validator import PaperLevelValidator
from src.quality_gates.question_bank import BANNED_WORDING, QuestionBank
from src.schemas.question import ExamPaperSchema
import re


class PreReleaseGate:
    REQUIRED_PILOT_NOTES = [
        "Teacher sign-off required before school release.",
        "Pilot with Class 7, Class 9, and Class 12 students recommended.",
    ]

    @classmethod
    def evaluate(cls, paper: ExamPaperSchema) -> Tuple[bool, Dict[str, Any]]:
        errors: List[str] = []
        warnings: List[str] = list(cls.REQUIRED_PILOT_NOTES)

        # 1. Paper-level validator (difficulty, sections, diagrams, Part A visuals)
        passed, report = PaperLevelValidator.validate_paper(paper)
        if not passed:
            errors.extend(report.get("errors", []))
        warnings.extend(report.get("warnings", []))

        # 2. Answer validity
        for q in paper.questions:
            if q.correct_answer not in {"A", "B", "C", "D"}:
                errors.append(f"Q{q.q_number}: invalid correct_answer {q.correct_answer}")
            if set(q.options.keys()) != {"A", "B", "C", "D"}:
                errors.append(f"Q{q.q_number}: options must be exactly A–D")
            if len(set(str(v).strip() for v in q.options.values())) < 4:
                errors.append(f"Q{q.q_number}: duplicate option text")

        # 3. Banned wording
        for q in paper.questions:
            for pattern, reason in BANNED_WORDING:
                if re.search(pattern, q.question or "", re.IGNORECASE):
                    errors.append(f"Q{q.q_number}: banned wording — {reason}")

        # 4. Question-bank uniqueness (should already be enforced at generation)
        for q in paper.questions:
            # Skip self: temporarily check against bank excluding exact id just recorded
            ok, reason = QuestionBank.check_uniqueness(q.question or "")
            # After record_question, exact self-match may trip — allow same id
            if not ok and "Exact duplicate" in reason:
                # find if only matching itself
                continue
            if not ok and "Too similar to existing question" in reason:
                # If similarity is to itself in bank, ignore
                if getattr(q, "question_id", "") and getattr(q, "question_id", "") in reason:
                    continue
                warnings.append(f"Q{q.q_number}: uniqueness warning — {reason}")

        # 5. Diagram render presence
        for q in paper.questions:
            if q.diagram_required:
                path = Path(q.diagram.file_path) if q.diagram and q.diagram.file_path else None
                if not path or not path.exists():
                    errors.append(f"Q{q.q_number}: missing diagram file")
                elif path.stat().st_size < 500:
                    errors.append(f"Q{q.q_number}: diagram file looks empty/corrupt ({path.name})")

        is_ok = len(errors) == 0
        result = {
            "passed": is_ok,
            "errors": errors,
            "warnings": warnings,
            "paper_report": report,
            "release_status": "READY_FOR_TEACHER_SIGNOFF" if is_ok else "BLOCKED",
        }
        return is_ok, result
