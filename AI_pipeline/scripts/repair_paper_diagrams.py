"""
Rematerialize every diagram in a generated paper under paper-scoped filenames,
then patch Nest product `questions.diagramUrl` so the live exam stops serving
overwritten THINK_001.png / ANALYSE_012.png collisions.

Usage:
  python scripts/repair_paper_diagrams.py                  # latest paper_*.json
  python scripts/repair_paper_diagrams.py --paper-id abc123
  python scripts/repair_paper_diagrams.py --all-recent 5
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.config import (  # noqa: E402
    MONGODB_DB_NAME,
    MONGODB_URI,
    OUTPUT_PAPERS_DIR,
)
from src.db.mongo import get_client  # noqa: E402
from src.diagrams.generator import DiagramGenerator  # noqa: E402
from src.diagrams.paths import scoped_question_id  # noqa: E402
from src.schemas.question import DiagramMetadata, ExamPaperSchema  # noqa: E402


def latest_paper_paths(n: int = 1) -> List[Path]:
    papers = sorted(
        Path(OUTPUT_PAPERS_DIR).glob("paper_*.json"),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    # Skip FAILED drafts
    papers = [p for p in papers if "_FAILED" not in p.name]
    return papers[:n]


def load_paper(path: Path) -> ExamPaperSchema:
    raw = json.loads(path.read_text(encoding="utf-8"))
    return ExamPaperSchema.model_validate(raw)


def rematerialize(paper: ExamPaperSchema) -> int:
    fixed = 0
    for q in paper.questions:
        scoped_id = scoped_question_id(
            paper.paper_id, q.section, q.q_number, existing_id=q.question_id
        )
        q.question_id = scoped_id
        if not q.diagram_required or q.diagram is None:
            continue
        try:
            refreshed = DiagramGenerator.generate_diagram(scoped_id, q.diagram)
            if refreshed and refreshed.file_path:
                q.diagram = refreshed
                fixed += 1
                print(f"  OK  {scoped_id} -> {Path(refreshed.file_path).name}")
            else:
                print(f"  SKIP {scoped_id} (renderer returned None)")
        except Exception as exc:
            print(f"  FAIL {scoped_id}: {exc}")
    return fixed


def persist_json(paper: ExamPaperSchema, path: Optional[Path] = None) -> Path:
    out = path or (Path(OUTPUT_PAPERS_DIR) / f"paper_{paper.paper_id}.json")
    out.write_text(paper.model_dump_json(indent=2, by_alias=True), encoding="utf-8")
    return out


def patch_ai_mongo(paper: ExamPaperSchema) -> None:
    try:
        from src.db.question_repository import QuestionRepository

        repo = QuestionRepository()
        # save_paper rematerializes again (idempotent) and upserts docs
        repo.save_paper(paper)
        print(f"  AI Mongo: upserted paper {paper.paper_id}")
    except Exception as exc:
        print(f"  AI Mongo notice: {exc}")


def patch_product_questions(paper: ExamPaperSchema) -> int:
    """Update Nest `questions` documents by externalId == question_id."""
    client = get_client()
    db = client[MONGODB_DB_NAME]
    col = db["questions"]
    updated = 0
    now = datetime.now(timezone.utc)

    for q in paper.questions:
        if not q.diagram or not q.diagram.file_path:
            continue
        file_name = Path(q.diagram.file_path).name
        diagram_url = f"/static/diagrams/{file_name}"
        alt = (q.diagram.alt_text or q.diagram.description or "").strip() or None
        # Only touch this paper's externalIds — never regex-match other papers.
        candidates = [
            q.question_id,
            f"{paper.paper_id}_{q.section}_{q.q_number:03d}",
        ]
        # Deduplicate while preserving order
        seen = set()
        unique_candidates = []
        for cid in candidates:
            if cid and cid not in seen:
                seen.add(cid)
                unique_candidates.append(cid)

        result = col.update_many(
            {"externalId": {"$in": unique_candidates}},
            {
                "$set": {
                    "diagramUrl": diagram_url,
                    "diagramAltText": alt,
                    "updatedAt": now,
                }
            },
        )
        if result.modified_count or result.matched_count:
            updated += result.modified_count
            print(
                f"  Nest Q{q.q_number:02d}: matched={result.matched_count} "
                f"modified={result.modified_count} -> {diagram_url}"
            )
    return updated


def repair_one(path: Path) -> None:
    print(f"\n=== Repairing {path.name} ===")
    paper = load_paper(path)
    print(f"paper_id={paper.paper_id} questions={len(paper.questions)}")
    fixed = rematerialize(paper)
    out = persist_json(paper, path if path.name == f"paper_{paper.paper_id}.json" else None)
    # Always also write canonical path
    if out.name != f"paper_{paper.paper_id}.json":
        persist_json(paper)
    print(f"Rematerialized {fixed} diagram(s); JSON -> {out}")
    patch_ai_mongo(paper)
    n = patch_product_questions(paper)
    print(f"Product questions diagramUrl updates: {n}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Repair overwritten exam diagrams")
    parser.add_argument("--paper-id", help="Specific paper_id to repair")
    parser.add_argument(
        "--all-recent",
        type=int,
        default=0,
        help="Repair N most recent paper JSON files",
    )
    args = parser.parse_args()

    paths: List[Path] = []
    if args.paper_id:
        candidate = Path(OUTPUT_PAPERS_DIR) / f"paper_{args.paper_id}.json"
        if not candidate.exists():
            print(f"Paper JSON not found: {candidate}", file=sys.stderr)
            return 1
        paths = [candidate]
    elif args.all_recent and args.all_recent > 0:
        paths = latest_paper_paths(args.all_recent)
    else:
        paths = latest_paper_paths(1)

    if not paths:
        print("No paper JSON files found.", file=sys.stderr)
        return 1

    print(f"Mongo URI db={MONGODB_DB_NAME}")
    for path in paths:
        repair_one(path)

    print(
        "\nDone. Restart Nest API if needed, hard-refresh the student exam, "
        "or re-Distribute the repaired paper from Super Admin."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
