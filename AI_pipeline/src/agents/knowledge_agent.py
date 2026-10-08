import json
import warnings
from typing import Dict, Any, List, Optional
from google import genai
from google.genai import types

from src.config import (
    GEMINI_API_KEY, GEMINI_FLASH_MODEL, AGENT_1_TEMPERATURE, MAX_AGENT_TEMPERATURE
)
from src.ingestion.vector_store import QdrantVectorStore
from src.agents.prompts.knowledge_agent import (
    KNOWLEDGE_AGENT_SYSTEM_PROMPT, get_knowledge_retrieval_user_prompt
)

warnings.filterwarnings("ignore")

class KnowledgeAgent:
    """
    Agent 1 — Knowledge / RAG Agent
    Retrieves and synthesizes cognitive, mathematical, and reasoning knowledge
    from the approved ExamIQ Qdrant knowledge base.
    Does NOT write final questions.
    """
    def __init__(self, vector_store: QdrantVectorStore, api_key: str = None, temperature: float = None):
        self.vector_store = vector_store
        key = api_key if api_key is not None else GEMINI_API_KEY
        if key and key != "your_gemini_api_key_here" and key != "mock":
            self.client = genai.Client(api_key=key)
        else:
            self.client = None

        # Strictly enforce temperature <= 0.3
        temp = temperature if temperature is not None else AGENT_1_TEMPERATURE
        self.temperature = min(float(temp), MAX_AGENT_TEMPERATURE)

    def retrieve_knowledge(
        self,
        section: str,
        topic: str,
        limit: int = 6,
        difficulty: str = "medium",
        cognitive_skill: str = "",
        construction_type: str = "",
        exclude_chunk_ids: Optional[List[str]] = None,
        exclude_concepts: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """
        Diversified RAG:
          section → difficulty → topic family → skill → construction
          → exclude recently used chunks/concepts
          → multi-query Qdrant across source PDFs
          → extract concepts/rules (never copy stems)
        """
        queries = self._build_diversified_queries(
            section=section,
            topic=topic,
            difficulty=difficulty,
            cognitive_skill=cognitive_skill,
            construction_type=construction_type,
            exclude_concepts=exclude_concepts or [],
        )

        try:
            if hasattr(self.vector_store, "search_diversified"):
                raw_hits = self.vector_store.search_diversified(
                    queries,
                    limit=limit,
                    per_source_cap=2,
                    exclude_chunk_ids=exclude_chunk_ids or [],
                    oversample=8,
                )
            else:
                raw_hits = self.vector_store.search_rrf(queries[0] if queries else f"{section} {topic}", limit=limit)
        except Exception as e:
            print(f"[Agent 1 Knowledge] Diversified search exception: {e}")
            try:
                raw_hits = self.vector_store.search_rrf(f"{section} {topic}", limit=limit)
            except Exception:
                raw_hits = []

        if not raw_hits:
            return self._build_empty_fallback(section, topic)

        source_chunk_ids = []
        source_pdfs = []
        for hit in raw_hits:
            payload = hit.get("payload", {}) or {}
            c_id = payload.get("chunk_id") or str(hit.get("id", ""))
            if c_id:
                source_chunk_ids.append(c_id)
            pdf = payload.get("source_pdf")
            if pdf:
                source_pdfs.append(str(pdf))

        if self.client:
            user_prompt = get_knowledge_retrieval_user_prompt(
                section, topic, raw_hits,
                difficulty=difficulty,
                cognitive_skill=cognitive_skill,
                construction_type=construction_type,
                exclude_concepts=exclude_concepts or [],
            )
            try:
                response = self.client.models.generate_content(
                    model=GEMINI_FLASH_MODEL,
                    contents=user_prompt,
                    config=types.GenerateContentConfig(
                        system_instruction=KNOWLEDGE_AGENT_SYSTEM_PROMPT,
                        temperature=self.temperature,
                        response_mime_type="application/json"
                    )
                )
                data = json.loads(response.text)
                data["source_chunk_ids"] = source_chunk_ids
                data["source_pdfs"] = sorted(set(source_pdfs))
                if "retrieval_confidence" not in data:
                    data["retrieval_confidence"] = "HIGH" if len(set(source_pdfs)) >= 2 else "MEDIUM"
                return data
            except Exception as e:
                print(f"[Agent 1 Knowledge] Error during LLM synthesis: {e}. Using deterministic extraction.")

        combined_text = " ".join([h.get("payload", {}).get("content", "")[:250] for h in raw_hits])
        return {
            "retrieved_context": combined_text or f"Cognitive reasoning principles for {section} - {topic}",
            "concepts": [c for c in [cognitive_skill, topic.split("|")[0].strip(), f"{section} original construction"] if c],
            "reasoning_patterns": [construction_type or "Original construction from extracted rules"],
            "construction_patterns": [construction_type] if construction_type else [f"Original {section} construction"],
            "diagram_opportunities": [],
            "source_chunk_ids": source_chunk_ids,
            "source_pdfs": sorted(set(source_pdfs)),
            "retrieval_confidence": "HIGH" if len(set(source_pdfs)) >= 2 else "MEDIUM",
        }

    def _build_diversified_queries(
        self,
        section: str,
        topic: str,
        difficulty: str,
        cognitive_skill: str,
        construction_type: str,
        exclude_concepts: List[str],
    ) -> List[str]:
        family = topic.split("|")[0].strip() if topic else section
        avoid = ", ".join(exclude_concepts[:6]) if exclude_concepts else "none"
        return [
            f"{section} {cognitive_skill} {difficulty} cognitive reasoning concept — not a worked exam stem",
            f"{construction_type} {family} mental ability rule or strategy",
            f"{section} {family} underlying principle diagram table constraint",
            f"cognitive mathematics {difficulty} {cognitive_skill} alternative source (avoid: {avoid})",
        ]

    def _build_empty_fallback(self, section: str, topic: str) -> Dict[str, Any]:
        return {
            "retrieved_context": f"No retrieved chunks found for {section} - {topic}.",
            "concepts": [topic],
            "reasoning_patterns": ["First-principles mathematical reasoning"],
            "construction_patterns": [f"Direct {section} problem construction"],
            "diagram_opportunities": [],
            "source_chunk_ids": [],
            "source_pdfs": [],
            "retrieval_confidence": "WEAK"
        }
