"""Initialize shared MongoDB database 'the_iq_olympiad' AI staging collections."""

from __future__ import annotations

import sys
from pathlib import Path

# Allow running as `python scripts/init_mongodb.py` from repo root
ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.config import (
    MONGODB_AI_PAPERS_COLLECTION,
    MONGODB_AI_QUESTIONS_COLLECTION,
    MONGODB_DB_DISPLAY_NAME,
    MONGODB_DB_NAME,
    MONGODB_URI,
)
from src.db.mongo import ensure_indexes, get_client, get_db


def main() -> int:
    print(f"Connecting to MongoDB at {MONGODB_URI} ...")
    client = get_client()
    client.admin.command("ping")
    print("Ping OK")

    db = ensure_indexes(get_db())
    print(f"Database ready: '{db.name}' (display: '{MONGODB_DB_DISPLAY_NAME}')")
    print(f"  collections: {sorted(db.list_collection_names())}")
    print(
        f"  {MONGODB_AI_PAPERS_COLLECTION}:    "
        f"{db[MONGODB_AI_PAPERS_COLLECTION].count_documents({})}"
    )
    print(
        f"  {MONGODB_AI_QUESTIONS_COLLECTION}: "
        f"{db[MONGODB_AI_QUESTIONS_COLLECTION].count_documents({})}"
    )
    print(f"  product questions: {db['questions'].count_documents({})}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
