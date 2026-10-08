"""
Load the 2 newest generated papers as two demo paper sets in the_iq_olympiad:

- Paper Set 1: 50 questions (10 per section)
- Paper Set 2: 50 questions (10 per section)

Students see one set per exam attempt.
"""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Tuple

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from pymongo import ASCENDING

from src.config import (
    MONGODB_AI_PAPERS_COLLECTION,
    MONGODB_AI_QUESTIONS_COLLECTION,
    MONGODB_DB_NAME,
    MONGODB_URI,
    OUTPUT_PAPERS_DIR,
)
from src.db.mongo import ensure_indexes, get_client

DOMAIN_SET = {"THINK", "ANALYSE", "SOLVE", "DECIDE", "CREATE"}
EXPECTED_PER_SET = 50


def clip(value: str, max_len: int) -> str:
    text = (value or "").strip()
    if len(text) <= max_len:
        return text
    return text[: max_len - 1] + "…"


def map_difficulty(raw: str) -> str:
    key = (raw or "").lower()
    if key == "easy":
        return "EASY"
    if key == "hard":
        return "HARD"
    return "MEDIUM"


def map_domain(raw: str) -> str:
    key = (raw or "").upper()
    return key if key in DOMAIN_SET else "THINK"


def latest_papers(n: int = 2) -> List[Path]:
    papers = sorted(
        OUTPUT_PAPERS_DIR.glob("paper_*.json"),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    if len(papers) < n:
        raise SystemExit(f"Need at least {n} paper JSON files, found {len(papers)}")
    return papers[:n]


def resolve_diagram_fields(q: Dict[str, Any]) -> tuple[str | None, str | None]:
    """Build AI-engine relative diagram URL from paper JSON diagram metadata."""
    diagram = q.get("diagram") if isinstance(q.get("diagram"), dict) else {}
    file_path = diagram.get("file_path") or None
    raw_url = q.get("diagram_url") or None

    diagram_url: str | None = None
    if isinstance(raw_url, str) and raw_url.strip():
        diagram_url = raw_url.strip()
        if diagram_url.startswith("http://") or diagram_url.startswith("https://"):
            # Keep absolute; also accept already-relative /static/diagrams/...
            pass
        elif not diagram_url.startswith("/"):
            diagram_url = f"/static/diagrams/{Path(diagram_url).name}"
    elif file_path:
        path = Path(str(file_path))
        if path.exists():
            diagram_url = f"/static/diagrams/{path.name}"

    alt = (
        diagram.get("alt_text")
        or q.get("diagram_alt_text")
        or diagram.get("description")
        or q.get("diagram_description")
        or None
    )
    alt_text = clip(str(alt), 500) if alt else None
    return diagram_url, alt_text


def map_question(q: Dict[str, Any], paper_id: str, paper_set: int) -> Dict[str, Any]:
    options_raw = q.get("options") or {}
    options = []
    for opt_id in sorted(options_raw.keys()):
        options.append(
            {
                "id": clip(str(opt_id), 40),
                "text": clip(str(options_raw[opt_id] or ""), 1000) or "(empty)",
            }
        )

    correct = str(q.get("correct_answer") or "").strip().upper()
    if not any(o["id"] == correct for o in options):
        correct = options[0]["id"] if options else "A"

    raw_qid = str(q.get("question_id") or f"Q_{q.get('q_number')}")
    # Keep externalIds unique across both sets
    external_id = clip(f"S{paper_set}_{raw_qid}", 80)

    question_text = clip(str(q.get("question") or q.get("questionText") or ""), 5000)
    diagram_url, diagram_alt = resolve_diagram_fields(q)

    now = datetime.now(timezone.utc)
    return {
        "externalId": external_id,
        "paperSet": paper_set,
        "questionText": question_text,
        "questionType": "MCQ",
        "options": options,
        "correctOptionIds": [correct],
        "cognitiveDomain": map_domain(str(q.get("section") or "")),
        "difficulty": map_difficulty(str(q.get("difficulty") or "")),
        "marks": max(1, min(100, int(q.get("marks") or 2))),
        "explanation": clip(str(q.get("verification") or ""), 5000) or None,
        "diagramUrl": diagram_url,
        "diagramAltText": diagram_alt,
        "status": "APPROVED",
        "generation": {
            "source": "AI",
            "model": clip(str(q.get("generator_model") or "examiq-pipeline"), 120),
            "promptVersion": "paper-set-import-v1",
            "generatedAt": now,
        },
        "usageCount": 0,
        "createdAt": now,
        "updatedAt": now,
    }


def collect_sets(
    paper_paths: List[Path],
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """Oldest of the two newest = Set 1, newest = Set 2 (stable ordering by mtime)."""
    # paper_paths is newest-first; reverse so Set 1 is the earlier paper, Set 2 later
    ordered = list(reversed(paper_paths))
    product_docs: List[Dict[str, Any]] = []
    paper_payloads: List[Dict[str, Any]] = []

    for index, path in enumerate(ordered, start=1):
        paper = json.loads(path.read_text(encoding="utf-8"))
        paper_id = str(paper.get("paper_id") or path.stem)
        questions = paper.get("questions") or []
        if len(questions) != EXPECTED_PER_SET:
            raise SystemExit(
                f"{path.name}: expected {EXPECTED_PER_SET} questions, found {len(questions)}"
            )
        paper_payloads.append(paper)
        for q in questions:
            product_docs.append(map_question(q, paper_id, index))
        print(f"Paper Set {index}: {path.name} ({len(questions)} questions)")

    return product_docs, paper_payloads


def main() -> int:
    paper_paths = latest_papers(2)
    product_docs, paper_payloads = collect_sets(paper_paths)
    print(f"Total product questions to insert: {len(product_docs)}")

    client = get_client(MONGODB_URI)
    client.admin.command("ping")
    db = ensure_indexes(client[MONGODB_DB_NAME])

    db["question_versions"].delete_many({})
    deleted = db["questions"].delete_many({})
    print(f"Removed old product questions: {deleted.deleted_count}")

    db["questions"].insert_many(product_docs)
    db["questions"].create_index(
        [("externalId", ASCENDING)],
        unique=True,
        sparse=True,
        name="externalId_1",
    )
    db["questions"].create_index([("paperSet", ASCENDING)], name="paperSet_1")

    # AI staging
    ai_papers = db[MONGODB_AI_PAPERS_COLLECTION]
    ai_questions = db[MONGODB_AI_QUESTIONS_COLLECTION]
    ai_questions.delete_many({})
    for set_number, paper in enumerate(paper_payloads, start=1):
        paper_id = paper.get("paper_id")
        if not paper_id:
            continue
        paper_doc = dict(paper)
        paper_doc["paper_set"] = set_number
        paper_doc["updated_at"] = datetime.now(timezone.utc)
        ai_papers.replace_one({"paper_id": paper_id}, paper_doc, upsert=True)
        for q in paper.get("questions") or []:
            raw_qid = str(q.get("question_id") or "")
            stable_qid = (
                raw_qid
                if raw_qid.startswith(f"{paper_id}_")
                else f"{paper_id}_{raw_qid}"
            )
            qdoc = dict(q)
            qdoc["question_id"] = stable_qid
            qdoc["paper_id"] = paper_id
            qdoc["paper_set"] = set_number
            qdoc["updated_at"] = datetime.now(timezone.utc)
            ai_questions.replace_one({"question_id": stable_qid}, qdoc, upsert=True)

    for set_number in (1, 2):
        count = db["questions"].count_documents(
            {"status": "APPROVED", "paperSet": set_number}
        )
        print(f"Set {set_number} APPROVED: {count}")

    print(f"AI staging: papers={ai_papers.count_documents({})} questions={ai_questions.count_documents({})}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
