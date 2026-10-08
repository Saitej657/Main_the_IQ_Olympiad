from typing import Optional
from src.schemas.processed_corpus import ProcessedItem
from src.schemas.chunk import RetrievalChunk

class QuestionChunker:
    """
    Creates an atomic, self-contained RetrievalChunk from a ProcessedItem question.
    Strict Invariant: Never truncates or separates question prompt from its options,
    diagram descriptions, or math formulas.
    """

    @staticmethod
    def chunk_question(item: ProcessedItem) -> RetrievalChunk:
        lines = []

        # 1. Header with classification context
        q_type = "Multiple Choice Question" if item.options else "Descriptive Question"
        lines.append(f"[Type: {q_type} | Subject: {item.subject} | Topic: {item.topic} | Cognitive: {item.bloom_taxonomy}]")
        
        # 2. Source Provenance Tag
        lines.append(f"Source: {item.provenance.source_pdf}, Page {item.provenance.source_page}")

        # 3. Question Text
        if item.question_text:
            lines.append(f"Question: {item.question_text}")

        # 4. Diagram Descriptions (Embedded directly into text for dense semantic search!)
        diagram_paths = []
        diagram_descs = []
        if item.diagrams:
            for d in item.diagrams:
                diagram_paths.append(d.file_path)
                desc = d.visual_description.strip()
                if desc:
                    diagram_descs.append(desc)
                    lines.append(f"[Visual Diagram ({d.diagram_type}): {desc}]")
                else:
                    lines.append(f"[Visual Diagram ({d.diagram_type}): Image asset at {d.file_path}]")

        # 5. Options (A, B, C, D)
        if item.options:
            lines.append("Options:")
            for opt_key in sorted(item.options.keys()):
                lines.append(f"  ({opt_key}) {item.options[opt_key]}")

        # 6. Math LaTeX Expressions
        if item.math_latex:
            clean_latex = "; ".join(item.math_latex)
            lines.append(f"Math Formulas (LaTeX): {clean_latex}")

        # 7. Answer Key & Explanation (Crucial for Few-Shot / Setter Context)
        if item.correct_answer:
            lines.append(f"Answer Key: {item.correct_answer}")
        if item.solution_explanation:
            lines.append(f"Solution Explanation: {item.solution_explanation}")

        full_content = "\n".join(lines).strip()
        word_count = len(full_content.split())
        est_tokens = max(1, int(word_count * 1.33))

        chunk_id = f"chk_{item.id}"

        # Metadata payload for Qdrant filtering
        metadata = {
            "source_pdf": item.provenance.source_pdf,
            "source_page": item.provenance.source_page,
            "item_number": item.provenance.original_item_number,
            "subject": item.subject,
            "topic": item.topic,
            "bloom_taxonomy": item.bloom_taxonomy,
            "has_diagram": item.has_diagram,
            "num_options": len(item.options),
            "has_answer_key": bool(item.correct_answer),
            "quality_status": item.quality_status,
            "is_duplicate": item.is_duplicate,
            "content_hash": item.content_hash
        }

        return RetrievalChunk(
            chunk_id=chunk_id,
            chunk_type="question",
            content=full_content,
            token_count=est_tokens,
            char_count=len(full_content),
            source_pdf=item.provenance.source_pdf,
            source_page=item.provenance.source_page,
            item_id=item.id,
            provenance_ref=item.provenance.canonical_json_ref,
            subject=item.subject,
            topic=item.topic,
            bloom_taxonomy=item.bloom_taxonomy,
            has_diagram=item.has_diagram,
            diagram_image_paths=diagram_paths,
            diagram_descriptions=diagram_descs,
            math_latex=item.math_latex,
            options=item.options,
            correct_answer=item.correct_answer,
            quality_status=item.quality_status,
            is_duplicate=item.is_duplicate,
            duplicate_of_id=item.duplicate_of_id,
            metadata=metadata
        )
