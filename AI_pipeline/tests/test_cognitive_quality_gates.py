import unittest
from src.schemas.question import (
    CanonicalQuestion, Option, DiagramMetadata, ExamPaperSchema, ValidationSummary
)
from src.quality_gates.gate1_alignment import Gate1AlignmentValidator
from src.quality_gates.gate2_solvability import Gate2SolvabilityValidator
from src.quality_gates.gate3_options import Gate3OptionsValidator
from src.quality_gates.gate4_depth import Gate4DepthValidator
from src.quality_gates.gate5_novelty import Gate5NoveltyValidator
from src.quality_gates.gate6_presentation import Gate6PresentationValidator
from src.quality_gates.gate7_clarity import Gate7ClarityValidator
from src.quality_gates.cognitive_gate_engine import CognitiveGateEngine
from src.quality_gates.paper_validator import PaperLevelValidator

def make_sample_question(**kwargs) -> CanonicalQuestion:
    defaults = {
        "question_id": "test_q_01",
        "section": "THINK",
        "cognitive_skill": "Pattern Deduction",
        "construction_type": "Invariant Reasoning",
        "difficulty": "medium",
        "question": (
            "A hidden rule builds the list 3, 5, 9, 17, …. "
            "Given that each term is formed by doubling the previous term and then subtracting 1, "
            "what is the next term after 17?"
        ),
        "options": {
            "A": "24",
            "B": "33",
            "C": "30",
            "D": "34"
        },
        "correct_answer": "B",
        "verification": (
            "Step 1: Check the given constraint: 2×3−1=5, 2×5−1=9, 2×9−1=17.\n"
            "Step 2: Apply the same transform to 17: 2×17−1=33.\n"
            "Therefore, Option B is correct."
        ),
        "diagram_required": False
    }
    defaults.update(kwargs)
    return CanonicalQuestion(**defaults)

class TestCognitiveQualityGates(unittest.TestCase):

    def test_g1_valid_section_and_fairness(self):
        """G1 passes for valid cognitive section with reasoning keywords."""
        q = make_sample_question(
            section="THINK",
            question="Analyze the sequence pattern to deduce the next figure."
        )
        passed, errs = Gate1AlignmentValidator.validate(q)
        self.assertTrue(passed, f"Expected pass, got: {errs}")

    def test_g1_rejects_rote_trivia(self):
        """G1 rejects questions relying on external curriculum recall/trivia."""
        q = make_sample_question(
            section="THINK",
            question="What is the capital of France and its pattern of governance?"
        )
        passed, errs = Gate1AlignmentValidator.validate(q)
        self.assertFalse(passed)
        self.assertTrue(any("rote trivia" in e.lower() for e in errs))

    def test_g1_rejects_invalid_section(self):
        """G1 rejects non-cognitive section names."""
        q = make_sample_question()
        q.section = "HISTORY"  # bypass typing for test
        passed, errs = Gate1AlignmentValidator.validate(q)
        self.assertFalse(passed)
        self.assertTrue(any("invalid cognitive section" in e.lower() for e in errs))

    def test_g2_solvability_valid(self):
        """G2 passes when step-by-step proof derives the correct option."""
        q = make_sample_question()
        passed, errs = Gate2SolvabilityValidator.validate(q)
        self.assertTrue(passed, f"Expected pass, got: {errs}")

    def test_g2_rejects_missing_or_short_verification(self):
        """G2 rejects empty or superficial verification."""
        q = make_sample_question(verification="32 is correct.")
        passed, errs = Gate2SolvabilityValidator.validate(q)
        self.assertFalse(passed)
        self.assertTrue(any("too brief" in e.lower() or "missing" in e.lower() for e in errs))

    def test_g2_rejects_unreferenced_answer(self):
        """G2 rejects verification that doesn't mention the correct answer."""
        q = make_sample_question(
            correct_answer="B",
            options={"A": "10", "B": "20", "C": "30", "D": "40"},
            verification="Step 1: Multiply 5 by 2 to get 10. Hence, Option A is the answer."
        )
        passed, errs = Gate2SolvabilityValidator.validate(q)
        self.assertFalse(passed)
        self.assertTrue(any("does not derive or reference" in e.lower() for e in errs))

    def test_g3_options_valid(self):
        """G3 passes for 4 distinct options with valid key."""
        q = make_sample_question()
        passed, errs = Gate3OptionsValidator.validate(q)
        self.assertTrue(passed, f"Expected pass, got: {errs}")

    def test_g3_rejects_duplicate_options(self):
        """G3 rejects identical or equivalent options."""
        q = make_sample_question(
            options={"A": "32", "B": "32", "C": "48", "D": "64"}
        )
        passed, errs = Gate3OptionsValidator.validate(q)
        self.assertFalse(passed)
        self.assertTrue(any("duplicate options detected" in e.lower() for e in errs))

    def test_g3_rejects_cop_out_options(self):
        """G3 rejects 'None of the above' cop-outs."""
        q = make_sample_question(
            options={"A": "16", "B": "32", "C": "48", "D": "None of the above"}
        )
        passed, errs = Gate3OptionsValidator.validate(q)
        self.assertFalse(passed)
        self.assertTrue(any("cop-out phrase" in e.lower() for e in errs))

    def test_g4_depth_valid(self):
        """G4 passes when verification demonstrates multi-step reasoning at medium depth."""
        q = make_sample_question()
        passed, errs = Gate4DepthValidator.validate(q)
        self.assertTrue(passed, f"Expected pass, got: {errs}")

    def test_g4_depth_rejects_one_step_lookup(self):
        """G4 rejects questions with no reasoning depth."""
        q = make_sample_question(
            difficulty="medium",
            question="Which unit recorded a value of exactly 12?",
            verification="The answer is readily seen from inspection of the table.",
        )
        passed, errs = Gate4DepthValidator.validate(q)
        self.assertFalse(passed)
        self.assertTrue(
            any(
                any(k in e.lower() for k in ("trivial", "depth", "easy", "lookup", "verification"))
                for e in errs
            )
        )

    def test_g4_rejects_banned_senior_topics(self):
        """G4 and AgeFairnessValidator reject banned senior topics for Class 7 accessibility."""
        from src.quality_gates.age_fairness import AgeFairnessValidator

        banned_cases = [
            ("logarithms", "Calculate the value of log2(64) given log2(2) = 1."),
            ("modular inverse", "Find the modular inverse of 3 modulo 26 such that 3x = 1 (mod 26)."),
            ("quadratic inequality", "Solve the quadratic inequality x^2 - 5x + 6 > 0 for all real x."),
            ("3D volume", "What is the volume of a cylinder with radius 5 cm and height 12 cm?"),
            ("pi", "Find the area of a circle where area = pi * r^2 and pi is 3.14."),
            ("rotation matrix", "Apply a rotation matrix to the vector (1, 0) about the origin."),
        ]
        for topic_name, text in banned_cases:
            q = make_sample_question(
                question=text,
                verification="Step 1: Compute value. Step 2: Deducing option. Therefore, option A is correct."
            )
            g4_passed, g4_errs = Gate4DepthValidator.validate(q)
            self.assertFalse(g4_passed, f"Expected Gate 4 to reject {topic_name}, but it passed.")
            self.assertTrue(any("advanced mathematical machinery" in e.lower() for e in g4_errs))

            age_passed, age_errs = AgeFairnessValidator.validate(q)
            self.assertFalse(age_passed, f"Expected AgeFairnessValidator to reject {topic_name}, but it passed.")
            self.assertTrue(any("age fairness violation" in e.lower() for e in age_errs))

    def test_g4_difficulty_calibration_for_class_7(self):
        """G4 rejects trivial 1-step items and keeps Class-7 age fairness on hard overshoots."""
        q_trivial = make_sample_question(
            difficulty="medium",
            question="When 63 is divided by 9, what is the remainder?",
            verification="Step 1: 63 = 9×7 + 0. Step 2: Remainder is 0. Therefore, option B is correct.",
        )
        passed, errs = Gate4DepthValidator.validate(q_trivial)
        self.assertFalse(passed, "Expected Gate 4 to reject bare remainder (too easy).")
        self.assertTrue(any("trivial" in e.lower() or "too easy" in e.lower() for e in errs))

        q_stated_rule = make_sample_question(
            difficulty="medium",
            question="The number sequence increases by 4 each time:\n3, 7, 11, 15, …\nWhat is the next term?",
            verification="Step 1: Common difference is 4. Step 2: Next = 15+4=19. Therefore, option A is correct.",
        )
        passed2, errs2 = Gate4DepthValidator.validate(q_stated_rule)
        self.assertFalse(passed2, "Expected Gate 4 to reject stated-rule sequence.")
        self.assertTrue(any("trivial" in e.lower() or "too easy" in e.lower() or "sequence rule" in e.lower() for e in errs2))

    def test_g4_rejects_predicted_easy_content(self):
        """Any question predicted as easy fails the olympiad depth floor."""
        q = make_sample_question(
            difficulty="medium",
            question="What is 2 + 2?",
            verification="Step 1: Add. Therefore, option A is correct.",
        )
        passed, errs = Gate4DepthValidator.validate(q)
        self.assertFalse(passed)
        self.assertTrue(any("too easy" in e.lower() or "depth" in e.lower() for e in errs))

    def test_g5_novelty_detects_session_duplicate(self):
        """G5 rejects exact in-session duplicate fingerprints."""
        validator = Gate5NoveltyValidator()
        unique_stem = (
            "A lantern skips 2, then 3, then 2, then 3 ticks. After 4 skips from 5, which tick is next?"
        )
        q1 = make_sample_question(question_id="q1", question=unique_stem, construction_type="LanternSkip-A")
        q2 = make_sample_question(question_id="q2", question=unique_stem, construction_type="LanternSkip-B")

        p1, _ = validator.validate(q1)
        self.assertTrue(p1)
        p2, errs = validator.validate(q2)
        self.assertFalse(p2)
        self.assertTrue(any("duplicate question detected in current generation session" in e.lower() for e in errs))

    def test_g6_presentation_valid_latex(self):
        """G6 passes for balanced math and LaTeX syntax."""
        q = make_sample_question(
            question="If $f(x) = 2x + 1$, what is the pattern rule?",
            options={"A": "$x^2$", "B": "$2x$", "C": "$3x$", "D": "$4x$"},
            correct_answer="B",
            verification="Step 1: Observe $f(x) - 1 = 2x$. Step 2: Therefore, Option B is correct."
        )
        passed, errs = Gate6PresentationValidator.validate(q)
        self.assertTrue(passed, f"Expected pass, got: {errs}")

    def test_g6_presentation_rejects_unbalanced_braces(self):
        """G6 rejects malformed LaTeX with unbalanced curly brackets."""
        q = make_sample_question(
            question="Find the value of $\\frac{a+b}{c"  # Missing closing brace
        )
        passed, errs = Gate6PresentationValidator.validate(q)
        self.assertFalse(passed)
        self.assertTrue(any("unbalanced" in e.lower() for e in errs))

    def test_g6_presentation_rejects_missing_diagram_file(self):
        """G6 rejects questions flagged as diagram_required with non-existent file."""
        q = make_sample_question(
            diagram_required=True,
            diagram=DiagramMetadata(
                type="geometry",
                file_path="non_existent_image_path_12345.png",
                description="A geometric diagram"
            )
        )
        passed, errs = Gate6PresentationValidator.validate(q)
        self.assertFalse(passed)
        self.assertTrue(any("not found on disk" in e.lower() for e in errs))

    # --- GATE 7 (Clarity & Ambiguity) Dedicated Tests ---

    def test_g7_rejects_naked_subjective_word(self):
        """
        User Requirement Test:
        'A shop has several possible plans. Which one is better?'
        Must fail G7 because 'better' is undefined without an explicit objective metric.
        """
        q = make_sample_question(
            section="DECIDE",
            question="A shop has several possible plans. Which one is better?",
            options={"A": "Plan A", "B": "Plan B", "C": "Plan C", "D": "Plan D"},
            correct_answer="B",
            verification="Step 1: Compare Plan A and Plan B. Step 2: Conclude Plan B is preferable."
        )
        passed, errs = Gate7ClarityValidator.validate(q)
        self.assertFalse(passed)
        self.assertTrue(any("subjective evaluative word" in e.lower() and "better" in e.lower() for e in errs))

    def test_g7_accepts_objective_criterion(self):
        """
        G7 passes when evaluative terms are grounded in an explicit objective function
        (e.g., 'lowest cost', 'shortest time', 'minimum risk').
        """
        q = make_sample_question(
            section="DECIDE",
            question="A shop has several possible plans. Which plan is optimal for achieving the lowest total operating cost?",
            options={"A": "Plan A", "B": "Plan B", "C": "Plan C", "D": "Plan D"},
            correct_answer="B",
            verification="Step 1: Calculate the operating cost of each plan. Step 2: Plan B incurs $450, which is the lowest cost. Therefore, Option B is correct."
        )
        passed, errs = Gate7ClarityValidator.validate(q)
        self.assertTrue(passed, f"Expected pass, got: {errs}")

    def test_g7_rejects_accidental_answer_leakage(self):
        """G7 catches when the correct answer is inadvertently leaked in the prompt."""
        q = make_sample_question(
            options={"A": "Redistribution", "B": "Triangulation", "C": "Permutation", "D": "Recursion"},
            correct_answer="B",
            question="Because the answer is Triangulation, which method should be used?"
        )
        passed, errs = Gate7ClarityValidator.validate(q)
        self.assertFalse(passed)
        self.assertTrue(any("answer leakage detected" in e.lower() for e in errs))

    def test_g7_rejects_missing_terminal_punctuation(self):
        """G7 flags incomplete question prompts missing terminal punctuation."""
        q = make_sample_question(
            question="Calculate the optimal sequence value under constraints"  # No '?' or '.'
        )
        passed, errs = Gate7ClarityValidator.validate(q)
        self.assertFalse(passed)
        self.assertTrue(any("punctuation" in e.lower() for e in errs))

    # --- Engine & Paper-Level Validator Tests ---

    def test_cognitive_gate_engine_evaluates_candidate(self):
        """CognitiveGateEngine executes all 7 gates and produces structured breakdown."""
        engine = CognitiveGateEngine()
        engine.reset_session()
        q = make_sample_question()
        passed, errors, breakdown = engine.evaluate_candidate(q)
        self.assertTrue(passed, f"Engine should pass clean question. Errors: {errors}")
        self.assertEqual(len(breakdown), 7)
        for gate_name in ["G1_Alignment", "G2_Solvability", "G3_Options", "G4_Depth", "G5_Novelty", "G6_Presentation", "G7_Clarity"]:
            self.assertEqual(breakdown[gate_name], "PASS")

    def test_paper_level_validator(self):
        """PaperLevelValidator verifies 50-question paper quotas across 5 sections."""
        from src.agents.generation_slots import SECTION_DIFFICULTY_50
        from src.agents.deterministic_bank import get_deterministic_question_spec
        from src.schemas.question import DiagramMetadata

        questions = []
        sections = ["THINK", "ANALYSE", "SOLVE", "DECIDE", "CREATE"]
        visual_kinds = ["arrow_series", "matchstick", "painted_cube"]

        q_idx = 1
        for sec in sections:
            e, m, h = SECTION_DIFFICULTY_50[sec]
            diffs = ["easy"] * e + ["medium"] * m + ["hard"] * h
            for i, diff in enumerate(diffs):
                spec = get_deterministic_question_spec(sec, i + 1)
                q = make_sample_question(
                    question_id=f"paper_q_{q_idx:02d}",
                    section=sec,
                    difficulty=diff,
                    q_number=q_idx,
                    question=spec["question"],
                    options=spec["options"],
                    correct_answer=spec["correct_answer"],
                    verification=spec["verification"],
                )
                q.validation.cognitive_validation = "PASS"
                q.validation.math = "PASS"
                q.validation.answer_key_integrity = "PASS"
                # Fixture stamps predicted = label (content classifier exercised elsewhere)
                q.validation.details = {"predicted_difficulty": diff}
                if sec == "THINK" and i < 3:
                    q.diagram_required = True
                    q.diagram = DiagramMetadata(
                        type="geometry",
                        file_path="",
                        description=f"visual {visual_kinds[i]}",
                        spec={"kind": visual_kinds[i]},
                    )
                questions.append(q)
                q_idx += 1

        paper = ExamPaperSchema(
            title="THE IQ OLYMPIAD",
            total_questions=50,
            questions=questions
        )

        import tempfile
        from pathlib import Path
        tmp = Path(tempfile.gettempdir()) / "iq_test_diagram.png"
        if not tmp.exists():
            tmp.write_bytes(b"\x89PNG\r\n\x1a\n")
        for q in paper.questions:
            if q.diagram_required and q.diagram:
                q.diagram.file_path = str(tmp)

        is_passed, report = PaperLevelValidator.validate_paper(paper)
        self.assertEqual(report["section_counts"], {"THINK": 10, "ANALYSE": 10, "SOLVE": 10, "DECIDE": 10, "CREATE": 10})
        self.assertEqual(report["difficulty_distribution"], {"easy": 13, "medium": 25, "hard": 12})
        self.assertFalse(
            any("difficulty distribution violation" in e.lower() for e in report.get("errors", [])),
            report.get("errors"),
        )

if __name__ == "__main__":
    unittest.main()
