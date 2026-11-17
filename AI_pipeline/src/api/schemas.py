"""Student-facing and API request/response models (answers stripped for exams)."""

from datetime import datetime
from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, Field


class GeneratePaperRequest(BaseModel):
    title: str = "THE IQ OLYMPIAD — Cognitive Mathematics Assessment"
    total_questions: int = Field(default=50, ge=5, le=50)
    grade: int = Field(default=10, ge=7, le=12)
    subject: str = "Cognitive Mathematics"
    deterministic: bool = False


class StudentDiagram(BaseModel):
    type: str = "geometry"
    url: Optional[str] = None
    description: str = ""
    alt_text: str = ""
    labels: List[str] = Field(default_factory=list)


class StudentQuestion(BaseModel):
    """Question payload safe for the student UI — no answer key or verification."""

    question_id: str
    q_number: int
    section: Literal["THINK", "ANALYSE", "SOLVE", "DECIDE", "CREATE"]
    cognitive_skill: str = ""
    difficulty: Literal["easy", "medium", "hard"] = "medium"
    question: str
    options: Dict[str, str]
    diagram_required: bool = False
    diagram: Optional[StudentDiagram] = None
    topic: str = "General Cognitive Reasoning"
    marks: int = 2


class PaperSummary(BaseModel):
    paper_id: str
    title: str
    target_audience: str = "Classes 7–12"
    total_questions: int
    total_marks: int
    duration_minutes: int
    marks_per_question: int = 2
    section_counts: Dict[str, int] = Field(default_factory=dict)
    validation_status: str = "PENDING"
    created_at: Optional[datetime] = None
    has_pdf: bool = False


class StudentExamPaper(BaseModel):
    """Full exam for the student UI — questions without correct answers."""

    paper_id: str
    title: str
    target_audience: str = "Classes 7–12"
    total_questions: int
    total_marks: int
    duration_minutes: int
    marks_per_question: int = 2
    section_counts: Dict[str, int] = Field(default_factory=dict)
    questions: List[StudentQuestion]
    created_at: Optional[datetime] = None


class SubmitAnswersRequest(BaseModel):
    student_id: str
    paper_id: str
    answers: Dict[str, str] = Field(
        ...,
        description='Map of question number to option letter, e.g. {"1": "A", "2": "C"}',
    )


class HealthResponse(BaseModel):
    status: str
    service: str
    papers_on_disk: int
    vector_store: str = "Qdrant"
    mongodb: str = "the_iq_olympiad"
    questions_in_db: int = 0


class GeneratePaperResponse(BaseModel):
    paper_id: str
    title: str
    total_questions: int
    validation_status: str
    student_exam_url: str
    message: str = "Paper generated successfully"


class GenerationJobResponse(BaseModel):
    """Async paper-generation job status (browser-safe short polls)."""

    job_id: str
    status: Literal["queued", "running", "completed", "failed"]
    message: str = ""
    paper_id: Optional[str] = None
    title: Optional[str] = None
    total_questions: Optional[int] = None
    validation_status: Optional[str] = None
    student_exam_url: Optional[str] = None
    error: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


class ExportQuestion(BaseModel):
    """Full question for NestJS import — includes answer key (internal only)."""

    question_id: str
    q_number: int
    section: Literal["THINK", "ANALYSE", "SOLVE", "DECIDE", "CREATE"]
    cognitive_skill: str = ""
    difficulty: Literal["easy", "medium", "hard"] = "medium"
    question: str
    options: Dict[str, str]
    correct_answer: Literal["A", "B", "C", "D"]
    verification: str = ""
    topic: str = "General Cognitive Reasoning"
    marks: int = 2
    diagram_required: bool = False
    diagram_url: Optional[str] = None
    diagram_description: str = ""
    diagram_alt_text: str = ""
    generator_model: str = ""


class PaperExportResponse(BaseModel):
    """Full paper payload for NestJS import (never expose to browsers)."""

    paper_id: str
    title: str
    target_audience: str = "Classes 7–12"
    total_questions: int
    total_marks: int
    duration_minutes: int
    marks_per_question: int = 2
    section_counts: Dict[str, int] = Field(default_factory=dict)
    validation_status: str = "PENDING"
    created_at: Optional[datetime] = None
    questions: List[ExportQuestion]


class ErrorDetail(BaseModel):
    detail: str
    extras: Dict[str, Any] = Field(default_factory=dict)
