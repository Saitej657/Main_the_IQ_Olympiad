from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field

class ExtractedDiagram(BaseModel):
    diagram_id: str
    bounding_box_norm: List[int] = Field(
        default_factory=list,
        description="[ymin, xmin, ymax, xmax] normalized on a 0-1000 scale"
    )
    cropped_image_path: Optional[str] = None
    associated_item_number: Optional[str] = None
    diagram_type: Optional[str] = "figure"  # geometry, chart, graph, grid, illustration
    visual_description: str = ""

class ExtractedTable(BaseModel):
    table_id: str
    headers: List[str] = Field(default_factory=list)
    rows: List[List[str]] = Field(default_factory=list)
    markdown: Optional[str] = None
    caption: Optional[str] = None

class ExtractedItem(BaseModel):
    item_number: Optional[str] = None
    section_or_subject: Optional[str] = None
    question_text: str = ""
    options: Optional[Dict[str, str]] = None
    correct_answer: Optional[str] = None
    solution_or_explanation: Optional[str] = None
    associated_diagram_ids: List[str] = Field(default_factory=list)
    math_latex: List[str] = Field(default_factory=list)

class CanonicalPage(BaseModel):
    page_number: int
    page_image_path: str
    page_type: str = "text"  # "table_of_contents", "text", "questions", "solutions", "mixed"
    raw_text: str = ""
    math_latex: List[str] = Field(default_factory=list)
    tables: List[ExtractedTable] = Field(default_factory=list)
    diagrams: List[ExtractedDiagram] = Field(default_factory=list)
    items: List[ExtractedItem] = Field(default_factory=list)

class ExtractionValidationReport(BaseModel):
    total_pages: int
    successful_pages: int
    failed_pages: List[int] = Field(default_factory=list)
    total_diagrams_extracted: int = 0
    total_tables_extracted: int = 0
    total_items_extracted: int = 0
    status: str = "PENDING"  # "VALIDATED", "WARNING", "FAILED"
    notes: List[str] = Field(default_factory=list)

class CanonicalPDFDocument(BaseModel):
    pdf_name: str
    total_pages: int
    extracted_at: str
    dpi: int = 200
    summary: Optional[str] = None
    pages: List[CanonicalPage] = Field(default_factory=list)
    validation_report: ExtractionValidationReport

# Retain legacy models for backwards-compatibility if needed
class PageAnalysis(BaseModel):
    page_number: int
    page_type: str
    extracted_text: str
    math_latex: Optional[str] = None
    figure_description: Optional[str] = None
    detected_labels: List[str] = Field(default_factory=list)
    has_diagram: bool = False
    diagram_image_path: Optional[str] = None

class DocumentChunk(BaseModel):
    chunk_id: str
    source_pdf: str
    page_number: int
    content: str
    math_latex: Optional[str] = None
    figure_desc: Optional[str] = None
    section: Optional[str] = "General"
    topic: Optional[str] = "General"
    has_diagram: bool = False
