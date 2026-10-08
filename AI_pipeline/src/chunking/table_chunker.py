from src.schemas.processed_corpus import ProcessedTable
from src.schemas.chunk import RetrievalChunk

class TableChunker:
    """
    Creates an atomic, self-contained RetrievalChunk from a ProcessedTable.
    Preserves full table structure with headers and rows.
    """

    @staticmethod
    def chunk_table(table: ProcessedTable) -> RetrievalChunk:
        lines = []
        lines.append(f"[Type: Structured Table | Source: {table.provenance.source_pdf}, Page {table.provenance.source_page}]")
        if table.caption:
            lines.append(f"Caption: {table.caption}")
        lines.append(table.markdown)

        full_content = "\n".join(lines).strip()
        word_count = len(full_content.split())
        est_tokens = max(1, int(word_count * 1.33))

        chunk_id = f"chk_tbl_{table.provenance.source_pdf.replace('.pdf', '')}_p{table.provenance.source_page:02d}_{table.table_id}"

        metadata = {
            "source_pdf": table.provenance.source_pdf,
            "source_page": table.provenance.source_page,
            "table_id": table.table_id,
            "headers": table.headers,
            "num_rows": len(table.rows),
            "num_cols": len(table.headers),
            "quality_status": table.quality_status
        }

        return RetrievalChunk(
            chunk_id=chunk_id,
            chunk_type="table",
            content=full_content,
            token_count=est_tokens,
            char_count=len(full_content),
            source_pdf=table.provenance.source_pdf,
            source_page=table.provenance.source_page,
            item_id=table.table_id,
            provenance_ref=table.provenance.canonical_json_ref,
            subject="General",
            topic="Tabular Data",
            bloom_taxonomy="Recall",
            has_diagram=False,
            diagram_image_paths=[],
            diagram_descriptions=[],
            math_latex=[],
            options={},
            correct_answer=None,
            quality_status=table.quality_status,
            is_duplicate=False,
            metadata=metadata
        )
