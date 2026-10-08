import os
import sys
import json
import time
from pathlib import Path
from typing import List, Dict, Any, Tuple
from datetime import datetime, timezone

from qdrant_client.models import PointStruct, VectorParams, Distance
from src.config import (
    CHUNKED_CORPUS_DIR, EXAMIQ_COLLECTION_NAME, EMBEDDING_DIMENSION,
    GEMINI_API_KEY, GEMINI_EMBED_MODEL
)
from src.schemas.chunk import RetrievalChunk
from src.ingestion.vector_store import QdrantVectorStore

class CognitiveIndexer:
    """
    Phase 2C: Ingests 4,653 semantic retrieval chunks from chunked_corpus/all_chunks.json
    into the unified Qdrant collection 'examiq_cognitive_knowledge'.
    Strictly enforces 768-d vector embeddings using gemini-embedding-2.
    """

    def __init__(self, vector_store: QdrantVectorStore = None, batch_size: int = 50):
        self.vector_store = vector_store or QdrantVectorStore()
        self.batch_size = batch_size
        self.cache_dir = Path(CHUNKED_CORPUS_DIR) / "embedding_cache"
        self.cache_dir.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def infer_cognitive_section(subject: str, topic: str, reasoning_type: str) -> Tuple[str, float]:
        """
        Maps subject, topic, and reasoning type to Olympiad cognitive sections:
        THINK, SOLVE, ANALYSE, DECIDE, CREATE.
        Returns: (section_name, confidence_score)
        """
        subj_lower = subject.lower()
        topic_lower = topic.lower()

        if "mental ability" in subj_lower or reasoning_type == "Visual_Spatial":
            if "construction" in topic_lower or "pattern generation" in topic_lower:
                return "CREATE", 0.90
            return "THINK", 0.95

        if "mathematics" in subj_lower:
            if any(t in topic_lower for t in ["construction", "geometry & mensuration"]):
                return "ANALYSE", 0.92
            elif any(t in topic_lower for t in ["profit", "loss", "speed", "distance", "interest", "percentage"]):
                return "ANALYSE", 0.95
            elif "table" in topic_lower or "data" in topic_lower:
                return "DECIDE", 0.90
            else:
                return "SOLVE", 0.95

        if "language" in subj_lower or "english" in subj_lower:
            return "DECIDE", 0.88

        return "THINK", 0.85

    @staticmethod
    def extract_concepts(topic: str, subject: str, content: str) -> List[str]:
        """
        Extracts key conceptual tags from topic and content.
        """
        concepts = set()
        if topic and topic != "General":
            concepts.add(topic)
        if subject and subject != "General":
            concepts.add(subject)

        # Keyword concept matching
        content_lower = content.lower()
        concept_keywords = [
            "Pythagoras Theorem", "Prime Factorization", "LCM", "HCF", "Fractions",
            "Decimals", "Perimeter", "Area", "Volume", "Odd Man Out", "Mirror Image",
            "Series Completion", "Analogy", "Paper Folding", "Embedded Figures",
            "Simple Interest", "Profit & Loss", "Speed & Distance", "Algebraic Expressions"
        ]
        for kw in concept_keywords:
            if kw.lower() in content_lower:
                concepts.add(kw)

        return sorted(list(concepts))

    def load_cached_embedding(self, chunk_id: str) -> List[float]:
        cache_file = self.cache_dir / f"{chunk_id}.json"
        if cache_file.exists():
            try:
                with open(cache_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    vec = data.get("vector")
                    if vec and len(vec) == EMBEDDING_DIMENSION:
                        return vec
            except Exception:
                pass
        return None

    def save_cached_embedding(self, chunk_id: str, vector: List[float]):
        cache_file = self.cache_dir / f"{chunk_id}.json"
        try:
            with open(cache_file, "w", encoding="utf-8") as f:
                json.dump({"chunk_id": chunk_id, "vector": vector}, f)
        except Exception:
            pass

    def run_indexing(self, dry_run: bool = False) -> Dict[str, Any]:
        print("\n" + "=" * 65)
        print("PHASE 2C: EMBEDDING GENERATION & QDRANT VECTOR INDEXING")
        print(f"Target Collection: {EXAMIQ_COLLECTION_NAME}")
        print(f"Model: {GEMINI_EMBED_MODEL} | Dimension: {EMBEDDING_DIMENSION} | Distance: COSINE")
        print("=" * 65)

        # Ensure fresh collection exists with exact parameters (768-d, Cosine)
        if self.vector_store.client.collection_exists(EXAMIQ_COLLECTION_NAME):
            print(f"Resetting existing collection '{EXAMIQ_COLLECTION_NAME}' for clean indexing...")
            self.vector_store.client.delete_collection(EXAMIQ_COLLECTION_NAME)

        print(f"Creating collection '{EXAMIQ_COLLECTION_NAME}' with size={EMBEDDING_DIMENSION}, distance=COSINE...")
        self.vector_store.client.create_collection(
            collection_name=EXAMIQ_COLLECTION_NAME,
            vectors_config=VectorParams(size=EMBEDDING_DIMENSION, distance=Distance.COSINE)
        )

        chunks_file = Path(CHUNKED_CORPUS_DIR) / "all_chunks.json"
        if not chunks_file.exists():
            raise FileNotFoundError(f"Unified chunks file not found at {chunks_file}. Run chunking first.")

        with open(chunks_file, "r", encoding="utf-8") as f:
            raw_chunks = json.load(f)

        chunks = [RetrievalChunk.model_validate(c) for c in raw_chunks]
        total_chunks = len(chunks)
        print(f"\nLoaded {total_chunks} semantic retrieval chunks from {chunks_file.name}.")

        points_to_upsert: List[PointStruct] = []
        uncached_indices: List[int] = []
        vectors: Dict[str, List[float]] = {}

        # 1. Check local cache
        print("\n[Step 1/3] Checking local embedding cache...")
        cached_count = 0
        for idx, chunk in enumerate(chunks):
            cached_vec = self.load_cached_embedding(chunk.chunk_id)
            if cached_vec:
                vectors[chunk.chunk_id] = cached_vec
                cached_count += 1
            else:
                uncached_indices.append(idx)

        print(f"Found {cached_count}/{total_chunks} cached embeddings. {len(uncached_indices)} to generate.")

        # 2. Batch Embedding Generation for uncached chunks
        if uncached_indices:
            print(f"\n[Step 2/3] Generating 768-d embeddings in batches of {self.batch_size} via {GEMINI_EMBED_MODEL}...")
            total_batches = (len(uncached_indices) + self.batch_size - 1) // self.batch_size

            for b_idx in range(total_batches):
                start = b_idx * self.batch_size
                end = min(start + self.batch_size, len(uncached_indices))
                batch_chunk_indices = uncached_indices[start:end]
                batch_chunks = [chunks[i] for i in batch_chunk_indices]
                batch_texts = [c.content for c in batch_chunks]

                print(f"  --> Batch {b_idx + 1:02d}/{total_batches:02d} ({len(batch_texts)} texts)...", end=" ", flush=True)

                if dry_run or not self.vector_store.genai_client:
                    # Deterministic offline unit vectors
                    batch_vecs = [self.vector_store.generate_embedding(t) for t in batch_texts]
                else:
                    batch_vecs = self.vector_store.generate_embeddings_batch(batch_texts)

                # Validate dimension
                for chunk, vec in zip(batch_chunks, batch_vecs):
                    if len(vec) != EMBEDDING_DIMENSION:
                        raise ValueError(f"CRITICAL: Embedding dimension mismatch! Expected {EMBEDDING_DIMENSION}, got {len(vec)}")
                    vectors[chunk.chunk_id] = vec
                    self.save_cached_embedding(chunk.chunk_id, vec)

                print("OK")
                if not dry_run and self.vector_store.genai_client:
                    time.sleep(0.5)  # Rate limiting courtesy pause

        # 3. Assemble Qdrant PointStructs with required 16-field payload
        print(f"\n[Step 3/3] Constructing PointStruct payloads and indexing into Qdrant '{EXAMIQ_COLLECTION_NAME}'...")

        for idx, chunk in enumerate(chunks):
            vec = vectors[chunk.chunk_id]
            cog_sec, cog_conf = self.infer_cognitive_section(chunk.subject, chunk.topic, chunk.bloom_taxonomy)
            concepts = self.extract_concepts(chunk.topic, chunk.subject, chunk.content)

            # Build exact required payload schema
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
                "content": chunk.content,
                "options": chunk.options,
                "correct_answer": chunk.correct_answer,
                "math_latex": chunk.math_latex,
                "token_count": chunk.token_count
            }

            # Qdrant integer or UUID point id
            import uuid
            point_id = str(uuid.uuid5(uuid.NAMESPACE_DNS, f"{chunk.source_pdf}_p{chunk.source_page:02d}_{idx}_{chunk.chunk_id}"))

            points_to_upsert.append(
                PointStruct(
                    id=point_id,
                    vector=vec,
                    payload=payload
                )
            )

        # Upsert in chunks of 200 points
        upsert_batch_size = 200
        total_upsert_batches = (len(points_to_upsert) + upsert_batch_size - 1) // upsert_batch_size
        print(f"Upserting {len(points_to_upsert)} points in {total_upsert_batches} batch(es)...")

        for ub in range(total_upsert_batches):
            u_start = ub * upsert_batch_size
            u_end = min(u_start + upsert_batch_size, len(points_to_upsert))
            sub_points = points_to_upsert[u_start:u_end]
            self.vector_store.client.upsert(
                collection_name=EXAMIQ_COLLECTION_NAME,
                points=sub_points
            )
            print(f"  --> Upserted points {u_start + 1} to {u_end}/{len(points_to_upsert)}")

        # Verification & Audit
        print("\nVerifying Qdrant collection state...")
        col_info = self.vector_store.client.get_collection(EXAMIQ_COLLECTION_NAME)
        points_count = col_info.points_count
        print(f"Collection '{EXAMIQ_COLLECTION_NAME}' indexed points: {points_count}")

        # Test sample queries
        print("\nTesting semantic search queries on 'examiq_cognitive_knowledge'...")
        test_queries = [
            "triangle geometry right angle hypotenuse",
            "figure series completion missing pattern",
            "lcm and hcf numbers problem"
        ]
        test_results = {}
        for q in test_queries:
            hits = self.vector_store.search_rrf(q, collection_name=EXAMIQ_COLLECTION_NAME, limit=2)
            top_hit = hits[0] if hits else None
            top_topic = top_hit["payload"].get("topic") if top_hit else "None"
            top_sec = top_hit["payload"].get("cognitive_sections") if top_hit else "None"
            print(f"  Query: '{q}' -> Top hit section: {top_sec}, topic: {top_topic} (score: {top_hit['score'] if top_hit else 0.0:.3f})")
            test_results[q] = {
                "top_section": top_sec,
                "top_topic": top_topic,
                "score": top_hit["score"] if top_hit else 0.0
            }

        # Generate Indexing Audit Report
        self._generate_indexing_report(points_count, chunks, test_results)

        print("\n" + "=" * 65)
        print("PHASE 2C COMPLETE: KNOWLEDGE BASE INDEXED IN QDRANT")
        print(f"Collection: {EXAMIQ_COLLECTION_NAME}")
        print(f"Total Points: {points_count} (Vector Dimension: {EMBEDDING_DIMENSION})")
        print("=" * 65 + "\n")

        return {
            "collection_name": EXAMIQ_COLLECTION_NAME,
            "points_count": points_count,
            "vector_dimension": EMBEDDING_DIMENSION,
            "test_results": test_results
        }

    def _generate_indexing_report(self, points_count: int, chunks: List[RetrievalChunk], test_results: dict):
        report_file = Path(CHUNKED_CORPUS_DIR) / "indexing_report.md"
        with open(report_file, "w", encoding="utf-8") as rf:
            rf.write("# Phase 2C: Qdrant Vector Indexing Audit Report\n\n")
            rf.write(f"- **Indexed At**: `{datetime.now(timezone.utc).isoformat()}`\n")
            rf.write(f"- **Qdrant Collection**: `{EXAMIQ_COLLECTION_NAME}`\n")
            rf.write(f"- **Embedding Model**: `{GEMINI_EMBED_MODEL}`\n")
            rf.write(f"- **Vector Dimensionality**: `{EMBEDDING_DIMENSION}` (Explicitly configured)\n")
            rf.write(f"- **Distance Metric**: `COSINE`\n")
            rf.write(f"- **Total Indexed Points**: `{points_count}`\n\n")

            rf.write("## Cognitive Section Distribution in Qdrant\n\n")
            cog_dist = {}
            for c in chunks:
                sec, _ = self.infer_cognitive_section(c.subject, c.topic, c.bloom_taxonomy)
                cog_dist[sec] = cog_dist.get(sec, 0) + 1

            rf.write("| Cognitive Section | Points Count | Purpose |\n")
            rf.write("| :--- | :---: | :--- |\n")
            rf.write(f"| **THINK** | {cog_dist.get('THINK', 0)} | Visual/spatial reasoning & pattern puzzles |\n")
            rf.write(f"| **SOLVE** | {cog_dist.get('SOLVE', 0)} | Direct computation & mathematical problem solving |\n")
            rf.write(f"| **ANALYSE** | {cog_dist.get('ANALYSE', 0)} | Multi-step geometric deduction & word problems |\n")
            rf.write(f"| **DECIDE** | {cog_dist.get('DECIDE', 0)} | Logical comparison, tabular data & language passages |\n")
            rf.write(f"| **CREATE** | {cog_dist.get('CREATE', 0)} | Geometric constructions & pattern generation |\n\n")

            rf.write("## Sample Search Retrieval Validation\n\n")
            rf.write("| Test Query | Top Hit Section | Top Hit Topic | Score |\n")
            rf.write("| :--- | :---: | :---: | :---: |\n")
            for q, res in test_results.items():
                rf.write(f"| `{q}` | `{res['top_section']}` | `{res['top_topic']}` | `{res['score']:.4f}` |\n")

        print(f"Saved Indexing Audit Report to: {report_file}")

if __name__ == "__main__":
    indexer = CognitiveIndexer()
    indexer.run_indexing()
