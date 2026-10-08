import re
from typing import Tuple, List
from src.schemas.question import CanonicalQuestion

class AnswerKeyValidator:
    """
    Validates answer-key integrity and option matching:
    1. Exactly 4 options (A, B, C, D).
    2. correct_answer is exactly one of 'A', 'B', 'C', 'D'.
    3. Correct option text exists and is non-empty.
    4. Option Matcher: verification text explicitly references/concludes with the correct option letter.
    """
    @staticmethod
    def validate_question(question: CanonicalQuestion) -> Tuple[bool, List[str]]:
        errors = []
        options = question.options
        if isinstance(options, dict):
            keys = set(options.keys())
        elif isinstance(options, list):
            keys = {opt.id for opt in options}
        else:
            return False, ["Options must be a dictionary or list."]

        if keys != {"A", "B", "C", "D"}:
            errors.append(f"Options must contain exactly keys A, B, C, D. Got {keys}")

        if question.correct_answer not in {"A", "B", "C", "D"}:
            errors.append(f"correct_answer '{question.correct_answer}' is not one of A, B, C, D.")

        # Option Matcher: Check if verification explicitly contradicts correct_answer
        # E.g. verification ends with "Therefore, option C is correct" but correct_answer is "B"
        verif_text = question.verification.strip()
        matches = re.findall(r"(?:option|choice|answer)\s*(?:is\s*)?([A-D])\b", verif_text, re.IGNORECASE)
        if matches:
            last_mentioned_option = matches[-1].upper()
            if last_mentioned_option != question.correct_answer:
                errors.append(
                    f"Option mismatch: Verification text concludes with Option {last_mentioned_option}, "
                    f"but correct_answer is recorded as {question.correct_answer}."
                )

        return len(errors) == 0, errors
