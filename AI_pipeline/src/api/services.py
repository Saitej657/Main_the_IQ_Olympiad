"""API helpers: student-safe transforms and generation/evaluation services."""

from __future__ import annotations

import threading
from pathlib import Path
from typing import Dict, Optional

from src.api.schemas import (
    GeneratePaperRequest,
    PaperSummary,
    StudentDiagram,
    StudentExamPaper,
    StudentQuestion,
)
from src.api.store import PaperStore
from src.config import DIAGRAMS_OUTPUT_DIR
from src.schemas.question import ExamPaperSchema, EvaluationResult, StudentSubmission


def _diagram_url(file_path: Optional[str]) -> Optional[str]:
    if not file_path:
        return None
    name = Path(file_path).name
    if not name:
        return None
    # Prefer serving via static mount when file lives under diagrams/
    diagrams = Path(DIAGRAMS_OUTPUT_DIR).resolve()
    try:
        resolved = Path(file_path).resolve()
        if diagrams in resolved.parents or resolved.parent == diagrams:
            return f"/static/diagrams/{name}"
    except OSError:
        pass
    # Fallback: still expose filename if it looks like a diagram asset
    if name.lower().endswith((".png", ".jpg", ".jpeg", ".svg", ".webp")):
        return f"/static/diagrams/{name}"
    return None


def to_student_question(q) -> StudentQuestion:
    diagram = None
    if q.diagram is not None:
        diagram = StudentDiagram(
            type=q.diagram.type or "geometry",
            url=_diagram_url(q.diagram.file_path),
            description=q.diagram.description or "",
            alt_text=q.diagram.alt_text or "",
            labels=list(q.diagram.labels or []),
        )
    return StudentQuestion(
        question_id=q.question_id,
        q_number=q.q_number,
        section=q.section,
        cognitive_skill=q.cognitive_skill,
        difficulty=q.difficulty,
        question=q.question,
        options=dict(q.options),
        diagram_required=bool(q.diagram_required),
        diagram=diagram,
        topic=q.topic,
        marks=q.marks,
    )


def to_student_exam(paper: ExamPaperSchema) -> StudentExamPaper:
    section_counts = paper.section_counts or {}
    if not section_counts:
        for q in paper.questions:
            section_counts[q.section] = section_counts.get(q.section, 0) + 1

    questions = sorted(
        (to_student_question(q) for q in paper.questions),
        key=lambda x: x.q_number,
    )
    return StudentExamPaper(
        paper_id=paper.paper_id,
        title=paper.title,
        target_audience=paper.target_audience,
        total_questions=paper.total_questions,
        total_marks=paper.total_marks,
        duration_minutes=paper.duration_minutes,
        marks_per_question=paper.marks_per_question,
        section_counts=section_counts,
        questions=questions,
        created_at=paper.created_at,
    )


def to_paper_summary(data: dict) -> PaperSummary:
    return PaperSummary(**data)


class GenerationInProgress(Exception):
    """Raised when a paper is already being generated in this process."""


class ExamService:
    """Thin facade over Agent 1/2/3 with lazy construction."""

    def __init__(self, store: PaperStore):
        self.store = store
        self._paper_generator = None
        self._evaluator = None
        self._generation_lock = threading.Lock()

    def _get_generator(self, deterministic: bool = False):
        from src.ingestion.vector_store import QdrantVectorStore
        from src.agents.agent1_setter import Agent1QuestionSetter
        from src.agents.agent2_paper import Agent2PaperGenerator

        # Rebuild setter when switching deterministic mode so api_key="" disables LLM
        api_key = "" if deterministic else None
        vector_store = QdrantVectorStore()
        setter = Agent1QuestionSetter(vector_store=vector_store, api_key=api_key)
        return Agent2PaperGenerator(setter=setter)

    def _get_evaluator(self):
        if self._evaluator is None:
            from src.agents.agent3_evaluator import Agent3ResultsEvaluator

            self._evaluator = Agent3ResultsEvaluator()
        return self._evaluator

    def generate(self, req: GeneratePaperRequest) -> ExamPaperSchema:
        acquired = self._generation_lock.acquire(blocking=False)
        if not acquired:
            raise GenerationInProgress(
                "A question paper is already being generated. "
                "Wait until it finishes, then click Generate question paper again."
            )
        try:
            generator = self._get_generator(deterministic=req.deterministic)
            paper = generator.generate_paper(
                paper_title=req.title,
                total_questions=req.total_questions,
                grade=req.grade,
                subject=req.subject,
            )
            self.store.save(paper)
            return paper
        finally:
            self._generation_lock.release()

    def evaluate(self, student_id: str, paper_id: str, answers: Dict[str, str]) -> EvaluationResult:
        paper = self.store.get(paper_id)
        if paper is None:
            raise KeyError(paper_id)

        # Normalize keys to int q_numbers expected by Agent 3
        normalized: Dict[int, str] = {}
        for k, v in answers.items():
            try:
                qn = int(k)
            except (TypeError, ValueError):
                continue
            letter = (v or "").strip().upper()
            if letter in {"A", "B", "C", "D"}:
                normalized[qn] = letter

        submission = StudentSubmission(
            student_id=student_id,
            paper_id=paper_id,
            answers=normalized,
        )
        return self._get_evaluator().evaluate(paper, submission)
