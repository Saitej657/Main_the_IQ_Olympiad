import uuid
from typing import List
from langchain_text_splitters import RecursiveCharacterTextSplitter
from src.schemas.ingestion import PageAnalysis, DocumentChunk

class TextChunker:
    def __init__(self, chunk_size: int = 2000, chunk_overlap: int = 200):
        # 400-500 words is ~2000 characters
        self.splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            separators=["\n\n", "\n", ". ", "; ", " ", ""]
        )

    def chunk_page_analyses(self, pdf_name: str, pages: List[PageAnalysis]) -> List[DocumentChunk]:
        """
        Splits extracted page content into 400-500 word chunks while preserving metadata
        (LaTeX, diagram descriptions, page number, source PDF).
        """
        chunks = []

        for page in pages:
            # Combine text, math latex, and figure description into composite text for splitting
            combined_content_parts = [f"Source: {pdf_name}, Page: {page.page_number}"]
            if page.extracted_text:
                combined_content_parts.append(f"Content:\n{page.extracted_text}")
            if page.math_latex:
                combined_content_parts.append(f"Math LaTeX:\n{page.math_latex}")
            if page.figure_description:
                combined_content_parts.append(f"Figure Description:\n{page.figure_description}")

            full_page_str = "\n\n".join(combined_content_parts)
            raw_chunks = self.splitter.split_text(full_page_str)

            section_name = page.detected_labels[0] if page.detected_labels else "General"

            for raw_chunk in raw_chunks:
                chunk = DocumentChunk(
                    chunk_id=str(uuid.uuid4()),
                    source_pdf=pdf_name,
                    page_number=page.page_number,
                    content=raw_chunk,
                    math_latex=page.math_latex,
                    figure_desc=page.figure_description,
                    section=section_name,
                    topic=section_name,
                    has_diagram=page.has_diagram
                )
                chunks.append(chunk)

        return chunks
