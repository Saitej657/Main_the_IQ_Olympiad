import unittest
from src.schemas.processed_corpus import ProcessedItem, ProcessedTable, CleanDiagramRef, ProvenanceInfo
from src.chunking.question_chunker import QuestionChunker
from src.chunking.table_chunker import TableChunker
from src.chunking.passage_chunker import PassageChunker

class TestChunking(unittest.TestCase):

    def setUp(self):
        self.prov = ProvenanceInfo(
            source_pdf="pdf6.pdf",
            source_page=1,
            original_item_number="45",
            canonical_json_ref="extracted_assets/pdf6/canonical_pdf6.json#page_1",
            processed_at="2026-09-23T00:00:00Z"
        )

    def test_atomic_question_chunker(self):
        diag = CleanDiagramRef(
            diagram_id="p1_d45",
            file_path="extracted_assets/pdf6/diagrams/p1_p1_d45.png",
            absolute_path="D:/rag-model-exam-iq/extracted_assets/pdf6/diagrams/p1_p1_d45.png",
            file_exists=True,
            file_size_bytes=12000,
            bounding_box_norm=[100, 100, 200, 200],
            diagram_type="illustration",
            visual_description="A 4-quadrant cross showing circles added counter-clockwise."
        )
        item = ProcessedItem(
            id="pdf6_p01_q45",
            content_type="multiple_choice_question",
            provenance=self.prov,
            question_text="Select the correct figure from the Answer Figures that completes the series.",
            options={"A": "Figure (a)", "B": "Figure (b)", "C": "Figure (c)", "D": "Figure (d)"},
            correct_answer="B",
            solution_explanation="Circles increment by 1 in each quadrant.",
            has_diagram=True,
            diagrams=[diag],
            math_latex=[],
            subject="Mental Ability",
            topic="Figure Series Completion",
            bloom_taxonomy="Visual_Spatial"
        )

        chunker = QuestionChunker()
        chunk = chunker.chunk_question(item)

        self.assertEqual(chunk.chunk_id, "chk_pdf6_p01_q45")
        self.assertEqual(chunk.chunk_type, "question")
        self.assertIn("Select the correct figure", chunk.content)
        self.assertIn("(A) Figure (a)", chunk.content)
        self.assertIn("(D) Figure (d)", chunk.content)
        self.assertIn("Visual Diagram", chunk.content)
        self.assertIn("circles added counter-clockwise", chunk.content)
        self.assertIn("Answer Key: B", chunk.content)
        self.assertIn("Circles increment by 1", chunk.content)
        self.assertGreater(chunk.token_count, 20)
        self.assertEqual(chunk.metadata["subject"], "Mental Ability")
        self.assertTrue(chunk.has_diagram)
        self.assertEqual(len(chunk.diagram_image_paths), 1)

    def test_table_chunker(self):
        tbl = ProcessedTable(
            table_id="tbl_1",
            provenance=self.prov,
            headers=["Subject", "Questions", "Marks"],
            rows=[["Mental Ability", "40", "50"], ["Arithmetic", "20", "25"]],
            markdown="| Subject | Questions | Marks |\n|---|---|---|\n| Mental Ability | 40 | 50 |\n| Arithmetic | 20 | 25 |",
            caption="Exam Pattern"
        )
        chunker = TableChunker()
        chunk = chunker.chunk_table(tbl)

        self.assertEqual(chunk.chunk_type, "table")
        self.assertIn("Caption: Exam Pattern", chunk.content)
        self.assertIn("| Mental Ability | 40 | 50 |", chunk.content)
        self.assertGreater(chunk.token_count, 10)
        self.assertEqual(chunk.metadata["num_rows"], 2)

    def test_passage_chunker(self):
        item = ProcessedItem(
            id="pdf1_p02_passage1",
            content_type="reading_passage",
            provenance=self.prov,
            question_text="Once upon a time in a dense forest, an elephant and an ant formed an unlikely friendship.",
            options={},
            subject="Language / English",
            topic="Reading Comprehension",
            bloom_taxonomy="Recall"
        )
        chunker = PassageChunker()
        chunk = chunker.chunk_item(item)

        self.assertEqual(chunk.chunk_type, "reading_passage")
        self.assertIn("elephant and an ant", chunk.content)
        self.assertGreater(chunk.token_count, 5)

if __name__ == "__main__":
    unittest.main()
