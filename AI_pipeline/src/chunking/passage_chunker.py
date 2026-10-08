from src.schemas.processed_corpus import ProcessedItem
from src.schemas.chunk import RetrievalChunk

class PassageChunker:
    """
    Creates an atomic RetrievalChunk for reading passages, instructions, and standalone solution notes.
    """

    @staticmethod
    def chunk_item(item: ProcessedItem) -> RetrievalChunk:
        lines = []
        c_type = item.content_type.replace("_", " ").title()
        lines.append(f"[Type: {c_type} | Subject: {item.subject} | Topic: {item.topic}]")
        lines.append(f"Source: {item.provenance.source_pdf}, Page {item.provenance.source_page}")

        if item.question_text:
            lines.append(item.question_text)

        if item.solution_explanation:
            lines.append(f"Solution/Explanation: {item.solution_explanation}")

        if item.diagrams:
            for d in item.diagrams:
                if d.visual_description:
                    lines.append(f"[Diagram ({d.diagram_type}): {d.visual_description}]")

        full_content = "\n".join(lines).strip()
        word_count = len(full_content.split())
        est_tokens = max(1, int(word_count * 1.33))

        chunk_id = f"chk_{item.id}"

        metadata = {
            "source_pdf": item.provenance.source_pdf,
            "source_page": item.provenance.source_page,
            "item_number": item.provenance.original_item_number,
            "subject": item.subject,
            "topic": item.topic,
            "quality_status": item.quality_status,
            "is_duplicate": item.is_duplicate
        }

        return RetrievalChunk(
            chunk_id=chunk_id,
            chunk_type=item.content_type,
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
            diagram_image_paths=[d.file_path for d in item.diagrams],
            diagram_descriptions=[d.visual_description for d in item.diagrams if d.visual_description],
            math_latex=item.math_latex,
            options=item.options,
            correct_answer=item.correct_answer,
            quality_status=item.quality_status,
            is_duplicate=item.is_duplicate,
            duplicate_of_id=item.duplicate_of_id,
            metadata=metadata
        )
