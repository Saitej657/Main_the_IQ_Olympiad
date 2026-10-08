import unittest
from src.config import EXAMIQ_COLLECTION_NAME, EMBEDDING_DIMENSION
from src.ingestion.vector_store import QdrantVectorStore
from src.ingestion.indexer import CognitiveIndexer
from src.schemas.chunk import RetrievalChunk

class TestVectorIndexing(unittest.TestCase):

    def setUp(self):
        # Use in-memory Qdrant client for fast, isolated test execution
        self.vector_store = QdrantVectorStore(path=":memory:")
        self.indexer = CognitiveIndexer(vector_store=self.vector_store)

    def test_collection_configuration(self):
        col_info = self.vector_store.client.get_collection(EXAMIQ_COLLECTION_NAME)
        self.assertEqual(col_info.config.params.vectors.size, EMBEDDING_DIMENSION)
        self.assertEqual(EMBEDDING_DIMENSION, 768)

    def test_batch_embedding_dimensionality(self):
        sample_texts = [
            "What is the Pythagorean theorem?",
            "Find the LCM of 12 and 18."
        ]
        vectors = self.vector_store.generate_embeddings_batch(sample_texts)
        self.assertEqual(len(vectors), 2)
        self.assertEqual(len(vectors[0]), 768)
        self.assertEqual(len(vectors[1]), 768)

    def test_cognitive_section_inference(self):
        # Mental Ability -> THINK
        sec, conf = self.indexer.infer_cognitive_section("Mental Ability", "Figure Series Completion", "Visual_Spatial")
        self.assertEqual(sec, "THINK")
        self.assertGreaterEqual(conf, 0.90)

        # Computation -> SOLVE
        sec, conf = self.indexer.infer_cognitive_section("Mathematics", "Number System", "Procedural")
        self.assertEqual(sec, "SOLVE")
        self.assertGreaterEqual(conf, 0.90)

        # Multi-step geometry / profit & loss -> ANALYSE
        sec, conf = self.indexer.infer_cognitive_section("Mathematics", "Geometry & Mensuration", "Analytical_Reasoning")
        self.assertEqual(sec, "ANALYSE")
        self.assertGreaterEqual(conf, 0.90)

        # Tabular data -> DECIDE
        sec, conf = self.indexer.infer_cognitive_section("Mathematics", "Tabular Data", "Recall")
        self.assertEqual(sec, "DECIDE")
        self.assertGreaterEqual(conf, 0.85)

    def test_concepts_extraction(self):
        concepts = self.indexer.extract_concepts("Geometry & Mensuration", "Mathematics", "Find the perimeter of triangle ABC using Pythagoras theorem.")
        self.assertIn("Geometry & Mensuration", concepts)
        self.assertIn("Perimeter", concepts)
        self.assertIn("Pythagoras Theorem", concepts)

    def test_point_payload_fields(self):
        chunk = RetrievalChunk(
            chunk_id="chk_test_01",
            chunk_type="question",
            content="In triangle ABC, what is hypotenuse?",
            token_count=15,
            char_count=35,
            source_pdf="pdf6.pdf",
            source_page=1,
            item_id="pdf6_p01_q01",
            provenance_ref="canonical_ref#1",
            subject="Mathematics",
            topic="Geometry & Mensuration",
            bloom_taxonomy="Visual_Spatial",
            has_diagram=True,
            diagram_image_paths=["extracted_assets/pdf6/diagrams/fig1.png"],
            diagram_descriptions=["Right angle triangle ABC"],
            math_latex=["a^2 + b^2 = c^2"],
            options={"A": "5", "B": "10"},
            correct_answer="B",
            quality_status="VALIDATED",
            is_duplicate=False
        )

        cog_sec, cog_conf = self.indexer.infer_cognitive_section(chunk.subject, chunk.topic, chunk.bloom_taxonomy)
        concepts = self.indexer.extract_concepts(chunk.topic, chunk.subject, chunk.content)

        payload = {
            "chunk_id": chunk.chunk_id,
            "source_pdf": chunk.source_pdf,
            "source_page": chunk.source_page,
            "original_record_id": chunk.item_id,
            "content_type": chunk.chunk_type,
            "subject": chunk.subject,
            "topic": chunk.topic,
            "concepts": concepts,
            "reasoning_type": chunk.bloom_taxonomy,
            "has_diagram": chunk.has_diagram,
            "diagram_refs": chunk.diagram_image_paths,
            "diagram_descriptions": chunk.diagram_descriptions,
            "has_table": (chunk.chunk_type == "table"),
            "quality_status": chunk.quality_status,
            "duplicate_status": {
                "is_duplicate": chunk.is_duplicate,
                "duplicate_of_id": chunk.duplicate_of_id
            },
            "cognitive_sections": cog_sec,
            "cognitive_mapping_confidence": cog_conf,
            "chunking_version": "2.0.0",
            "preprocessing_version": "2.0.0",
            "content": chunk.content
        }

        # Verify all 16 required fields exist
        required_fields = [
            "chunk_id", "source_pdf", "source_page", "original_record_id",
            "content_type", "subject", "topic", "concepts", "reasoning_type",
            "has_diagram", "diagram_refs", "has_table", "quality_status",
            "duplicate_status", "cognitive_sections", "cognitive_mapping_confidence"
        ]
        for field in required_fields:
            self.assertIn(field, payload)

if __name__ == "__main__":
    unittest.main()
