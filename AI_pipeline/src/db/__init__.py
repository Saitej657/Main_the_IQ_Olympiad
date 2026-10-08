"""MongoDB persistence for generated exam papers and questions."""

from src.db.mongo import get_client, get_db, ensure_indexes
from src.db.question_repository import QuestionRepository

__all__ = [
    "get_client",
    "get_db",
    "ensure_indexes",
    "QuestionRepository",
]
