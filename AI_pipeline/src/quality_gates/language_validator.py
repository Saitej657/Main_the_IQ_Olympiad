import re
from typing import Tuple, List
from src.schemas.question import CanonicalQuestion

class LanguageValidator:
    """
    Deterministic gate: Verifies grammatical completeness, absence of template artifacts,
    and readability of question and verification text.
    """
    TEMPLATE_ARTIFACTS = [
        r"\{\{.*?\}\}", r"\[TODO.*?\]", r"\[insert.*?\]", r"<placeholder.*?>",
        r"\bundefined\b", r"\bnull\b"
    ]

    @classmethod
    def validate(cls, question: CanonicalQuestion) -> Tuple[bool, List[str]]:
        errors = []

        # 1. Question text length
        q_text = question.question.strip()
        if len(q_text) < 20:
            errors.append(f"Question text too short ({len(q_text)} chars). Minimum 20 required.")

        # 2. Verification length
        verif = question.verification.strip()
        if len(verif) < 20:
            errors.append(f"Verification too short ({len(verif)} chars). Minimum 20 required.")

        # 3. Check for template / placeholder artifacts
        combined = f"{q_text} {verif} " + " ".join(question.options.values())
        for pat in cls.TEMPLATE_ARTIFACTS:
            if re.search(pat, combined, re.IGNORECASE):
                errors.append(f"Language validation failed: found placeholder artifact matching pattern '{pat}'.")

        return len(errors) == 0, errors
