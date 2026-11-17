"""Persist and load generated exam papers / questions in MongoDB."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from pymongo.database import Database

from src.db.mongo import (
    ai_papers_collection,
    ai_questions_collection,
    ensure_indexes,
    get_db,
)
from src.schemas.question import CanonicalQuestion, ExamPaperSchema


def _serialize(obj: Any) -> Any:
    """Convert Pydantic models to Mongo-safe dicts (string keys only)."""
    if hasattr(obj, "model_dump"):
        data = obj.model_dump(mode="python", by_alias=True)
        return _stringify_keys(data)
    return _stringify_keys(obj)


def _stringify_keys(value: Any) -> Any:
    """Recursively ensure all dict keys are strings (BSON requirement)."""
    if isinstance(value, dict):
        return {str(k): _stringify_keys(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_stringify_keys(v) for v in value]
    return value


class QuestionRepository:
    """Store generated papers and individual questions in MongoDB."""

    def __init__(self, db: Optional[Database] = None):
        self.db = ensure_indexes(db) if db is None else db
        # Staging collections inside the_iq_olympiad (not Nest product `questions`)
        self.papers = ai_papers_collection(self.db)
        self.questions = ai_questions_collection(self.db)

    def save_paper(self, paper: ExamPaperSchema) -> str:
        """
        Upsert a full exam paper and each of its questions.
        Returns the paper_id.
        """
        paper_doc = _serialize(paper)
        paper_doc["paper_id"] = paper.paper_id
        paper_doc["updated_at"] = datetime.now(timezone.utc)

        self.papers.update_one(
            {"paper_id": paper.paper_id},
            {"$set": paper_doc},
            upsert=True,
        )

        from src.diagrams.generator import DiagramGenerator
        from src.diagrams.paths import scoped_question_id

        for q in paper.questions:
            # Guarantee unique question_id across papers (avoid THINK_001 collisions)
            scoped_id = scoped_question_id(
                paper.paper_id, q.section, q.q_number, existing_id=q.question_id
            )
            q.question_id = scoped_id
            # Rematerialize diagram under the scoped filename so PNGs never collide.
            if q.diagram_required and q.diagram is not None:
                try:
                    refreshed = DiagramGenerator.generate_diagram(scoped_id, q.diagram)
                    if refreshed and refreshed.file_path:
                        q.diagram = refreshed
                except Exception as exc:
                    print(
                        f"[QuestionRepository] Diagram rematerialize failed for "
                        f"{scoped_id}: {exc}"
                    )
            self.save_question(q, paper_id=paper.paper_id)

        return paper.paper_id

    def save_question(
        self,
        question: CanonicalQuestion,
        paper_id: Optional[str] = None,
    ) -> str:
        """Upsert a single generated question (optionally linked to a paper)."""
        doc = _serialize(question)
        doc["question_id"] = question.question_id
        if paper_id:
            doc["paper_id"] = paper_id
        doc["updated_at"] = datetime.now(timezone.utc)

        self.questions.update_one(
            {"question_id": question.question_id},
            {"$set": doc},
            upsert=True,
        )
        return question.question_id

    def get_paper(self, paper_id: str) -> Optional[ExamPaperSchema]:
        raw = self.papers.find_one({"paper_id": paper_id}, {"_id": 0})
        if not raw:
            return None
        return ExamPaperSchema.model_validate(raw)

    def get_question(self, question_id: str) -> Optional[CanonicalQuestion]:
        raw = self.questions.find_one({"question_id": question_id}, {"_id": 0})
        if not raw:
            return None
        return CanonicalQuestion.model_validate(raw)

    def list_questions_for_paper(self, paper_id: str) -> List[CanonicalQuestion]:
        cursor = self.questions.find({"paper_id": paper_id}, {"_id": 0}).sort("q_number", 1)
        return [CanonicalQuestion.model_validate(doc) for doc in cursor]

    def list_paper_summaries(self, limit: int = 50) -> List[Dict[str, Any]]:
        cursor = (
            self.papers.find(
                {},
                {
                    "_id": 0,
                    "paper_id": 1,
                    "title": 1,
                    "target_audience": 1,
                    "total_questions": 1,
                    "total_marks": 1,
                    "duration_minutes": 1,
                    "marks_per_question": 1,
                    "section_counts": 1,
                    "validation_status": 1,
                    "created_at": 1,
                },
            )
            .sort("created_at", -1)
            .limit(limit)
        )
        return list(cursor)

    def count_papers(self) -> int:
        return self.papers.count_documents({})

    def count_questions(self) -> int:
        return self.questions.count_documents({})
