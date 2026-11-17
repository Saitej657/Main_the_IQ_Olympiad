"""
FastAPI server for Exam IQ — paper listing, student exams, generation, scoring.

Run:
    uvicorn src.api.app:app --reload --host 0.0.0.0 --port 8000
"""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import List

from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from src.api.schemas import (
    ExportQuestion,
    GeneratePaperRequest,
    GeneratePaperResponse,
    GenerationJobResponse,
    HealthResponse,
    PaperExportResponse,
    PaperSummary,
    StudentExamPaper,
    SubmitAnswersRequest,
)
from src.api.security import require_engine_secret
from src.api.services import (
    ExamService,
    GenerationInProgress,
    to_paper_summary,
    to_student_exam,
)
from src.api.store import PaperStore
from src.config import DIAGRAMS_OUTPUT_DIR, OUTPUT_PAPERS_DIR
from src.schemas.question import EvaluationResult


store = PaperStore()
service = ExamService(store)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    from src.api.generation_jobs import ensure_jobs_dir, mark_stale_running_jobs
    from src.ingestion.vector_store import close_local_qdrant_clients

    DIAGRAMS_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT_PAPERS_DIR.mkdir(parents=True, exist_ok=True)
    ensure_jobs_dir()
    mark_stale_running_jobs()
    try:
        yield
    finally:
        # Release local Qdrant file lock for the next worker (data is kept intact).
        close_local_qdrant_clients()


app = FastAPI(
    title="Exam IQ API",
    version="1.0.0",
    description=(
        "RAG + 3-agent pipeline API for The IQ Olympiad. "
        "Student endpoints never expose answer keys; use /api/exams/* for the UI."
    ),
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount(
    "/static/diagrams",
    StaticFiles(directory=str(DIAGRAMS_OUTPUT_DIR)),
    name="diagrams",
)


# ---------------------------------------------------------------------------
# Health
# ---------------------------------------------------------------------------

@app.get("/", response_model=HealthResponse)
@app.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    questions_in_db = 0
    mongo_name = "the_iq_olympiad"
    try:
        from src.config import MONGODB_DB_DISPLAY_NAME, MONGODB_DB_NAME
        from src.db.question_repository import QuestionRepository

        mongo_name = f"{MONGODB_DB_NAME} ({MONGODB_DB_DISPLAY_NAME})"
        questions_in_db = QuestionRepository().count_questions()
    except Exception:
        pass

    return HealthResponse(
        status="online",
        service="Exam IQ API",
        papers_on_disk=store.count(),
        vector_store="Qdrant",
        mongodb=mongo_name,
        questions_in_db=questions_in_db,
    )


# ---------------------------------------------------------------------------
# Papers (catalog / admin)
# ---------------------------------------------------------------------------

@app.get("/api/papers", response_model=List[PaperSummary])
def list_papers(limit: int = Query(default=50, ge=1, le=200)) -> List[PaperSummary]:
    """List generated papers (newest first). Safe metadata only — no questions."""
    return [to_paper_summary(s) for s in store.list_summaries()[:limit]]


@app.get("/api/papers/{paper_id}", response_model=PaperSummary)
def get_paper_summary(paper_id: str) -> PaperSummary:
    paper = store.get(paper_id)
    if paper is None:
        raise HTTPException(status_code=404, detail=f"Paper '{paper_id}' not found.")
    return PaperSummary(
        paper_id=paper.paper_id,
        title=paper.title,
        target_audience=paper.target_audience,
        total_questions=paper.total_questions,
        total_marks=paper.total_marks,
        duration_minutes=paper.duration_minutes,
        marks_per_question=paper.marks_per_question,
        section_counts=paper.section_counts or {},
        validation_status=paper.validation_status,
        created_at=paper.created_at,
        has_pdf=store.has_pdf(paper.paper_id),
    )


@app.post(
    "/api/papers/generate",
    response_model=GenerationJobResponse,
    dependencies=[Depends(require_engine_secret)],
)
def generate_paper(req: GeneratePaperRequest) -> GenerationJobResponse:
    """
    Start Agent 1 + quality gates + Agent 2 in the background.
    Returns a job id immediately so callers can poll instead of holding
    an HTTP connection open for the full generation (often 30–60+ minutes).
    """
    return service.start_generate(req)


@app.get(
    "/api/papers/generate/jobs/{job_id}",
    response_model=GenerationJobResponse,
    dependencies=[Depends(require_engine_secret)],
)
def get_generation_job(job_id: str) -> GenerationJobResponse:
    """Poll async paper-generation job status."""
    job = service.get_generation_job(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail=f"Generation job '{job_id}' not found.")
    return job


@app.post(
    "/api/papers/generate/sync",
    response_model=GeneratePaperResponse,
    dependencies=[Depends(require_engine_secret)],
)
def generate_paper_sync(req: GeneratePaperRequest) -> GeneratePaperResponse:
    """Blocking generate (internal/debug only). Prefer async /api/papers/generate."""
    try:
        paper = service.generate(req)
    except GenerationInProgress as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Paper generation failed: {exc}") from exc

    return GeneratePaperResponse(
        paper_id=paper.paper_id,
        title=paper.title,
        total_questions=len(paper.questions),
        validation_status=paper.validation_status,
        student_exam_url=f"/api/exams/{paper.paper_id}",
    )


@app.get(
    "/api/papers/{paper_id}/export",
    response_model=PaperExportResponse,
    dependencies=[Depends(require_engine_secret)],
)
def export_paper(paper_id: str) -> PaperExportResponse:
    """
    Full paper with answer keys for NestJS import into the product question bank.
    Never call this from the browser.
    """
    paper = store.get(paper_id)
    if paper is None:
        raise HTTPException(status_code=404, detail=f"Paper '{paper_id}' not found.")

    export_questions: list[ExportQuestion] = []
    for q in paper.questions:
        diagram_url = None
        diagram_description = ""
        diagram_alt_text = ""
        if q.diagram is not None:
            diagram_description = q.diagram.description or ""
            diagram_alt_text = q.diagram.alt_text or ""
            if q.diagram.file_path:
                from pathlib import Path

                diagram_url = f"/static/diagrams/{Path(q.diagram.file_path).name}"

        export_questions.append(
            ExportQuestion(
                question_id=q.question_id,
                q_number=q.q_number,
                section=q.section,
                cognitive_skill=q.cognitive_skill or "",
                difficulty=q.difficulty,
                question=q.question,
                options=dict(q.options),
                correct_answer=q.correct_answer,
                verification=q.verification or "",
                topic=q.topic or "General Cognitive Reasoning",
                marks=q.marks,
                diagram_required=bool(q.diagram_required),
                diagram_url=diagram_url,
                diagram_description=diagram_description,
                diagram_alt_text=diagram_alt_text,
                generator_model=(q.generation.generator_model if q.generation else "") or "",
            )
        )

    return PaperExportResponse(
        paper_id=paper.paper_id,
        title=paper.title,
        target_audience=paper.target_audience,
        total_questions=paper.total_questions or len(paper.questions),
        total_marks=paper.total_marks,
        duration_minutes=paper.duration_minutes,
        marks_per_question=paper.marks_per_question,
        section_counts=paper.section_counts or {},
        validation_status=paper.validation_status,
        created_at=paper.created_at,
        questions=export_questions,
    )


# ---------------------------------------------------------------------------
# Student exam (safe for UI — no answers / verification)
# ---------------------------------------------------------------------------

@app.get("/api/exams/latest", response_model=StudentExamPaper)
def get_latest_exam() -> StudentExamPaper:
    """Return the newest paper in student-safe form (for quick UI wiring)."""
    summaries = store.list_summaries()
    if not summaries:
        raise HTTPException(
            status_code=404,
            detail="No papers available. Generate one via POST /api/papers/generate.",
        )
    return get_student_exam(summaries[0]["paper_id"])


@app.get("/api/exams/{paper_id}", response_model=StudentExamPaper)
def get_student_exam(paper_id: str) -> StudentExamPaper:
    """
    Student-facing exam: questions + options + diagram URLs.
    Correct answers and verification text are never included.
    """
    paper = store.get(paper_id)
    if paper is None:
        raise HTTPException(status_code=404, detail=f"Paper '{paper_id}' not found.")
    return to_student_exam(paper)


@app.post("/api/exams/submit", response_model=EvaluationResult)
def submit_exam(submission: SubmitAnswersRequest) -> EvaluationResult:
    """Score a student submission with Agent 3 (deterministic, no LLM)."""
    try:
        return service.evaluate(
            student_id=submission.student_id,
            paper_id=submission.paper_id,
            answers=submission.answers,
        )
    except KeyError:
        raise HTTPException(
            status_code=404,
            detail=f"Paper '{submission.paper_id}' not found.",
        ) from None
