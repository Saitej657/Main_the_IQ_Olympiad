from typing import Optional
from src.ingestion.vector_store import QdrantVectorStore
from src.schemas.question import CanonicalQuestion, QuestionSchema
from src.agents.pipeline_orchestrator import ExamIQPipelineOrchestrator

class Agent1QuestionSetter:
    """
    Backward-compatible wrapper for the 3-Agent ExamIQ Generation Pipeline.
    Delegates to ExamIQPipelineOrchestrator to ensure full quality-gate verification.
    """
    def __init__(self, vector_store: QdrantVectorStore, api_key: str = None):
        self.orchestrator = ExamIQPipelineOrchestrator(vector_store=vector_store, api_key=api_key)

    def generate_question(
        self,
        topic: str,
        section: str,
        q_number: int,
        difficulty: str = "medium",
        subject: str = "Cognitive Mathematics",
        grade: int = 10,
        max_retries: int = 3
    ) -> CanonicalQuestion:
        # Normalize section to Olympiad cognitive sections if old names were passed
        sec_map = {
            "logical reasoning": "THINK",
            "mathematics": "SOLVE",
            "applied mathematics": "ANALYSE",
            "science": "DECIDE"
        }
        clean_sec = sec_map.get(section.lower(), section.upper())
        if clean_sec not in {"THINK", "ANALYSE", "SOLVE", "DECIDE", "CREATE"}:
            clean_sec = "THINK"

        return self.orchestrator.generate_single_validated_question(
            section=clean_sec,
            topic=topic,
            q_number=q_number,
            difficulty=difficulty
        )
