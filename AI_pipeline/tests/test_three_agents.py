import os
import unittest
from pathlib import Path

from src.config import (
    MAX_AGENT_TEMPERATURE, AGENT_1_TEMPERATURE, AGENT_2_TEMPERATURE, AGENT_3_TEMPERATURE,
    get_agent_temperature, OUTPUT_PAPERS_DIR, DIAGRAMS_OUTPUT_DIR
)
from src.schemas.question import (
    CanonicalQuestion, DiagramMetadata, GenerationMetadata, ValidationSummary, ExamPaperSchema
)
from src.agents.knowledge_agent import KnowledgeAgent
from src.agents.question_generator import QuestionGeneratorAgent
from src.agents.cognitive_validator import CognitiveValidatorAgent
from src.agents.pipeline_orchestrator import ExamIQPipelineOrchestrator
from src.diagrams.generator import DiagramGenerator
from src.quality_gates.validator import QualityGateValidator
from src.quality_gates.option_sanity import OptionSanityValidator
from src.quality_gates.age_fairness import AgeFairnessValidator
from src.quality_gates.diagram_validator import DiagramValidator
from src.quality_gates.math_solver import SymPyMathSolver
from src.quality_gates.paper_validator import PaperLevelValidator
from src.pdf.exam_pdf_generator import ExamPDFGenerator


class MockVectorStore:
    """Lightweight mock vector store for testing RAG and provenance without remote services."""
    def search_rrf(self, query: str, limit: int = 5):
        return [
            {
                "score": 0.82,
                "payload": {
                    "chunk_id": "chk_past_2023_p14",
                    "source_pdf": "olympiad_2023.pdf",
                    "page_number": 14,
                    "content": "Modular arithmetic and parity invariants in alternating sequences."
                }
            },
            {
                "score": 0.75,
                "payload": {
                    "chunk_id": "chk_past_2022_p08",
                    "source_pdf": "olympiad_2022.pdf",
                    "page_number": 8,
                    "content": "Properties of medians dividing triangle areas into equal proportions."
                }
            }
        ]


class TestThreeAgentsExamIQ(unittest.TestCase):

    # =====================================================================
    # 1. Agent Temperature Tests
    # =====================================================================

    def test_agent_temperatures_never_exceed_limit(self):
        """Verify that agent temperatures are capped at <= 0.3 under all circumstances."""
        self.assertLessEqual(MAX_AGENT_TEMPERATURE, 0.3)
        self.assertLessEqual(AGENT_1_TEMPERATURE, 0.3)
        self.assertLessEqual(AGENT_2_TEMPERATURE, 0.3)
        self.assertLessEqual(AGENT_3_TEMPERATURE, 0.3)

        # Test clamping function
        os.environ["TEST_HIGH_TEMP"] = "0.9"
        clamped = get_agent_temperature("TEST_HIGH_TEMP", 0.2)
        self.assertLessEqual(clamped, 0.3)
        self.assertEqual(clamped, 0.3)

        # Test agent instantiation with high temperature requested
        mock_vs = MockVectorStore()
        k_agent = KnowledgeAgent(vector_store=mock_vs, temperature=0.8)
        self.assertLessEqual(k_agent.temperature, 0.3)

        q_agent = QuestionGeneratorAgent(temperature=1.0)
        self.assertLessEqual(q_agent.temperature, 0.3)

        c_agent = CognitiveValidatorAgent(temperature=0.7)
        self.assertLessEqual(c_agent.temperature, 0.3)

    # =====================================================================
    # 2. Generation Modes & Provenance Tests
    # =====================================================================

    def test_rag_grounded_and_hybrid_generation_provenance(self):
        """Verify that RAG/Hybrid modes preserve source chunk IDs without fabrication."""
        mock_vs = MockVectorStore()
        k_agent = KnowledgeAgent(vector_store=mock_vs, api_key="")
        knowledge = k_agent.retrieve_knowledge(section="THINK", topic="Parity")

        self.assertIn("chk_past_2023_p14", knowledge["source_chunk_ids"])
        self.assertIn("chk_past_2022_p08", knowledge["source_chunk_ids"])

        q_agent = QuestionGeneratorAgent(api_key="")
        candidate = q_agent.generate_candidate_question(
            section="THINK",
            topic="Parity Invariants",
            q_number=1,
            difficulty="medium",
            knowledge_context=knowledge
        )

        self.assertIn(candidate.generation.mode, ["RAG_GROUNDED", "HYBRID"])
        self.assertTrue(candidate.generation.retrieval_used)
        self.assertEqual(set(candidate.generation.source_chunk_ids), {"chk_past_2023_p14", "chk_past_2022_p08"})

    def test_model_knowledge_mode_no_fabricated_provenance(self):
        """Verify that in MODEL_KNOWLEDGE mode, retrieval_used is False and source_chunk_ids is empty."""
        q_agent = QuestionGeneratorAgent(api_key="")
        empty_knowledge = {
            "retrieved_context": "No chunks found",
            "source_chunk_ids": [],
            "retrieval_confidence": "WEAK"
        }

        candidate = q_agent.generate_candidate_question(
            section="SOLVE",
            topic="Work & Rates",
            q_number=21,
            difficulty="easy",
            knowledge_context=empty_knowledge
        )

        self.assertEqual(candidate.generation.mode, "MODEL_KNOWLEDGE")
        self.assertFalse(candidate.generation.retrieval_used)
        self.assertEqual(len(candidate.generation.source_chunk_ids), 0)

    # =====================================================================
    # 3. Option Sanity Tests
    # =====================================================================

    def test_exactly_four_options_sanity(self):
        """Verify that OptionSanityValidator enforces 4 distinct non-empty options A, B, C, D."""
        q_valid = CanonicalQuestion(
            question_id="TEST_001",
            section="THINK",
            question="What is the next term in sequence 1, 4, 9, 16, ...?",
            options={"A": "20", "B": "25", "C": "30", "D": "36"},
            correct_answer="B",
            verification="Terms are n^2. Next term is 5^2 = 25. Therefore, option B is correct."
        )
        is_valid, errors = OptionSanityValidator.validate(q_valid)
        self.assertTrue(is_valid)
        self.assertEqual(len(errors), 0)

        # Incomplete options (only 3)
        q_invalid = CanonicalQuestion(
            question_id="TEST_002",
            section="THINK",
            question="What is 2 + 2?",
            options={"A": "3", "B": "4", "C": "5"},
            correct_answer="B",
            verification="2+2=4. Option B is correct."
        )
        is_valid, errors = OptionSanityValidator.validate(q_invalid)
        self.assertFalse(is_valid)
        self.assertTrue(any("exactly keys A, B, C, D" in e for e in errors))

        # Duplicate options
        q_dup = CanonicalQuestion(
            question_id="TEST_003",
            section="THINK",
            question="What is 2 + 2?",
            options={"A": "4", "B": "4", "C": "5", "D": "6"},
            correct_answer="A",
            verification="2+2=4."
        )
        is_valid, errors = OptionSanityValidator.validate(q_dup)
        self.assertFalse(is_valid)
        self.assertTrue(any("duplicate values" in e for e in errors))

    # =====================================================================
    # 4. Diagram Required True/False & Validation Tests
    # =====================================================================

    def test_diagram_required_false_handling(self):
        """Verify that when diagram_required is False, diagram is null and validation passes."""
        q = CanonicalQuestion(
            question_id="TEST_NODIAG_001",
            section="SOLVE",
            question="A car travels 150 km in 3 hours at constant speed. What is its speed in km/h?",
            options={"A": "40 km/h", "B": "50 km/h", "C": "60 km/h", "D": "70 km/h"},
            correct_answer="B",
            verification="Speed = Distance / Time = 150 / 3 = 50 km/h. Therefore, option B is correct.",
            diagram_required=False,
            diagram=None
        )
        is_valid, errors = DiagramValidator.validate(q)
        self.assertTrue(is_valid)
        self.assertEqual(len(errors), 0)

    def test_diagram_required_true_generates_valid_image(self):
        """Verify programmatic diagram generation and validation for diagram_required=True."""
        q_id = "TEST_DIAG_001"
        diag_meta = DiagramMetadata(
            type="chart",
            description="Bar chart showing Efficiency Index for departments",
            alt_text="Performance bar chart",
            labels=["Dept P", "Dept Q", "Dept R", "Dept S"],
            spec={"kind": "chart_bar", "categories": ["Dept P", "Dept Q", "Dept R", "Dept S"], "values": [40, 70, 55, 80]}
        )

        rendered_meta = DiagramGenerator.generate_diagram(q_id, diag_meta)
        self.assertIsNotNone(rendered_meta)
        self.assertIsNotNone(rendered_meta.file_path)
        self.assertTrue(Path(rendered_meta.file_path).exists())

        q = CanonicalQuestion(
            question_id=q_id,
            section="ANALYSE",
            question="Refer to the figure showing efficiency index. Which department had highest performance?",
            options={"A": "Dept P", "B": "Dept Q", "C": "Dept R", "D": "Dept S"},
            correct_answer="D",
            verification="Dept S achieved highest score of 80. Therefore, option D is correct.",
            diagram_required=True,
            diagram=rendered_meta
        )
        is_valid, errors = DiagramValidator.validate(q)
        self.assertTrue(is_valid)
        self.assertEqual(len(errors), 0)

    def test_missing_mandatory_diagram_causes_failure(self):
        """Verify that missing mandatory diagram causes quality gate to fail."""
        q = CanonicalQuestion(
            question_id="TEST_MISSING_DIAG",
            section="ANALYSE",
            question="Refer to the figure below to determine the area of the shaded region.",
            options={"A": "12", "B": "16", "C": "20", "D": "24"},
            correct_answer="B",
            verification="Area = 16. Option B is correct.",
            diagram_required=True,
            diagram=DiagramMetadata(type="geometry", file_path="non_existent_file_path_123.png")
        )
        is_valid, errors = DiagramValidator.validate(q)
        self.assertFalse(is_valid)
        self.assertTrue(any("does not exist" in e for e in errors))

    def test_diagram_does_not_reveal_answer(self):
        """Verify that diagram metadata containing direct answer leakage is rejected."""
        mock_leak_path = Path(DIAGRAMS_OUTPUT_DIR) / "mock_leak.png"
        from PIL import Image
        Image.new("RGB", (100, 100), color="white").save(str(mock_leak_path))

        q = CanonicalQuestion(
            question_id="TEST_LEAK_001",
            section="ANALYSE",
            question="Refer to the figure to identify the missing angle.",
            options={"A": "30 degrees", "B": "45 degrees", "C": "60 degrees", "D": "90 degrees"},
            correct_answer="C",
            verification="Angle is 60 degrees. Option C is correct.",
            diagram_required=True,
            diagram=DiagramMetadata(
                type="geometry",
                file_path=str(mock_leak_path),
                description="Geometry figure where correct answer C is 60 degrees"
            )
        )

        is_valid, errors = DiagramValidator.validate(q)
        self.assertFalse(is_valid)
        self.assertTrue(any("answer leakage" in e for e in errors))

    # =====================================================================
    # 5. Agent 3 Authority & Math Gate Protection Tests
    # =====================================================================

    def test_agent_3_cannot_overwrite_correct_answer(self):
        """Verify that Agent 3 cannot overwrite or mutate correct_answer."""
        c_agent = CognitiveValidatorAgent(api_key="")
        q = CanonicalQuestion(
            question_id="TEST_AUTH_001",
            section="THINK",
            question="If f(x) = 2*x + 3, what is f(4)?",
            options={"A": "10", "B": "11", "C": "12", "D": "13"},
            correct_answer="B",
            verification="f(4) = 2*4 + 3 = 11. Therefore, option B is correct."
        )

        verdict, details = c_agent.validate_question(q)
        self.assertEqual(q.correct_answer, "B")

    def test_mathematical_gate_cannot_be_overridden(self):
        """Verify that when math solver records FAIL, Agent 3 cannot rescue it."""
        c_agent = CognitiveValidatorAgent(api_key="")
        q = CanonicalQuestion(
            question_id="TEST_MATH_FAIL",
            section="SOLVE",
            question="Solve the equation: 2*x + 10 = 20",
            options={"A": "5", "B": "10", "C": "15", "D": "20"},
            correct_answer="B",  # INCORRECT (correct is 5 = A)
            verification="2*x = 10, so x = 10. Option B is correct."
        )

        # Run Math Solver
        math_status, msg = SymPyMathSolver.verify_math_expression(q.question, q.options[q.correct_answer])
        self.assertEqual(math_status, "FAIL")
        q.validation.math = "FAIL"

        # Agent 3 Cognitive Validator MUST NOT rescue it
        verdict, details = c_agent.validate_question(q)
        self.assertEqual(verdict, "FAIL")
        self.assertEqual(q.validation.cognitive_validation, "FAIL")

    # =====================================================================
    # 6. Retry Limit & Paper-Level Validation Tests
    # =====================================================================

    def test_pipeline_orchestrator_retry_mechanism(self):
        """Verify pipeline retry loop enforces max_retries limit."""
        mock_vs = MockVectorStore()
        orchestrator = ExamIQPipelineOrchestrator(vector_store=mock_vs, max_retries=2, api_key="")
        self.assertEqual(orchestrator.max_retries, 2)

        q = orchestrator.generate_single_validated_question(
            section="THINK",
            topic="Invariants",
            q_number=1,
            difficulty="medium"
        )
        self.assertIsNotNone(q)
        self.assertIsNotNone(q.question_id)
        self.assertIn(q.correct_answer, {"A", "B", "C", "D"})

    def test_paper_level_validation_full_criteria(self):
        """Verify PaperLevelValidator enforces exactly 50 questions and 10 per section."""
        orchestrator = ExamIQPipelineOrchestrator(vector_store=MockVectorStore(), api_key="")
        paper = orchestrator.generate_full_exam_paper(
            paper_title="Test Olympiad Paper",
            total_questions=50
        )

        self.assertEqual(len(paper.questions), 50)
        self.assertEqual(paper.total_questions, 50)
        self.assertEqual(paper.total_marks, 100)
        self.assertEqual(paper.duration_minutes, 90)

        # Section counts
        for sec in ["THINK", "ANALYSE", "SOLVE", "DECIDE", "CREATE"]:
            self.assertEqual(paper.section_counts[sec], 10)

        # Validation status
        self.assertEqual(paper.validation_status, "PASSED")
        self.assertEqual(len(paper.validation_report["errors"]), 0)

    def test_pdf_generation_with_inline_diagrams(self):
        """Verify that student PDF and answer key PDF enforce fallback guards and generate diagrams inline."""
        orchestrator = ExamIQPipelineOrchestrator(vector_store=MockVectorStore(), api_key="")
        paper = orchestrator.generate_full_exam_paper(
            paper_title="PDF Test Olympiad Paper",
            total_questions=50,
            allow_fallback=True
        )

        # Enforce requirement: Fallback template papers MUST NEVER reach PDF by default
        with self.assertRaises(ValueError):
            ExamPDFGenerator.generate_student_paper_pdf(paper, allow_fallback=False)

        # When explicitly allowed for offline mock testing:
        student_pdf = ExamPDFGenerator.generate_student_paper_pdf(paper, allow_fallback=True)
        self.assertTrue(Path(student_pdf).exists())
        self.assertGreater(Path(student_pdf).stat().st_size, 5000)

        answer_key_pdf = ExamPDFGenerator.generate_answer_key_pdf(paper, allow_fallback=True)
        self.assertTrue(Path(answer_key_pdf).exists())
        self.assertGreater(Path(answer_key_pdf).stat().st_size, 5000)


if __name__ == "__main__":
    unittest.main()
