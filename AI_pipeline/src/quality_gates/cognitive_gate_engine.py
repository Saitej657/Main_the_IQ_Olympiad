from typing import Tuple, List, Dict, Any, Optional
from src.schemas.question import CanonicalQuestion
from src.quality_gates.gate1_alignment import Gate1AlignmentValidator
from src.quality_gates.gate2_solvability import Gate2SolvabilityValidator
from src.quality_gates.gate3_options import Gate3OptionsValidator
from src.quality_gates.gate4_depth import Gate4DepthValidator
from src.quality_gates.gate5_novelty import Gate5NoveltyValidator
from src.quality_gates.gate6_presentation import Gate6PresentationValidator
from src.quality_gates.gate7_clarity import Gate7ClarityValidator
from src.ingestion.vector_store import QdrantVectorStore

class CognitiveGateEngine:
    """
    Decoupled 7-Gate Cognitive Quality Gate Engine.
    Evaluates candidate questions produced by Agent 1 (Question Setter).
    Decides whether each question is production-worthy before reaching Agent 2.
    """

    def __init__(self, vector_store: Optional[QdrantVectorStore] = None):
        self.vector_store = vector_store
        self.g1 = Gate1AlignmentValidator()
        self.g2 = Gate2SolvabilityValidator()
        self.g3 = Gate3OptionsValidator()
        self.g4 = Gate4DepthValidator()
        self.g5 = Gate5NoveltyValidator(vector_store=vector_store)
        self.g6 = Gate6PresentationValidator()
        self.g7 = Gate7ClarityValidator()

    def reset_session(self):
        self.g5.reset_session()

    def evaluate_candidate(
        self, question: CanonicalQuestion, *, record_novelty: bool = True
    ) -> Tuple[bool, List[str], Dict[str, Any]]:
        """
        Executes G1 through G7 sequentially.
        Returns: (passed: bool, errors: List[str], gate_breakdown: Dict[str, str])
        """
        all_errors = []
        gate_breakdown = {}

        # Gate 1: Section Alignment & Fairness
        g1_ok, g1_errs = self.g1.validate(question)
        gate_breakdown["G1_Alignment"] = "PASS" if g1_ok else "FAIL"
        if not g1_ok:
            all_errors.extend(g1_errs)

        # Gate 2: Logical & Mathematical Solvability
        g2_ok, g2_errs = self.g2.validate(question)
        gate_breakdown["G2_Solvability"] = "PASS" if g2_ok else "FAIL"
        if not g2_ok:
            all_errors.extend(g2_errs)

        # Gate 3: Option & Answer-Key Integrity
        g3_ok, g3_errs = self.g3.validate(question)
        gate_breakdown["G3_Options"] = "PASS" if g3_ok else "FAIL"
        if not g3_ok:
            all_errors.extend(g3_errs)

        # Gate 4: Reasoning Depth & Difficulty Calibration
        g4_ok, g4_errs = self.g4.validate(question)
        gate_breakdown["G4_Depth"] = "PASS" if g4_ok else "FAIL"
        if not g4_ok:
            all_errors.extend(g4_errs)

        # Gate 5: check uniqueness without recording until the whole candidate passes
        g5_ok, g5_errs = self.g5.validate(question, record=False)
        gate_breakdown["G5_Novelty"] = "PASS" if g5_ok else "FAIL"
        if not g5_ok:
            all_errors.extend(g5_errs)

        # Gate 6: Visual Diagram & LaTeX Integrity
        g6_ok, g6_errs = self.g6.validate(question)
        gate_breakdown["G6_Presentation"] = "PASS" if g6_ok else "FAIL"
        if not g6_ok:
            all_errors.extend(g6_errs)

        # Gate 7: Clarity & Ambiguity (Objective Function & Leakage)
        g7_ok, g7_errs = self.g7.validate(question)
        gate_breakdown["G7_Clarity"] = "PASS" if g7_ok else "FAIL"
        if not g7_ok:
            all_errors.extend(g7_errs)

        passed = (len(all_errors) == 0)
        if passed and record_novelty:
            self.g5.validate(question, record=True)

        # Update question validation summary object (merge — do not wipe predicted_difficulty)
        question.validation.math = gate_breakdown["G2_Solvability"]
        question.validation.answer_key_integrity = gate_breakdown["G3_Options"]
        question.validation.section_alignment = gate_breakdown["G1_Alignment"]
        question.validation.cognitive_validation = gate_breakdown["G4_Depth"]
        question.validation.uniqueness = gate_breakdown["G5_Novelty"]
        question.validation.ambiguity = gate_breakdown["G7_Clarity"]
        prev_details = dict(question.validation.details or {})
        question.validation.details = {
            **prev_details,
            "gate_breakdown": gate_breakdown,
            "errors": all_errors,
        }

        return passed, all_errors, gate_breakdown
