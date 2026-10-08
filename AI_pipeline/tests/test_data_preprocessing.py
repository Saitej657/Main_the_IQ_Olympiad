import unittest
from pathlib import Path
from src.preprocessing.text_normalizer import TextNormalizer
from src.preprocessing.math_validator import MathValidator
from src.preprocessing.question_normalizer import QuestionNormalizer
from src.preprocessing.diagram_verifier import DiagramVerifier
from src.preprocessing.solution_reconciler import SolutionReconciler
from src.preprocessing.table_normalizer import TableNormalizer
from src.preprocessing.duplicate_detector import DuplicateDetector
from src.preprocessing.classifier_and_enricher import ClassifierAndEnricher
from src.preprocessing.provenance_tracker import ProvenanceTracker
from src.preprocessing.checksum_verifier import ChecksumVerifier
from src.schemas.processed_corpus import ProcessedItem, ProvenanceInfo

class TestDataPreprocessing(unittest.TestCase):

    def test_text_normalizer_quotes_and_boilerplate(self):
        normalizer = TextNormalizer()
        raw = '“Sample Question” with ‘single quotes’\nPage 14 of 45\nRoll No. : [    ]'
        cleaned, notes = normalizer.clean_and_normalize(raw)
        self.assertIn('"Sample Question"', cleaned)
        self.assertIn("'single quotes'", cleaned)
        self.assertNotIn("Page 14 of 45", cleaned)
        self.assertNotIn("Roll No", cleaned)

    def test_math_validator_balanced_and_unbalanced(self):
        validator = MathValidator()
        valid_latex = r"\frac{a}{b} + x^2 = y^2"
        is_valid, errs = validator.validate_latex_expression(valid_latex)
        self.assertTrue(is_valid)
        self.assertEqual(len(errs), 0)

        unbalanced_latex = r"\frac{a}{b + x^2"
        is_valid, errs = validator.validate_latex_expression(unbalanced_latex)
        self.assertFalse(is_valid)
        self.assertGreater(len(errs), 0)
        self.assertIn("curly brace", errs[0])

    def test_question_normalizer_option_keys(self):
        normalizer = QuestionNormalizer()
        raw_options = {"a": "Option One", "b": "Option Two", "c": "Option Three", "d": "Option Four"}
        norm_opts, clean_text, issues = normalizer.normalize_options(raw_options, "What is the capital?")
        self.assertEqual(norm_opts, {"A": "Option One", "B": "Option Two", "C": "Option Three", "D": "Option Four"})
        self.assertEqual(len(issues), 0)

    def test_question_normalizer_embedded_options(self):
        normalizer = QuestionNormalizer()
        q_text = "What is 2 + 2? (A) 1 (B) 2 (C) 3 (D) 4"
        norm_opts, clean_text, issues = normalizer.normalize_options(None, q_text)
        self.assertEqual(norm_opts, {"A": "1", "B": "2", "C": "3", "D": "4"})
        self.assertEqual(clean_text, "What is 2 + 2?")

    def test_solution_reconciler(self):
        reconciler = SolutionReconciler()
        sol_pages = [{
            "page_type": "solutions",
            "page_number": 5,
            "items": [
                {
                    "item_number": "15",
                    "correct_answer": "b",
                    "solution_or_explanation": "Detailed solution here."
                }
            ]
        }]
        sol_index = reconciler.build_solution_index(sol_pages)
        self.assertIn("15", sol_index)
        self.assertEqual(sol_index["15"]["correct_answer"], "B")

        ans, sol, issues = reconciler.reconcile_question(
            item_number="15",
            current_answer=None,
            current_solution=None,
            solution_index=sol_index,
            options={"A": "opt1", "B": "opt2", "C": "opt3", "D": "opt4"}
        )
        self.assertEqual(ans, "B")
        self.assertEqual(sol, "Detailed solution here.")

    def test_table_normalizer(self):
        normalizer = TableNormalizer()
        prov = ProvenanceInfo(
            source_pdf="pdf1.pdf",
            source_page=2,
            canonical_json_ref="ref",
            processed_at="2026-09-23T00:00:00Z"
        )
        table_dict = {
            "headers": ["Col 1", "Col 2"],
            "rows": [["A", "B"], ["C", "D"]]
        }
        proc_tbl, issues = normalizer.normalize_table(table_dict, prov)
        self.assertEqual(proc_tbl.quality_status, "VALIDATED")
        self.assertIn("| Col 1 | Col 2 |", proc_tbl.markdown)
        self.assertIn("| A | B |", proc_tbl.markdown)

    def test_duplicate_detector(self):
        detector = DuplicateDetector()
        prov = ProvenanceInfo(
            source_pdf="pdf1.pdf",
            source_page=1,
            canonical_json_ref="ref",
            processed_at="2026-09-23T00:00:00Z"
        )
        it1 = ProcessedItem(
            id="item_1",
            content_type="multiple_choice_question",
            provenance=prov,
            question_text="What is 5 + 5?",
            options={"A": "10", "B": "20"}
        )
        it2 = ProcessedItem(
            id="item_2",
            content_type="multiple_choice_question",
            provenance=prov,
            question_text="What is 5 + 5?",
            options={"A": "10", "B": "20"}
        )
        results = detector.check_and_tag_duplicates([it1, it2])
        self.assertFalse(results[0].is_duplicate)
        self.assertTrue(results[1].is_duplicate)
        self.assertEqual(results[1].duplicate_of_id, "item_1")

    def test_classifier_and_enricher(self):
        enricher = ClassifierAndEnricher()
        prov = ProvenanceInfo(
            source_pdf="pdf1.pdf",
            source_page=1,
            canonical_json_ref="ref",
            processed_at="2026-09-23T00:00:00Z"
        )
        math_item = ProcessedItem(
            id="m1",
            content_type="multiple_choice_question",
            provenance=prov,
            question_text="Find the perimeter of a rectangle with length 10 cm and breadth 5 cm.",
            options={"A": "30 cm", "B": "25 cm", "C": "15 cm", "D": "50 cm"}
        )
        classified = enricher.classify_and_enrich(math_item)
        self.assertEqual(classified.subject, "Mathematics")
        self.assertEqual(classified.topic, "Geometry & Mensuration")
        self.assertEqual(classified.bloom_taxonomy, "Procedural")

    def test_checksum_verifier_snapshot(self):
        verifier = ChecksumVerifier()
        checksums = verifier.snapshot_canonical_assets()
        self.assertGreaterEqual(len(checksums), 7)
        is_identical, manifest = verifier.verify_immutability(checksums)
        self.assertTrue(is_identical)
        self.assertTrue(manifest.all_checksums_matched)

if __name__ == "__main__":
    unittest.main()
