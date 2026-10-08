"""Disk + MongoDB exam paper store.

JSON/PDF artifacts remain under output_papers/; generated papers and questions
are also persisted to MongoDB the_iq_olympiad (ai_papers / ai_questions).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List, Optional

from src.config import OUTPUT_PAPERS_DIR
from src.schemas.question import ExamPaperSchema


class PaperStore:
    """Load / save ExamPaperSchema JSON files, mirror to MongoDB, keep a cache."""

    def __init__(self, root: Path | None = None, use_mongo: bool = True):
        self.root = Path(root) if root else Path(OUTPUT_PAPERS_DIR)
        self.root.mkdir(parents=True, exist_ok=True)
        self._cache: Dict[str, ExamPaperSchema] = {}
        self._mongo = None
        if use_mongo:
            try:
                from src.db.question_repository import QuestionRepository

                self._mongo = QuestionRepository()
            except Exception as exc:
                print(f"[PaperStore] MongoDB unavailable — disk-only mode: {exc}")

    def _json_path(self, paper_id: str) -> Path:
        return self.root / f"paper_{paper_id}.json"

    def _pdf_path(self, paper_id: str) -> Path:
        return self.root / f"paper_{paper_id}.pdf"

    def save(self, paper: ExamPaperSchema) -> Path:
        path = self._json_path(paper.paper_id)
        path.write_text(paper.model_dump_json(indent=2, by_alias=True), encoding="utf-8")
        self._cache[paper.paper_id] = paper

        if self._mongo is not None:
            try:
                self._mongo.save_paper(paper)
                print(
                    f"[PaperStore] Saved paper {paper.paper_id} "
                    f"({len(paper.questions)} questions) to MongoDB"
                )
            except Exception as exc:
                print(f"[PaperStore] MongoDB save failed (JSON still written): {exc}")

        return path

    def get(self, paper_id: str) -> Optional[ExamPaperSchema]:
        if paper_id in self._cache:
            return self._cache[paper_id]

        path = self._json_path(paper_id)
        if path.exists():
            raw = json.loads(path.read_text(encoding="utf-8"))
            paper = ExamPaperSchema.model_validate(raw)
            self._cache[paper_id] = paper
            return paper

        if self._mongo is not None:
            try:
                paper = self._mongo.get_paper(paper_id)
                if paper is not None:
                    self._cache[paper_id] = paper
                    return paper
            except Exception:
                pass

        return None

    def has_pdf(self, paper_id: str) -> bool:
        return self._pdf_path(paper_id).exists()

    def list_summaries(self) -> List[dict]:
        summaries: List[dict] = []
        seen: set[str] = set()

        for path in sorted(self.root.glob("paper_*.json"), key=lambda p: p.stat().st_mtime, reverse=True):
            # Skip nested set folders; only top-level paper_*.json
            if path.parent != self.root:
                continue
            try:
                raw = json.loads(path.read_text(encoding="utf-8"))
                paper_id = raw.get("paper_id") or path.stem.replace("paper_", "", 1)
                seen.add(paper_id)
                summaries.append(
                    {
                        "paper_id": paper_id,
                        "title": raw.get("title") or "",
                        "target_audience": raw.get("target_audience") or "Classes 7–12",
                        "total_questions": raw.get("total_questions")
                        or len(raw.get("questions") or []),
                        "total_marks": raw.get("total_marks") or 0,
                        "duration_minutes": raw.get("duration_minutes") or 50,
                        "marks_per_question": raw.get("marks_per_question") or 2,
                        "section_counts": raw.get("section_counts") or {},
                        "validation_status": raw.get("validation_status") or "PENDING",
                        "created_at": raw.get("created_at"),
                        "has_pdf": self.has_pdf(paper_id),
                    }
                )
            except Exception:
                continue

        # Include papers that exist only in MongoDB
        if self._mongo is not None:
            try:
                for row in self._mongo.list_paper_summaries():
                    pid = row.get("paper_id")
                    if not pid or pid in seen:
                        continue
                    summaries.append(
                        {
                            "paper_id": pid,
                            "title": row.get("title") or "",
                            "target_audience": row.get("target_audience") or "Classes 7–12",
                            "total_questions": row.get("total_questions") or 0,
                            "total_marks": row.get("total_marks") or 0,
                            "duration_minutes": row.get("duration_minutes") or 50,
                            "marks_per_question": row.get("marks_per_question") or 2,
                            "section_counts": row.get("section_counts") or {},
                            "validation_status": row.get("validation_status") or "PENDING",
                            "created_at": row.get("created_at"),
                            "has_pdf": self.has_pdf(pid),
                        }
                    )
            except Exception:
                pass

        return summaries

    def count(self) -> int:
        disk = len(list(self.root.glob("paper_*.json")))
        if self._mongo is None:
            return disk
        try:
            return max(disk, self._mongo.count_papers())
        except Exception:
            return disk
