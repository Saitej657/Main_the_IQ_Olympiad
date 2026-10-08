import re
from typing import Tuple, List
from src.schemas.question import CanonicalQuestion

class Gate3OptionsValidator:
    """
    Gate 3: Option & Answer-Key Integrity.
    - Single truth invariant: exactly 1 designated correct option.
    - 4 mutually distinct options (no duplicate numerical or semantic values).
    - Correct answer key exists in options dictionary.
    - Rejects trivial cop-out options ('None of the above', 'All of the above').
    """

    BANNED_OPTIONS = [
        re.compile(r'^\s*none\s+of\s+the\s+(?:above|these)\s*$', re.IGNORECASE),
        re.compile(r'^\s*all\s+of\s+the\s+(?:above|these)\s*$', re.IGNORECASE),
        re.compile(r'cannot\s+be\s+determined', re.IGNORECASE),
        re.compile(r'data\s+inadequate', re.IGNORECASE),
        re.compile(r'sufficiency\s+.*?cannot\s+be\s+determined', re.IGNORECASE),
        re.compile(r'not\s+enough\s+information', re.IGNORECASE)
    ]

    @classmethod
    def validate(cls, question: CanonicalQuestion) -> Tuple[bool, List[str]]:
        errors = []
        options = question.options or {}
        correct_ans = question.correct_answer

        # 1. Option Keys must be exactly ['A', 'B', 'C', 'D']
        expected_keys = ["A", "B", "C", "D"]
        actual_keys = sorted(list(options.keys()))
        if actual_keys != expected_keys:
            errors.append(f"Gate 3 [Options]: Option keys must be exactly {expected_keys}, got {actual_keys}.")
            return False, errors

        # 2. Correct Answer must be in expected keys
        if correct_ans not in expected_keys:
            errors.append(f"Gate 3 [Options]: Correct answer key '{correct_ans}' is not a valid option ({expected_keys}).")

        # 3. Check non-empty options and pairwise uniqueness
        normalized_values = {}
        for k in expected_keys:
            val = str(options.get(k, "")).strip()
            if not val:
                errors.append(f"Gate 3 [Options]: Option {k} is empty.")
                continue

            # Check for banned cop-out options
            for banned in cls.BANNED_OPTIONS:
                if banned.search(val):
                    errors.append(f"Gate 3 [Options]: Option {k} uses cop-out phrase '{val}'. Options must be substantive choices.")

            # Normalized representation for uniqueness comparison
            norm_val = re.sub(r'[\s\$\.\,]', '', val).lower()
            if norm_val in normalized_values:
                dup_key = normalized_values[norm_val]
                errors.append(f"Gate 3 [Options]: Duplicate options detected: Option {k} is identical to Option {dup_key} ('{val}').")
            else:
                normalized_values[norm_val] = k

        # 4. Distractor domain sanity (no negative students, invalid remainders, …)
        from src.quality_gates.production_classifiers import DistractorSanityValidator
        ds_ok, ds_errs = DistractorSanityValidator.validate(question)
        if not ds_ok:
            errors.extend(ds_errs)

        # 5. Exactly-one-correct for independently solvable numeric stems
        from src.quality_gates.independent_verifier import IndependentAnswerVerifier
        for e in IndependentAnswerVerifier.validate(question)[1]:
            if "ExactlyOne" in e or "Options]:" in e and "share the same numeric" in e:
                errors.append(e.replace("Independent verifier", "Gate 3"))

        return len(errors) == 0, errors
