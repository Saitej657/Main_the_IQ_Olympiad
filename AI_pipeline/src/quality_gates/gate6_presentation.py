import os
from pathlib import Path
from typing import Tuple, List
from src.schemas.question import CanonicalQuestion
from src.preprocessing.math_validator import MathValidator

class Gate6PresentationValidator:
    """
    Gate 6: Visual Diagram & LaTeX Integrity.
    - Validates visual diagram assets: physical file existence, dimensions, or programmatic specs.
    - Validates mathematical LaTeX syntax: balanced curly braces, delimiters, and formulas.
    """

    @classmethod
    def validate(cls, question: CanonicalQuestion) -> Tuple[bool, List[str]]:
        errors = []

        # 1. Visual Diagram Validation
        if question.diagram_required:
            if not question.diagram:
                errors.append("Gate 6 [Presentation]: Question has 'diagram_required=True' but no diagram metadata was provided.")
            else:
                diag = question.diagram
                # If a local file path is specified, check physical existence
                if diag.file_path:
                    p = Path(diag.file_path)
                    if not p.exists() and not (Path(os.getcwd()) / p).exists():
                        errors.append(f"Gate 6 [Presentation]: Diagram image file not found on disk: '{diag.file_path}'.")
                
                # Check that diagram has at least a visual description or spec
                if not diag.description and not diag.spec:
                    errors.append("Gate 6 [Presentation]: Diagram lacks both visual description and geometric spec.")

                # THINK: stem + diagram + options must describe the same puzzle
                if (question.section or "").upper() == "THINK":
                    from src.quality_gates.think_visual_coherence import verify_question_think_visual

                    ok_cohere, reason = verify_question_think_visual(question)
                    if not ok_cohere:
                        errors.append(f"Gate 6 [Presentation]: THINK visual incoherence — {reason}")

        # 2. LaTeX Math Syntax Validation
        math_validator = MathValidator()
        # Extract potential LaTeX expressions from question and options
        text_to_check = [question.question] + list(question.options.values()) + [question.verification or ""]
        for txt in text_to_check:
            is_valid, latex_errs = math_validator.validate_latex_expression(txt)
            if not is_valid:
                errors.extend([f"Gate 6 [Presentation]: {err}" for err in latex_errs])

        return len(errors) == 0, errors
