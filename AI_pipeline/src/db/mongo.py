"""MongoDB connection helpers for the shared the_iq_olympiad database."""

from __future__ import annotations

from typing import Optional

from pymongo import ASCENDING, MongoClient
from pymongo.collection import Collection
from pymongo.database import Database

from src.config import (
    MONGODB_AI_PAPERS_COLLECTION,
    MONGODB_AI_QUESTIONS_COLLECTION,
    MONGODB_DB_DISPLAY_NAME,
    MONGODB_DB_NAME,
    MONGODB_URI,
)

_client: Optional[MongoClient] = None


def get_client(uri: Optional[str] = None) -> MongoClient:
    """Return a shared MongoClient (lazy singleton)."""
    global _client
    if _client is None:
        _client = MongoClient(uri or MONGODB_URI, serverSelectionTimeoutMS=5000)
    return _client


def get_db(db_name: Optional[str] = None) -> Database:
    """Return the project database (created on first write if missing)."""
    return get_client()[db_name or MONGODB_DB_NAME]


def ai_papers_collection(database: Database) -> Collection:
    return database[MONGODB_AI_PAPERS_COLLECTION]


def ai_questions_collection(database: Database) -> Collection:
    return database[MONGODB_AI_QUESTIONS_COLLECTION]


def ensure_indexes(db: Optional[Database] = None) -> Database:
    """Create indexes used by AI paper/question lookups. Safe to call repeatedly."""
    database = db if db is not None else get_db()

    papers = ai_papers_collection(database)
    papers.create_index([("paper_id", ASCENDING)], unique=True)
    papers.create_index([("created_at", ASCENDING)])

    questions = ai_questions_collection(database)
    questions.create_index([("question_id", ASCENDING)], unique=True)
    questions.create_index([("paper_id", ASCENDING)])
    questions.create_index([("section", ASCENDING)])
    questions.create_index([("fingerprint", ASCENDING)])

    # AI bootstrap marker (does not affect Nest product collections)
    database["ai_meta"].update_one(
        {"_id": "bootstrap"},
        {
            "$set": {
                "name": MONGODB_DB_NAME,
                "display_name": MONGODB_DB_DISPLAY_NAME,
                "description": (
                    "AI pipeline staging for generated exam papers and questions "
                    f"({MONGODB_AI_PAPERS_COLLECTION}, {MONGODB_AI_QUESTIONS_COLLECTION})"
                ),
            }
        },
        upsert=True,
    )
    return database


def close_client() -> None:
    global _client
    if _client is not None:
        _client.close()
        _client = None
