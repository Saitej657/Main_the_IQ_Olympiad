import uuid
import hashlib
from datetime import datetime, timezone
from typing import List, Dict, Optional, Literal, Any
from pydantic import BaseModel, Field, computed_field

class Option(BaseModel):
    id: str  # "A", "B", "C", "D"
    text: str

class DiagramMetadata(BaseModel):
    type: str = "geometry"  # "geometry", "chart", "grid", "pattern"
    file_path: Optional[str] = None
    description: str = ""
    alt_text: str = ""
    labels: List[str] = Field(default_factory=list)
    spec: Optional[Dict[str, Any]] = None
    validated: bool = False

class GenerationMetadata(BaseModel):
    mode: Literal["RAG_GROUNDED", "HYBRID", "MODEL_KNOWLEDGE", "FALLBACK_DETERMINISTIC"] = "MODEL_KNOWLEDGE"
    retrieval_used: bool = False
    source_chunk_ids: List[str] = Field(default_factory=list)
    attempt: int = 1
    generator_model: str = "gemini-2.0-flash"
    validator_model: str = "gemini-2.0-flash"
    agent_temperatures: Dict[str, float] = Field(default_factory=dict)

class ValidationSummary(BaseModel):
    math: str = "PENDING"  # PASS | FAIL | UNSUPPORTED | PENDING
    answer_key_integrity: str = "PENDING"  # PASS | FAIL
    section_alignment: str = "PENDING"  # PASS | FAIL | REVIEW_REQUIRED
    cognitive_validation: str = "PENDING"  # PASS | FAIL | REVIEW_REQUIRED
    ambiguity: str = "PENDING"  # PASS | FAIL
    uniqueness: str = "PENDING"  # PASS | FAIL
    details: Dict[str, Any] = Field(default_factory=dict)

class CanonicalQuestion(BaseModel):
    """
    Canonical Question Object used throughout the entire pipeline:
    Agents 1-3, Quality Gates, Paper Assembly, JSON Export, and PDF Generator.
    """
    question_id: str
    section: Literal["THINK", "ANALYSE", "SOLVE", "DECIDE", "CREATE"]
    cognitive_skill: str = "Pattern Deduction"
    construction_type: str = "Invariant Reasoning"
    difficulty: Literal["easy", "medium", "hard"] = "medium"

    question: str
    options: Dict[str, str]  # Exactly 4 keys: "A", "B", "C", "D"
    correct_answer: Literal["A", "B", "C", "D"]
    verification: str

    generation: GenerationMetadata = Field(default_factory=GenerationMetadata)
    diagram_required: bool = False
    diagram: Optional[DiagramMetadata] = None
    validation: ValidationSummary = Field(default_factory=ValidationSummary)
    is_fallback: bool = False

    # Metadata & backward compatibility fields
    fingerprint: str = ""
    q_number: int = 1
    topic: str = "General Cognitive Reasoning"
    marks: int = 2
    grade: str = "7-12"
    subject: str = "Cognitive Mathematics"
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    @computed_field
    @property
    def text(self) -> str:
        return self.question

    @computed_field
    @property
    def questionText(self) -> str:
        return self.question

    @computed_field
    @property
    def explanation(self) -> str:
        return self.verification

    @computed_field
    @property
    def correctOption(self) -> str:
        return self.correct_answer

    @property
    def options_list(self) -> List[Option]:
        return [Option(id=k, text=v) for k, v in sorted(self.options.items())]

    def compute_fingerprint(self) -> str:
        norm_text = self.question.strip().lower()
        opts_str = "".join([f"{k}:{v.strip().lower()}" for k, v in sorted(self.options.items())])
        raw_str = f"{norm_text}|{opts_str}"
        return hashlib.sha256(raw_str.encode('utf-8')).hexdigest()

    model_config = {
        "populate_by_name": True,
        "json_encoders": {
            datetime: lambda v: v.isoformat()
        }
    }

# Backward compatibility alias
QuestionSchema = CanonicalQuestion

class ExamPaperSchema(BaseModel):
    paper_id: str = Field(default_factory=lambda: str(uuid.uuid4().hex[:24]))
    title: str = "THE IQ OLYMPIAD — Cognitive Mathematics Assessment"
    target_audience: str = "Classes 7–12"
    total_questions: int = 50
    total_marks: int = 100
    duration_minutes: int = 50
    marks_per_question: int = 2
    questions: List[CanonicalQuestion]
    answer_key: Dict[int, str] = Field(default_factory=dict)
    section_counts: Dict[str, int] = Field(default_factory=dict)
    validation_status: str = "PENDING"
    validation_report: Dict[str, Any] = Field(default_factory=dict)
    is_fallback: bool = False
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class StudentSubmission(BaseModel):
    student_id: str
    paper_id: str
    answers: Dict[int, str]  # q_number -> option letter (e.g. 1: "A", 2: "C")

class EvaluationResult(BaseModel):
    student_id: str
    paper_id: str
    total_questions: int
    correct_count: int
    total_marks: int
    score_percentage: float
    breakdown_by_section: Dict[str, Dict[str, int]]  # section -> {correct, total}
    details: List[dict]
    evaluated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
