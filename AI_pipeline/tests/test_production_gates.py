"""Production gates: difficulty mix, solver, distractors, CREATE section, ambiguity."""

import unittest
from collections import Counter

from src.agents.generation_slots import PAPER_DIFFICULTY_50, SECTION_DIFFICULTY_50, build_paper_slots
from src.agents.section_banks import SECTION_DIFFICULTY, reset_section_plans, get_section_spec
from src.quality_gates.gate2_solvability import Gate2SolvabilityValidator
from src.quality_gates.gate3_options import Gate3OptionsValidator
from src.quality_gates.gate4_depth import Gate4DepthValidator
from src.quality_gates.independent_verifier import IndependentAnswerVerifier
from src.quality_gates.production_classifiers import (
    DistractorSanityValidator,
    IndependentDifficultyClassifier,
    SectionBehaviorClassifier,
)
from src.schemas.question import CanonicalQuestion


def _q(**kwargs) -> CanonicalQuestion:
    defaults = dict(
        question_id="t1",
        section="THINK",
        question="placeholder",
        options={"A": "1", "B": "2", "C": "3", "D": "4"},
        correct_answer="A",
        verification="Step 1: Reason. Step 2: Conclude. Therefore, option A is correct.",
        difficulty="medium",
        construction_type="Unique Construction",
    )
    defaults.update(kwargs)
    return CanonicalQuestion(**defaults)


class TestDifficultyMix132512(unittest.TestCase):
    def test_50q_slot_counts(self):
        slots = build_paper_slots(50, seed=1)
        self.assertEqual(len(slots), 50)
        counts = Counter(s.difficulty for s in slots)
        self.assertEqual(counts["easy"], 13)
        self.assertEqual(counts["medium"], 25)
        self.assertEqual(counts["hard"], 12)
        self.assertEqual(PAPER_DIFFICULTY_50, {"easy": 13, "medium": 25, "hard": 12})
        for sec, (e, m, h) in SECTION_DIFFICULTY_50.items():
            by = Counter(s.difficulty for s in slots if s.section == sec)
            self.assertEqual(by["easy"], e, sec)
            self.assertEqual(by["medium"], m, sec)
            self.assertEqual(by["hard"], h, sec)

    def test_section_bank_quotas(self):
        self.assertEqual(SECTION_DIFFICULTY["SOLVE"].count("easy"), 3)
        self.assertEqual(SECTION_DIFFICULTY["SOLVE"].count("hard"), 2)
        reset_section_plans(seed=42)
        analyse = [get_section_spec("ANALYSE", i)["difficulty"] for i in range(10)]
        self.assertEqual(Counter(analyse)["easy"], 3)
        self.assertEqual(Counter(analyse)["medium"], 5)
        self.assertEqual(Counter(analyse)["hard"], 2)

    def test_unique_builders_per_section(self):
        reset_section_plans(seed=7)
        for sec in ("ANALYSE", "SOLVE", "DECIDE", "CREATE"):
            idxs = [get_section_spec(sec, i)["_builder_idx"] for i in range(10)]
            self.assertEqual(len(idxs), len(set(idxs)), f"{sec} reused a builder: {idxs}")


class TestIndependentSolver(unittest.TestCase):
    def test_venn_both_unique(self):
        q = _q(
            section="ANALYSE",
            question=(
                "In a group of 30 students, 18 do chess, 15 do music, and 4 do neither. "
                "How many do both?"
            ),
            options={"A": "7", "B": "8", "C": "9", "D": "11"},
            correct_answer="A",
            verification="Step 1: At least one = 26. Step 2: Both = 18+15-26 = 7. Therefore, option A is correct.",
        )
        ok, errs = IndependentAnswerVerifier.validate(q)
        self.assertTrue(ok, errs)

    def test_venn_wrong_key_fails(self):
        q = _q(
            section="ANALYSE",
            question=(
                "In a group of 30 students, 18 do chess, 15 do music, and 4 do neither. "
                "How many do both?"
            ),
            options={"A": "7", "B": "8", "C": "9", "D": "11"},
            correct_answer="B",
            verification="Step 1: Both = 7. Therefore, option B is correct.",
        )
        ok, errs = IndependentAnswerVerifier.validate(q)
        self.assertFalse(ok)

    def test_stream_arithmetic(self):
        q = _q(
            section="SOLVE",
            question=(
                "A boat speed in still water is 15 km/h and the current is 3 km/h. "
                "How long does it take to travel 36 km downstream?"
            ),
            options={"A": "2 hours", "B": "3 hours", "C": "4 hours", "D": "5 hours"},
            correct_answer="A",
            verification="Step 1: Speed = 15+3 = 18. Step 2: Time = 36/18 = 2 hours. Therefore, option A is correct.",
        )
        ok, errs = IndependentAnswerVerifier.validate(q)
        self.assertTrue(ok, errs)

    def test_verification_arithmetic_error(self):
        q = _q(
            section="SOLVE",
            question="A boat speed in still water is 15 km/h and the current is 3 km/h. How long does it take to travel 36 km downstream?",
            options={"A": "2 hours", "B": "3 hours", "C": "4 hours", "D": "5 hours"},
            correct_answer="A",
            verification="Step 1: Speed = 15+3 = 18. Step 2: Time = 36/18 = 3 hours. Therefore, option A is correct.",
        )
        ok, errs = IndependentAnswerVerifier.validate(q)
        self.assertFalse(ok)
        self.assertTrue(any("Arithmetic" in e or "36/18" in e or "3" in e for e in errs))


class TestDistractorSanity(unittest.TestCase):
    def test_rejects_negative_students(self):
        q = _q(
            section="ANALYSE",
            question="In a group of 30 students, 18 do chess, 15 do music, and 4 do neither. How many do both?",
            options={"A": "7", "B": "-4", "C": "9", "D": "-9"},
            correct_answer="A",
        )
        ok, errs = DistractorSanityValidator.validate(q)
        self.assertFalse(ok)
        self.assertTrue(any("negative" in e.lower() for e in errs))

    def test_rejects_impossible_remainder(self):
        q = _q(
            question="When 47 is divided by 5, what is the remainder?",
            options={"A": "2", "B": "11", "C": "3", "D": "4"},
            correct_answer="A",
        )
        ok, errs = DistractorSanityValidator.validate(q)
        self.assertFalse(ok)

    def test_rejects_unshaded_over_total(self):
        q = _q(
            question="A 4×4 grid has 5 cells shaded. How many cells remain unshaded?",
            options={"A": "11", "B": "23", "C": "19", "D": "12"},
            correct_answer="A",
        )
        ok, errs = DistractorSanityValidator.validate(q)
        self.assertFalse(ok)


class TestSectionClassifier(unittest.TestCase):
    def test_create_rejects_bare_factorial(self):
        q = _q(
            section="CREATE",
            question="In how many different orders can 4 distinct books be arranged on a shelf?",
        )
        ok, errs = SectionBehaviorClassifier.validate(q)
        self.assertFalse(ok)

    def test_create_accepts_construct_partition(self):
        q = _q(
            section="CREATE",
            question=(
                "Four students Asha, Bala, Chetan, Diya must be split into two teams of equal size. "
                "Additionally, Asha and Bala must be together. Which constructed partition satisfies both constraints?"
            ),
        )
        ok, errs = SectionBehaviorClassifier.validate(q)
        self.assertTrue(ok, errs)

    def test_decide_rejects_earth_flat(self):
        q = _q(
            section="DECIDE",
            question='A plan says distance=speed×time. What assumption is required? Options include "That the Earth is flat."',
        )
        ok, errs = SectionBehaviorClassifier.validate(q)
        self.assertFalse(ok)


class TestIndependentDifficulty(unittest.TestCase):
    def test_stock_estimate_is_easy(self):
        q = _q(question="Which option gives the closest estimate of 198 ÷ 4?")
        pred, feat = IndependentDifficultyClassifier.classify(q)
        self.assertEqual(pred, "easy")
        self.assertTrue(feat["trivial_readout"])

    def test_square_diagonals_is_easy(self):
        q = _q(question="Look at the figure: a square with both diagonals drawn. How many triangles are there?")
        pred, feat = IndependentDifficultyClassifier.classify(q)
        self.assertEqual(pred, "easy")
        self.assertTrue(feat["always_easy_family"])

    def test_weekly_average_is_easy(self):
        q = _q(
            question=(
                "A shop recorded kWh over four weeks: Week 1 (80 kWh), Week 2 (90 kWh), "
                "Week 3 (100 kWh), Week 4 (110 kWh). What was the average weekly amount?"
            )
        )
        pred, _ = IndependentDifficultyClassifier.classify(q)
        self.assertEqual(pred, "easy")

    def test_together_work_is_easy(self):
        q = _q(
            question=(
                "One tap finishes a job in 4 hours and another in 12 hours. "
                "If both work together at constant rates, how long will the job take?"
            )
        )
        pred, _ = IndependentDifficultyClassifier.classify(q)
        self.assertEqual(pred, "easy")

    def test_extra_move_return_is_hard(self):
        q = _q(
            question=(
                "A drone starts at (0, 0) and follows these moves:\n"
                "| Move | Direction | Distance |\n| 1 | Right | 3 |\n"
                "What single extra move returns it to the start? "
                "If none, choose 'Cannot return in one axis-aligned move'."
            )
        )
        pred, feat = IndependentDifficultyClassifier.classify(q)
        self.assertEqual(pred, "hard")
        self.assertTrue(feat["hard_cues"])

    def test_medium_rejects_easy_content(self):
        q = _q(
            difficulty="medium",
            question="What is 2 + 2?",
            verification="Step 1: Add. Therefore, option A is correct.",
        )
        passed, _ = Gate4DepthValidator.validate(q)
        self.assertFalse(passed)


class TestGate3Distractors(unittest.TestCase):
    def test_gate3_rejects_negative_count_options(self):
        q = _q(
            section="SOLVE",
            question="How many handshakes occur in a meeting of 8 people?",
            options={"A": "28", "B": "-5", "C": "30", "D": "32"},
            correct_answer="A",
            verification="Step 1: n(n-1)/2. Step 2: 8×7/2 = 28. Therefore, option A is correct.",
        )
        ok, errs = Gate3OptionsValidator.validate(q)
        self.assertFalse(ok)


if __name__ == "__main__":
    unittest.main()
