from pathlib import Path
from typing import Tuple, List
from PIL import Image
from src.schemas.question import CanonicalQuestion

class DiagramValidator:
    """
    Deterministic gate: Validates diagram file existence, image integrity, label mapping,
    and ensures no answer leakage.
    """
    @classmethod
    def validate(cls, question: CanonicalQuestion) -> Tuple[bool, List[str]]:
        errors = []

        # If question text implies a figure ("refer to the figure", "in the diagram below", etc.)
        text_lower = question.question.lower()
        figure_referenced = any(phrase in text_lower for phrase in [
            "refer to the figure", "in the figure", "in the diagram", "shown below",
            "given figure", "in the graph below", "as shown in the chart"
        ])

        if figure_referenced and not question.diagram_required:
            errors.append(
                "Question text refers to a figure/diagram, but diagram_required is set to False."
            )

        if not question.diagram_required:
            if question.diagram is not None and question.diagram.file_path:
                errors.append("diagram_required is False but a diagram object was attached.")
            return len(errors) == 0, errors

        # Diagram IS required
        if question.diagram is None:
            errors.append("diagram_required is True but diagram object is null.")
            return False, errors

        file_path_str = question.diagram.file_path
        if not file_path_str:
            errors.append("diagram_required is True but diagram file_path is empty.")
            return False, errors

        file_path = Path(file_path_str)
        if not file_path.exists():
            errors.append(f"Diagram file does not exist at path: {file_path_str}")
            return False, errors

        # Verify image readability and dimensions
        try:
            with Image.open(file_path) as img:
                width, height = img.size
                if width <= 0 or height <= 0:
                    errors.append(f"Invalid image dimensions: {width}x{height}")
                if width < 50 or height < 50:
                    errors.append(f"Image too small ({width}x{height}) to be legible.")
        except Exception as e:
            errors.append(f"Cannot read image file at {file_path_str}: {str(e)}")

        # Check for answer leakage in diagram description
        correct_opt_text = question.options.get(question.correct_answer, "").strip().lower()
        diag_desc = (question.diagram.description or "").lower()
        ans_letter = question.correct_answer.lower()

        if (
            f"correct answer {ans_letter}" in diag_desc
            or f"answer is {ans_letter}" in diag_desc
            or f"answer {ans_letter}" in diag_desc
            or (correct_opt_text and f"answer is {correct_opt_text}" in diag_desc)
            or (correct_opt_text and f"solution is {correct_opt_text}" in diag_desc)
        ):
            errors.append("Diagram metadata contains answer leakage.")

        question.diagram.validated = (len(errors) == 0)
        return len(errors) == 0, errors
