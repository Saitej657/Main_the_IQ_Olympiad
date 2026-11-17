"""API helpers: student-safe transforms and generation/evaluation services."""

from __future__ import annotations

import os
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Optional

from src.api.generation_jobs import load_job, mark_stale_running_jobs, save_job
from src.api.schemas import (
    GeneratePaperRequest,
    GenerationJobResponse,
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
        self._vector_store = None
        self._generation_lock = threading.Lock()
        self._jobs_lock = threading.Lock()
        self._jobs: Dict[str, dict] = {}
        self._active_job_id: Optional[str] = None
        mark_stale_running_jobs()

    def _get_vector_store(self):
        """Reuse one local Qdrant client for this process (avoids lock conflicts)."""
        if self._vector_store is None:
            from src.ingestion.vector_store import QdrantVectorStore

            self._vector_store = QdrantVectorStore()
        return self._vector_store

    def _get_generator(self, deterministic: bool = False):
        from src.agents.agent1_setter import Agent1QuestionSetter
        from src.agents.agent2_paper import Agent2PaperGenerator

        # Rebuild setter when switching deterministic mode so api_key="" disables LLM
        api_key = "" if deterministic else None
        setter = Agent1QuestionSetter(
            vector_store=self._get_vector_store(),
            api_key=api_key,
        )
        return Agent2PaperGenerator(setter=setter)

    def _get_evaluator(self):
        if self._evaluator is None:
            from src.agents.agent3_evaluator import Agent3ResultsEvaluator

            self._evaluator = Agent3ResultsEvaluator()
        return self._evaluator

    def _now(self) -> datetime:
        return datetime.now(timezone.utc)

    def _parse_dt(self, value) -> Optional[datetime]:
        if value is None:
            return None
        if isinstance(value, datetime):
            return value
        if isinstance(value, str):
            try:
                return datetime.fromisoformat(value.replace("Z", "+00:00"))
            except ValueError:
                return None
        return None

    def _job_response(self, job: dict) -> GenerationJobResponse:
        return GenerationJobResponse(
            job_id=job["job_id"],
            status=job["status"],
            message=job.get("message") or "",
            paper_id=job.get("paper_id"),
            title=job.get("title"),
            total_questions=job.get("total_questions"),
            validation_status=job.get("validation_status"),
            student_exam_url=job.get("student_exam_url"),
            error=job.get("error"),
            created_at=self._parse_dt(job.get("created_at")),
            updated_at=self._parse_dt(job.get("updated_at")),
        )

    def _hydrate_request(self, raw) -> Optional[GeneratePaperRequest]:
        if raw is None:
            return None
        if isinstance(raw, GeneratePaperRequest):
            return raw
        if isinstance(raw, dict):
            return GeneratePaperRequest(**raw)
        return None

    def get_generation_job(self, job_id: str) -> Optional[GenerationJobResponse]:
        with self._jobs_lock:
            job = self._jobs.get(job_id)
            if job is not None:
                return self._job_response(job)

        disk = load_job(job_id)
        if disk is None:
            return None

        # Stale running job from a previous API process cannot finish.
        if disk.get("status") in {"queued", "running"} and disk.get("owner_pid") != os.getpid():
            disk["status"] = "failed"
            disk["message"] = (
                "Paper generation was interrupted because the AI engine restarted. "
                "Click Generate question paper again."
            )
            disk["error"] = disk["message"]
            disk["updated_at"] = self._now().isoformat().replace("+00:00", "Z")
            save_job(disk)

        with self._jobs_lock:
            # Keep request hydrated if present for potential resume (not used yet)
            disk["request"] = self._hydrate_request(disk.get("request"))
            self._jobs[job_id] = disk
        return self._job_response(disk)

    def start_generate(self, req: GeneratePaperRequest) -> GenerationJobResponse:
        """Start paper generation in a background thread; return immediately."""
        with self._jobs_lock:
            if self._active_job_id:
                active = self._jobs.get(self._active_job_id)
                if active and active["status"] in {"queued", "running"}:
                    return self._job_response(active)

            job_id = uuid.uuid4().hex
            now = self._now()
            job = {
                "job_id": job_id,
                "status": "queued",
                "message": "Paper generation queued",
                "paper_id": None,
                "title": req.title,
                "total_questions": None,
                "validation_status": None,
                "student_exam_url": None,
                "error": None,
                "created_at": now,
                "updated_at": now,
                "owner_pid": os.getpid(),
                "request": req,
            }
            self._jobs[job_id] = job
            self._active_job_id = job_id
            save_job(job)

        thread = threading.Thread(
            target=self._run_generate_job,
            args=(job_id,),
            name=f"paper-gen-{job_id[:8]}",
            daemon=True,
        )
        thread.start()
        return self._job_response(job)

    def _update_job(self, job_id: str, **fields) -> None:
        with self._jobs_lock:
            job = self._jobs.get(job_id)
            if not job:
                disk = load_job(job_id)
                if disk is None:
                    return
                disk["request"] = self._hydrate_request(disk.get("request"))
                self._jobs[job_id] = disk
                job = disk
            job.update(fields)
            job["updated_at"] = self._now()
            job["owner_pid"] = os.getpid()
            save_job(job)

    def _run_generate_job(self, job_id: str) -> None:
        with self._jobs_lock:
            job = self._jobs.get(job_id)
            if job is None:
                disk = load_job(job_id)
                if disk is not None:
                    disk["request"] = self._hydrate_request(disk.get("request"))
                    self._jobs[job_id] = disk
                    job = disk
            req: Optional[GeneratePaperRequest] = (
                self._hydrate_request(job.get("request")) if job else None
            )
        if req is None:
            self._update_job(
                job_id,
                status="failed",
                message="Generation job is missing its request payload.",
                error="Generation job is missing its request payload.",
            )
            return

        self._update_job(
            job_id,
            status="running",
            message="Generating question paper... this can take a while",
        )
        try:
            paper = self.generate(req)
            self._update_job(
                job_id,
                status="completed",
                message="Paper generated successfully",
                paper_id=paper.paper_id,
                title=paper.title,
                total_questions=len(paper.questions),
                validation_status=paper.validation_status,
                student_exam_url=f"/api/exams/{paper.paper_id}",
                error=None,
            )
        except GenerationInProgress as exc:
            self._update_job(
                job_id,
                status="failed",
                message=str(exc),
                error=str(exc),
            )
        except Exception as exc:
            self._update_job(
                job_id,
                status="failed",
                message="Paper generation failed",
                error=f"Paper generation failed: {exc}",
            )
        finally:
            with self._jobs_lock:
                if self._active_job_id == job_id:
                    self._active_job_id = None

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
