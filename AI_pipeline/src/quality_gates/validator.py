from typing import Tuple, List, Set
from src.schemas.question import CanonicalQuestion
from src.quality_gates.option_sanity import OptionSanityValidator
from src.quality_gates.age_fairness import AgeFairnessValidator
from src.quality_gates.math_solver import SymPyMathSolver
from src.quality_gates.answer_key import AnswerKeyValidator
from src.quality_gates.fingerprint import QuestionFingerprinter
from src.quality_gates.construction_validator import ConstructionValidator
from src.quality_gates.diagram_validator import DiagramValidator
from src.quality_gates.language_validator import LanguageValidator

class QualityGateValidator:
    """
    Deterministic Quality Gates Pipeline.
    Executes independent verification gates in strict sequence:
    1. Schema / Completeness
    2. Option Sanity
    3. Age Fairness
    4. Independent Mathematical Solver
    5. Option Matcher & Answer-Key Integrity
    6. Uniqueness / Fingerprint
    7. Construction Validation
    8. Diagram Validation
    9. Language Validation
    """
    def __init__(self):
        self.seen_fingerprints: Set[str] = set()

    def reset_fingerprints(self):
        self.seen_fingerprints.clear()

    def validate_deterministic_gates(self, question: CanonicalQuestion) -> Tuple[bool, List[str]]:
        errors = []

        # 1. Schema / Completeness
        if not question.question or len(question.question.strip()) < 10:
            errors.append("Schema check failed: Question text is missing or too short.")
        if not question.verification or len(question.verification.strip()) < 10:
            errors.append("Schema check failed: Verification is missing or too short.")

        # 2. Option Sanity
        valid_opts, opt_errs = OptionSanityValidator.validate(question)
        if not valid_opts:
            errors.extend(opt_errs)

        # 3. Age Fairness (Classes 7-12)
        valid_age, age_errs = AgeFairnessValidator.validate(question)
        if not valid_age:
            errors.extend(age_errs)

        # 4. Independent Mathematical Solver
        math_status, math_msg = SymPyMathSolver.verify_math_expression(
            question.question, question.options.get(question.correct_answer, "")
        )
        question.validation.math = math_status
        question.validation.details["math_solver"] = math_msg
        if math_status == "FAIL":
            errors.append(f"Independent Math Solver failed: {math_msg}")

        # 5. Option Matcher & Answer-Key Integrity
        valid_key, key_errs = AnswerKeyValidator.validate_question(question)
        question.validation.answer_key_integrity = "PASS" if valid_key else "FAIL"
        if not valid_key:
            errors.extend(key_errs)

        # 6. Uniqueness / Fingerprint Novelty
        QuestionFingerprinter.apply_fingerprint(question)
        if question.fingerprint in self.seen_fingerprints:
            question.validation.uniqueness = "FAIL"
            errors.append(f"Duplicate question detected via fingerprint: {question.fingerprint}")
        else:
            question.validation.uniqueness = "PASS"
            self.seen_fingerprints.add(question.fingerprint)

        # 7. Construction Validation
        valid_const, const_errs = ConstructionValidator.validate(question)
        question.validation.section_alignment = "PASS" if valid_const else "FAIL"
        if not valid_const:
            errors.extend(const_errs)

        # 8. Diagram Validation
        valid_diag, diag_errs = DiagramValidator.validate(question)
        if not valid_diag:
            errors.extend(diag_errs)

        # 9. Language Validation
        valid_lang, lang_errs = LanguageValidator.validate(question)
        if not valid_lang:
            errors.extend(lang_errs)

        passed = len(errors) == 0
        return passed, errors

    def validate(self, question: CanonicalQuestion) -> Tuple[bool, List[str]]:
        """Backward compatible wrapper."""
        return self.validate_deterministic_gates(question)
