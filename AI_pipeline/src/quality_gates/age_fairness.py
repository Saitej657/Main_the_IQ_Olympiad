import re
from typing import Tuple, List
from src.schemas.question import CanonicalQuestion

class AgeFairnessValidator:
    """
    Deterministic gate: Ensures questions are accessible to capable students across Classes 7–12.
    Detects and rejects concepts requiring senior curriculum calculus, matrices, complex numbers,
    or university/JEE-specific techniques.
    """
    BANNED_PATTERNS = [
        # Calculus
        r"\bderivative\b", r"\bdifferentiate\b", r"\bintegral\b", r"\bintegrate\b",
        r"\blim(?:it)?\s+as\s+[a-zA-Z]\s*->", r"\bdy/dx\b", r"\bd/dx\b", r"\\int\b",
        r"\btaylor series\b", r"\bl'hopital\b",
        # Matrices & Linear Algebra
        r"\bmatrix\b", r"\bmatrices\b", r"\bdeterminant\b", r"\beigenvalue\b",
        r"\beigenvector\b", r"\brank of the matrix\b",
        # Complex Numbers
        r"\bcomplex number\b", r"\bimaginary part\b", r"\bargand plane\b",
        r"\beuler's formula\b", r"\bi\s*=\s*\\sqrt\{-1\}",
        # Advanced Trigonometry
        r"\barcsin\b", r"\barccos\b", r"\barctan\b", r"\bcotangent\b",
        r"\bsecant\b(?!\s+line)", r"\bcosecant\b",
        # University / Advanced JEE
        r"\bgroup theory\b", r"\bvector space\b", r"\bhomomorphism\b",
        r"\blagrange multiplier\b",
        # Banned Senior Topics for Class 7 Accessibility
        # 1. Logarithms
        r"\blogarithm\b", r"\blog\b", r"\bln\b", r"\blog\d*\s*\(",
        # 2. Modular Inverse / Congruence
        r"\bmodular\s+inverse\b", r"\bmodulo\s+inverse\b", r"\binverse\s+modulo\b",
        r"\\pmod\b", r"\bcongruen", r"\bmod\s+\d+\b",
        # 3. Rational or Quadratic Inequalities
        r"\bquadratic\s+inequalit\w*", r"\brational\s+inequalit\w*", r"\bdiscriminant\b",
        # 4. 3D Volume
        r"\bvolume\b", r"\bcylinder\b", r"\bsphere\b", r"\bcone\b", r"\bhemisphere\b",
        r"\bprism\b", r"\bpyramid\b", r"\bcuboid\s+volume\b", r"\bcubic\s+(?:cm|m|centimeter|meter|unit)\w*",
        r"cm[³3\^3]", r"m[³3\^3]",
        # 5. Pi (circle formulas requiring pi)
        r"\bpi\b", r"\bπ\b", r"\b3\.14\b", r"\b22/7\b",
        # 6. Advanced mathematical rotation only (visual figure-series turns are allowed in THINK)
        r"\brotational\s+symmetry\s+of\s+(?:a\s+)?matrix\b",
        r"\brotate\s+(?:the\s+)?(?:point|vector|coordinate)\b",
        r"\brotation\s+matrix\b",
    ]

    @classmethod
    def validate(cls, question: CanonicalQuestion) -> Tuple[bool, List[str]]:
        errors = []
        full_text = f"{question.question} {question.verification}".lower()
        for opt in question.options.values():
            full_text += f" {opt.lower()}"

        for pattern in cls.BANNED_PATTERNS:
            if re.search(pattern, full_text, re.IGNORECASE):
                errors.append(
                    f"Age fairness violation: Detected banned curriculum pattern '{pattern}'. "
                    f"Questions must remain accessible across Classes 7-12 without advanced calculus/matrices."
                )

        return len(errors) == 0, errors
