from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field

class ProvenanceInfo(BaseModel):
    source_pdf: str
    source_page: int
    original_item_number: Optional[str] = None
    canonical_json_ref: str
    diagram_image_refs: List[str] = Field(default_factory=list)
    extracted_at: Optional[str] = None
    processed_at: str
    pipeline_version: str = "2.0.0"

class CleanDiagramRef(BaseModel):
    diagram_id: str
    file_path: str  # relative to workspace root
    absolute_path: str
    file_exists: bool
    file_size_bytes: int = 0
    image_dimensions: Optional[List[int]] = None  # [width, height]
    bounding_box_norm: List[int] = Field(default_factory=list)
    diagram_type: str = "figure"
    visual_description: str = ""

class ProcessedItem(BaseModel):
    id: str  # e.g., "pdf6_p01_item01"
    content_type: str  # "multiple_choice_question", "descriptive_question", "reading_passage", "solution_only", "instruction"
    quality_status: str = "VALIDATED"  # "VALIDATED" or "REVIEW_REQUIRED"
    flagged_issues: List[str] = Field(default_factory=list)
    provenance: ProvenanceInfo
    
    # Content fields (strictly preserving source substance, no LLM paraphrasing)
    question_text: str = ""
    options: Dict[str, str] = Field(default_factory=dict)  # Normalized to "A", "B", "C", "D"
    correct_answer: Optional[str] = None
    solution_explanation: Optional[str] = None
    
    # Multimodal & Math fields
    has_diagram: bool = False
    diagrams: List[CleanDiagramRef] = Field(default_factory=list)
    math_latex: List[str] = Field(default_factory=list)
    
    # Classification & Metadata
    subject: str = "General"  # Mental Ability, Mathematics, Language / English, General
    topic: str = "General"
    bloom_taxonomy: str = "Procedural"  # Recall, Procedural, Visual_Spatial, Analytical_Reasoning
    
    # Deduplication
    is_duplicate: bool = False
    duplicate_of_id: Optional[str] = None
    content_hash: str = ""

class ProcessedTable(BaseModel):
    table_id: str
    provenance: ProvenanceInfo
    headers: List[str] = Field(default_factory=list)
    rows: List[List[str]] = Field(default_factory=list)
    markdown: str = ""
    caption: Optional[str] = None
    quality_status: str = "VALIDATED"
    flagged_issues: List[str] = Field(default_factory=list)

class ProcessedDocumentSummary(BaseModel):
    pdf_name: str
    total_pages: int
    total_items: int
    multiple_choice_count: int
    tables_count: int
    diagrams_count: int
    validated_count: int
    review_required_count: int
    duplicates_count: int

class ProcessedDocument(BaseModel):
    pdf_name: str
    total_pages: int
    summary: ProcessedDocumentSummary
    items: List[ProcessedItem] = Field(default_factory=list)
    tables: List[ProcessedTable] = Field(default_factory=list)

class ChecksumRecord(BaseModel):
    file_path: str
    file_type: str  # "canonical_json" or "diagram_image"
    sha256_pre: str
    sha256_post: str
    is_identical: bool

class ChecksumsManifest(BaseModel):
    verified_at: str
    total_canonical_files: int
    total_diagram_files: int
    all_checksums_matched: bool
    canonical_checksums: List[ChecksumRecord] = Field(default_factory=list)
    diagram_checksums_sample: List[ChecksumRecord] = Field(default_factory=list)
