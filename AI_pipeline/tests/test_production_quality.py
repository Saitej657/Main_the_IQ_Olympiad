"""Production quality: difficulty mix, trivial stems, structural novelty."""

import unittest
from collections import Counter

from src.agents.generation_slots import PAPER_DIFFICULTY_50, build_paper_slots
from src.quality_gates.gate4_depth import Gate4DepthValidator
from src.quality_gates.gate5_novelty import Gate5NoveltyValidator
from src.quality_gates.independent_verifier import IndependentAnswerVerifier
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


class TestDifficultyMix(unittest.TestCase):
    def test_50q_slot_counts(self):
        slots = build_paper_slots(50, seed=1)
        self.assertEqual(len(slots), 50)
        counts = Counter(s.difficulty for s in slots)
        self.assertEqual(counts["easy"], PAPER_DIFFICULTY_50["easy"])
        self.assertEqual(counts["medium"], PAPER_DIFFICULTY_50["medium"])
        self.assertEqual(counts["hard"], PAPER_DIFFICULTY_50["hard"])
        by_sec = Counter((s.section, s.difficulty) for s in slots)
        self.assertEqual(by_sec[("THINK", "easy")], 3)
        self.assertEqual(by_sec[("THINK", "medium")], 5)
        self.assertEqual(by_sec[("THINK", "hard")], 2)
        self.assertEqual(PAPER_DIFFICULTY_50["easy"], 13)
        self.assertEqual(PAPER_DIFFICULTY_50["hard"], 12)


class TestIndependentVerifier(unittest.TestCase):
    def test_rejects_constant_ap_next_term(self):
        q = _q(question="Find the next term in the number pattern:\n7, 11, 15, 19, 23, … ?")
        ok, errs = IndependentAnswerVerifier.validate(q)
        self.assertFalse(ok)
        self.assertTrue(any("constant-gap" in e.lower() or "ap" in e.lower() for e in errs))

    def test_rejects_full_ranking_second_place(self):
        q = _q(
            question=(
                "In a race, Farah finished before Asha, Asha finished before Diya, "
                "and Diya finished before Bala. Who finished second?"
            )
        )
        ok, errs = IndependentAnswerVerifier.validate(q)
        self.assertFalse(ok)

    def test_rejects_bare_factorial(self):
        q = _q(question="In how many different orders can 4 distinct books be arranged on a shelf?")
        ok, errs = IndependentAnswerVerifier.validate(q)
        self.assertFalse(ok)

    def test_rejects_parity_statements(self):
        q = _q(
            question="Statement 1: 11 is an odd number. Statement 2: 11 is divisible by 2. Which is true?"
        )
        ok, errs = IndependentAnswerVerifier.validate(q)
        self.assertFalse(ok)


class TestGate4TrivialVsEasy(unittest.TestCase):
    def test_medium_rejects_2plus2(self):
        q = _q(difficulty="medium", question="What is 2 + 2?", verification="Step 1: Add. Therefore, option A is correct.")
        passed, _ = Gate4DepthValidator.validate(q)
        self.assertFalse(passed)

    def test_stated_rule_sequence_rejected(self):
        q = _q(
            difficulty="easy",
            question="The number sequence increases by 4 each time:\n3, 7, 11, 15, …\nWhat is the next term?",
        )
        passed, errs = Gate4DepthValidator.validate(q)
        self.assertFalse(passed)
        self.assertTrue(any("trivial" in e.lower() or "sequence rule" in e.lower() for e in errs))


class TestGate5Structure(unittest.TestCase):
    def test_same_structure_different_names_rejected(self):
        g = Gate5NoveltyValidator()
        q1 = _q(
            question_id="a",
            question="Asha scored 12 and Bala scored 8. How many more did Asha score than Bala after doubling both?",
            construction_type="C1",
        )
        q2 = _q(
            question_id="b",
            question="Diya scored 20 and Farah scored 6. How many more did Diya score than Farah after doubling both?",
            construction_type="C2",
        )
        p1, _ = g.validate(q1)
        self.assertTrue(p1)
        p2, errs = g.validate(q2)
        self.assertFalse(p2)
        self.assertTrue(any("structure" in e.lower() for e in errs))

    def test_same_family_rejected(self):
        from src.quality_gates.question_bank import QuestionBank
        QuestionBank.clear()
        g = Gate5NoveltyValidator()
        q1 = _q(
            question_id="w1",
            question="A shop recorded kWh over four weeks: Week 1 (80 kWh), Week 2 (90 kWh), Week 3 (70 kWh), Week 4 (100 kWh). What was the average weekly amount?",
        )
        q2 = _q(
            question_id="w2",
            question="A shop recorded litres over four weeks: Week 1 (40 litres), Week 2 (50 litres), Week 3 (60 litres), Week 4 (70 litres). What was the average weekly amount?",
        )
        self.assertTrue(g.validate(q1)[0])
        ok, errs = g.validate(q2)
        self.assertFalse(ok)
        self.assertTrue(any("family" in e.lower() or "template" in e.lower() for e in errs))

    def test_same_number_set_rejected(self):
        from src.quality_gates.question_bank import QuestionBank
        QuestionBank.clear()
        g = Gate5NoveltyValidator()
        q1 = _q(
            question_id="n1",
            question="A vehicle travels at 40 km/h for 2 h, then at 60 km/h for 3 h, then rests 1 h. What total distance is travelled?",
        )
        q2 = _q(
            question_id="n2",
            question="Compute 40 plus 2 times 60 minus 3 plus 1 in a counting puzzle.",
        )
        self.assertTrue(g.validate(q1)[0])
        ok, errs = g.validate(q2)
        self.assertFalse(ok)
        self.assertTrue(any("number set" in e.lower() or "same numbers" in e.lower() for e in errs))

    def test_equation_two_true_options_rejected(self):
        q = _q(
            section="CREATE",
            question="Construct an equation that is true for every number x equal to 1 and that states \"a number plus 1 equals twice the number\". Which option works?",
            options={"A": "x + 1 = 2", "B": "1*x = 1", "C": "x - 9 = 40", "D": "x/9 = 40"},
            correct_answer="A",
            verification="Step 1: x+1=2 holds at x=1. Therefore, option A is correct.",
        )
        ok, errs = IndependentAnswerVerifier.validate(q)
        self.assertFalse(ok)
        self.assertTrue(any("ExactlyOne" in e or "true at x" in e.lower() for e in errs))


class TestPaperUniqueness(unittest.TestCase):
    def test_two_identical_skeletons_fail_paper(self):
        from src.quality_gates.paper_validator import PaperLevelValidator
        from src.schemas.question import ExamPaperSchema, ValidationSummary

        questions = []
        stem = (
            "A shop recorded kWh over four weeks: Week 1 ({a} kWh), Week 2 ({b} kWh), "
            "Week 3 ({c} kWh), Week 4 ({d} kWh). What was the average weekly amount?"
        )
        pairs = [(80, 90, 70, 100), (80, 90, 70, 100)]
        for i, nums in enumerate(pairs, start=1):
            q = _q(
                question_id=f"dup{i}",
                q_number=i,
                question=stem.format(a=nums[0], b=nums[1], c=nums[2], d=nums[3]),
                difficulty="easy",
            )
            q.validation = ValidationSummary(
                math="PASS",
                answer_key_integrity="PASS",
                cognitive_validation="PASS",
                details={"predicted_difficulty": "easy"},
            )
            questions.append(q)
        paper = ExamPaperSchema(title="t", total_questions=2, questions=questions)
        ok, report = PaperLevelValidator.validate_paper(paper)
        self.assertFalse(ok)
        self.assertTrue(
            any("template" in e.lower() or "family" in e.lower() or "number set" in e.lower()
                for e in report.get("errors", []))
        )


if __name__ == "__main__":
    unittest.main()
