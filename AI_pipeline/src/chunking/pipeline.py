import os
import sys
import json
from pathlib import Path
from typing import List, Dict
from datetime import datetime, timezone

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

from src.config import PROCESSED_CORPUS_DIR, CHUNKED_CORPUS_DIR
from src.schemas.processed_corpus import ProcessedDocument
from src.schemas.chunk import RetrievalChunk, ChunkedDocumentSummary, ChunkedCorpusSummary
from src.chunking.question_chunker import QuestionChunker
from src.chunking.table_chunker import TableChunker
from src.chunking.passage_chunker import PassageChunker

class ChunkingPipeline:
    """
    Executes Phase 2B: Atomic & Semantic Chunking across all processed clean documents.
    Generates self-contained retrieval chunks for Qdrant indexing and hybrid RAG.
    """

    def __init__(self):
        self.question_chunker = QuestionChunker()
        self.table_chunker = TableChunker()
        self.passage_chunker = PassageChunker()

    def run_pipeline(self) -> List[RetrievalChunk]:
        print("\n" + "=" * 65)
        print("PHASE 2B: ATOMIC & SEMANTIC CHUNKING PIPELINE")
        print("=" * 65)

        all_chunks: List[RetrievalChunk] = []
        doc_summaries: List[ChunkedDocumentSummary] = []

        for i in range(1, 8):
            pdf_stem = f"pdf{i}"
            doc_path = Path(PROCESSED_CORPUS_DIR) / pdf_stem / f"processed_{pdf_stem}.json"

            if not doc_path.exists():
                print(f"[Warning] Processed file not found: {doc_path}")
                continue

            print(f"\nChunking {pdf_stem}.pdf (Source: {doc_path.name})...")
            with open(doc_path, "r", encoding="utf-8") as f:
                doc_dict = json.load(f)

            doc = ProcessedDocument.model_validate(doc_dict)
            doc_chunks: List[RetrievalChunk] = []

            # 1. Chunk Items
            q_count = 0
            p_count = 0
            other_count = 0

            for item in doc.items:
                if item.content_type in ("multiple_choice_question", "descriptive_question"):
                    chunk = self.question_chunker.chunk_question(item)
                    q_count += 1
                elif item.content_type == "reading_passage":
                    chunk = self.passage_chunker.chunk_item(item)
                    p_count += 1
                else:
                    chunk = self.passage_chunker.chunk_item(item)
                    other_count += 1
                doc_chunks.append(chunk)

            # 2. Chunk Tables
            tbl_count = 0
            for table in doc.tables:
                tbl_chunk = self.table_chunker.chunk_table(table)
                doc_chunks.append(tbl_chunk)
                tbl_count += 1

            # Summary for this document
            diag_chunks = sum(1 for c in doc_chunks if c.has_diagram)
            avg_toks = (sum(c.token_count for c in doc_chunks) / len(doc_chunks)) if doc_chunks else 0.0

            summary = ChunkedDocumentSummary(
                pdf_name=f"{pdf_stem}.pdf",
                total_chunks=len(doc_chunks),
                question_chunks=q_count,
                table_chunks=tbl_count,
                passage_chunks=p_count,
                other_chunks=other_count,
                diagram_chunks=diag_chunks,
                avg_tokens=round(avg_toks, 1)
            )
            doc_summaries.append(summary)

            # Save per-PDF chunks
            out_doc_dir = Path(CHUNKED_CORPUS_DIR) / pdf_stem
            out_doc_dir.mkdir(parents=True, exist_ok=True)
            out_chunks_file = out_doc_dir / f"chunks_{pdf_stem}.json"
            with open(out_chunks_file, "w", encoding="utf-8") as out_f:
                json.dump([c.model_dump() for c in doc_chunks], out_f, indent=2)

            print(f"  --> Saved {len(doc_chunks)} chunks to: {out_chunks_file}")
            print(f"      [Questions: {q_count} | Tables: {tbl_count} | Diagrams: {diag_chunks} | Avg Tokens: {summary.avg_tokens}]")

            all_chunks.extend(doc_chunks)

        # Save Unified Chunks File
        unified_file = Path(CHUNKED_CORPUS_DIR) / "all_chunks.json"
        print(f"\nWriting unified chunk corpus ({len(all_chunks)} chunks) to: {unified_file}...")
        with open(unified_file, "w", encoding="utf-8") as uf:
            json.dump([c.model_dump() for c in all_chunks], uf, indent=2)

        # Save Overall Chunked Corpus Summary & Report
        total_tokens = sum(c.token_count for c in all_chunks)
        overall_avg_tokens = round(total_tokens / len(all_chunks), 1) if all_chunks else 0.0

        corpus_summary = ChunkedCorpusSummary(
            generated_at=datetime.now(timezone.utc).isoformat(),
            pipeline_version="2.0.0",
            total_documents=len(doc_summaries),
            total_chunks=len(all_chunks),
            total_question_chunks=sum(s.question_chunks for s in doc_summaries),
            total_table_chunks=sum(s.table_chunks for s in doc_summaries),
            total_passage_chunks=sum(s.passage_chunks for s in doc_summaries),
            total_other_chunks=sum(s.other_chunks for s in doc_summaries),
            total_diagram_chunks=sum(s.diagram_chunks for s in doc_summaries),
            avg_tokens_per_chunk=overall_avg_tokens,
            subject_breakdown={
                "Mathematics": sum(1 for c in all_chunks if c.subject == "Mathematics"),
                "Mental Ability": sum(1 for c in all_chunks if c.subject == "Mental Ability"),
                "Language / English": sum(1 for c in all_chunks if c.subject == "Language / English"),
                "General": sum(1 for c in all_chunks if c.subject == "General")
            },
            quality_breakdown={
                "VALIDATED": sum(1 for c in all_chunks if c.quality_status == "VALIDATED"),
                "REVIEW_REQUIRED": sum(1 for c in all_chunks if c.quality_status == "REVIEW_REQUIRED")
            },
            documents_summary=doc_summaries
        )

        summary_file = Path(CHUNKED_CORPUS_DIR) / "chunking_summary.json"
        with open(summary_file, "w", encoding="utf-8") as sf:
            sf.write(corpus_summary.model_dump_json(indent=2))

        self._generate_report(corpus_summary, doc_summaries)

        print("\n" + "=" * 65)
        print("CHUNKING COMPLETE: RETRIEVAL CHUNKS READY")
        print(f"Total Chunks: {len(all_chunks)}")
        print(f"Questions: {corpus_summary.total_question_chunks} | Tables: {corpus_summary.total_table_chunks} | Diagrams: {corpus_summary.total_diagram_chunks}")
        print(f"Average Token Size: {overall_avg_tokens} tokens/chunk")
        print(f"Output Directory: {CHUNKED_CORPUS_DIR}")
        print("=" * 65 + "\n")

        return all_chunks

    def _generate_report(self, summary: ChunkedCorpusSummary, doc_summaries: List[ChunkedDocumentSummary]):
        report_file = Path(CHUNKED_CORPUS_DIR) / "chunking_report.md"
        with open(report_file, "w", encoding="utf-8") as rf:
            rf.write("# Phase 2B: Atomic & Semantic Chunking Report\n\n")
            rf.write(f"- **Generated At**: `{summary.generated_at}`\n")
            rf.write(f"- **Pipeline Version**: `{summary.pipeline_version}`\n")
            rf.write(f"- **Total Retrieval Chunks**: `{summary.total_chunks}`\n")
            rf.write(f"- **Total Question Chunks**: `{summary.total_question_chunks}`\n")
            rf.write(f"- **Total Structured Table Chunks**: `{summary.total_table_chunks}`\n")
            rf.write(f"- **Total Passage / Instruction Chunks**: `{summary.total_passage_chunks + summary.total_other_chunks}`\n")
            rf.write(f"- **Diagram Chunks (Visual Puzzles / Geometry)**: `{summary.total_diagram_chunks}`\n")
            rf.write(f"- **Average Token Count**: `{summary.avg_tokens_per_chunk}` tokens/chunk\n\n")

            rf.write("## Subject Breakdown\n\n")
            rf.write("| Subject | Chunks Count |\n")
            rf.write("| :--- | :---: |\n")
            for subj, cnt in summary.subject_breakdown.items():
                rf.write(f"| **{subj}** | {cnt} |\n")

            rf.write("\n## Quality Status Breakdown\n\n")
            rf.write(f"- **VALIDATED**: `{summary.quality_breakdown['VALIDATED']}` chunks\n")
            rf.write(f"- **REVIEW_REQUIRED**: `{summary.quality_breakdown['REVIEW_REQUIRED']}` chunks\n\n")

            rf.write("## Per-Document Chunk Breakdown\n\n")
            rf.write("| Document | Total Chunks | Questions | Tables | Passages / Other | Diagrams | Avg Tokens |\n")
            rf.write("| :--- | :---: | :---: | :---: | :---: | :---: | :---: |\n")
            for ds in doc_summaries:
                rf.write(f"| `{ds.pdf_name}` | {ds.total_chunks} | {ds.question_chunks} | {ds.table_chunks} | {ds.passage_chunks + ds.other_chunks} | {ds.diagram_chunks} | {ds.avg_tokens} |\n")

        print(f"Saved Chunking Audit Report to: {report_file}")

if __name__ == "__main__":
    pipeline = ChunkingPipeline()
    pipeline.run_pipeline()
