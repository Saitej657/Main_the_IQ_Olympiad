"""
One-time migration: copy The_IQ_Olympiad-RAG → the_iq_olympiad AI collections,
then drop The_IQ_Olympiad-RAG.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.config import (
    MONGODB_AI_PAPERS_COLLECTION,
    MONGODB_AI_QUESTIONS_COLLECTION,
    MONGODB_DB_NAME,
    MONGODB_URI,
)
from src.db.mongo import ensure_indexes, get_client

OLD_DB = "The_IQ_Olympiad-RAG"


def _copy_collection(src, dst) -> int:
    count = 0
    for doc in src.find({}):
        _id = doc.get("_id")
        if _id is not None:
            dst.replace_one({"_id": _id}, doc, upsert=True)
        else:
            dst.insert_one(doc)
        count += 1
    return count


def main() -> int:
    client = get_client(MONGODB_URI)
    client.admin.command("ping")

    old = client[OLD_DB]
    new = ensure_indexes(client[MONGODB_DB_NAME])

    old_names = set(old.list_collection_names())
    print(f"Source DB '{OLD_DB}' collections: {sorted(old_names)}")
    print(f"Target DB '{MONGODB_DB_NAME}'")

    papers_copied = 0
    questions_copied = 0
    if "papers" in old_names:
        papers_copied = _copy_collection(
            old["papers"], new[MONGODB_AI_PAPERS_COLLECTION]
        )
    if "questions" in old_names:
        questions_copied = _copy_collection(
            old["questions"], new[MONGODB_AI_QUESTIONS_COLLECTION]
        )

    print(f"Copied papers -> {MONGODB_AI_PAPERS_COLLECTION}: {papers_copied}")
    print(
        f"Copied questions -> {MONGODB_AI_QUESTIONS_COLLECTION}: {questions_copied}"
    )
    print(
        f"Product questions unchanged: {new['questions'].count_documents({})}"
    )

    if OLD_DB in client.list_database_names():
        client.drop_database(OLD_DB)
        print(f"Dropped database '{OLD_DB}'")
    else:
        print(f"Database '{OLD_DB}' already absent")

    print("Remaining DBs:", client.list_database_names())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
