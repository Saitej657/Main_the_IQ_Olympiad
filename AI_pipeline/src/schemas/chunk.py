from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field

class RetrievalChunk(BaseModel):
    """
    Self-contained, atomic retrieval unit for RAG.
    Guarantees no questions, tables, or passages are fragmented or truncated.
    """
    chunk_id: str
    chunk_type: str  # "question", "reading_passage", "table", "instruction", "solution_only"
    content: str  # Clean formatted search & embedding representation
    token_count: int  # Estimated tokens
    char_count: int
    
    # Provenance & Location
    source_pdf: str
    source_page: int
    item_id: Optional[str] = None
    provenance_ref: str
    
    # Classification & Reasoning
    subject: str = "General"  # Mental Ability, Mathematics, Language / English, General
    topic: str = "General"
    bloom_taxonomy: str = "Procedural"  # Recall, Procedural, Visual_Spatial, Analytical_Reasoning
    
    # Multimodal & Math Payloads
    has_diagram: bool = False
    diagram_image_paths: List[str] = Field(default_factory=list)
    diagram_descriptions: List[str] = Field(default_factory=list)
    math_latex: List[str] = Field(default_factory=list)
    
    # Question Structure (if chunk_type == "question")
    options: Dict[str, str] = Field(default_factory=dict)
    correct_answer: Optional[str] = None
    
    # Quality & Deduplication
    quality_status: str = "VALIDATED"  # "VALIDATED" or "REVIEW_REQUIRED"
    is_duplicate: bool = False
    duplicate_of_id: Optional[str] = None
    
    # Extra payload dictionary for vector store indexing
    metadata: Dict[str, Any] = Field(default_factory=dict)

class ChunkedDocumentSummary(BaseModel):
    pdf_name: str
    total_chunks: int
    question_chunks: int
    table_chunks: int
    passage_chunks: int
    other_chunks: int
    diagram_chunks: int
    avg_tokens: float

class ChunkedCorpusSummary(BaseModel):
    generated_at: str
    pipeline_version: str = "2.0.0"
    total_documents: int
    total_chunks: int
    total_question_chunks: int
    total_table_chunks: int
    total_passage_chunks: int
    total_other_chunks: int
    total_diagram_chunks: int
    avg_tokens_per_chunk: float
    subject_breakdown: Dict[str, int] = Field(default_factory=dict)
    quality_breakdown: Dict[str, int] = Field(default_factory=dict)
    documents_summary: List[ChunkedDocumentSummary] = Field(default_factory=list)
