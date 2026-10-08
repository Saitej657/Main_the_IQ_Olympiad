from typing import Tuple, List
from src.schemas.question import CanonicalQuestion

class OptionSanityValidator:
    """
    Deterministic gate: Verifies option count, uniqueness, non-emptiness, and validity.
    """
    REQUIRED_KEYS = {"A", "B", "C", "D"}

    @classmethod
    def validate(cls, question: CanonicalQuestion) -> Tuple[bool, List[str]]:
        errors = []
        options = question.options

        # 1. Exactly 4 options with keys A, B, C, D
        if set(options.keys()) != cls.REQUIRED_KEYS:
            errors.append(
                f"Options must contain exactly keys A, B, C, D. Got: {list(options.keys())}"
            )

        # 2. Non-empty option text
        for key in cls.REQUIRED_KEYS:
            text = options.get(key, "").strip()
            if not text:
                errors.append(f"Option {key} is empty.")
            elif text.lower().startswith("[option") or text.lower() == "none of the above":
                # Ensure options are substantive and non-placeholder
                if text.lower().startswith("[option"):
                    errors.append(f"Option {key} contains placeholder text: '{text}'")

        # 3. All option texts must be distinct
        normalized_texts = [options.get(k, "").strip().lower() for k in cls.REQUIRED_KEYS if options.get(k)]
        if len(normalized_texts) != len(set(normalized_texts)):
            errors.append("Options contain duplicate values.")

        return len(errors) == 0, errors
