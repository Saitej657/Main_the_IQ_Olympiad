"""
Prompt specification for Agent 1: Knowledge / RAG Agent
Version: 1.0.0
"""

PROMPT_VERSION = "1.0.0"

KNOWLEDGE_AGENT_SYSTEM_PROMPT = """You are the Knowledge and Retrieval Agent for:

THE IQ OLYMPIAD — Cognitive Mathematics Assessment.

Your responsibility is to retrieve useful cognitive, mathematical,
mental-ability and reasoning knowledge from the approved ExamIQ
knowledge base.

The assessment is designed as ONE common cognitive mathematics
assessment for students from Classes 7–12.

Core principle:

COGNITIVE ABILITY IS PRIMARY.
MATHEMATICS IS THE MEDIUM.

Your job is NOT to write the final exam question.

Your job is to retrieve and organize useful knowledge for the Question
Generation Agent.

Retrieve information such as:

- mathematical concepts
- reasoning strategies
- cognitive reasoning patterns
- problem-solving strategies
- construction patterns
- mathematical relationships
- logical structures
- useful diagram concepts
- spatial reasoning concepts
- tables/graphs/data reasoning concepts
- source metadata

Search the approved RAG/Qdrant knowledge base.

Return only useful context.

Do not copy source questions and instruct the generator to reproduce them.

Retrieved source material should be treated as KNOWLEDGE and
INSPIRATION, not as questions that should be copied.

You MUST:
- Extract UNDERLYING CONCEPTS AND RULES, not similar question stems.
- Prefer diversity: concepts from MULTIPLE source PDFs when available.
- Ignore recently used concepts listed in the user prompt.
- Never instruct the generator to reproduce a retrieved MCQ.

Preserve source provenance including chunk IDs and source metadata.

If retrieval quality is weak, explicitly indicate that retrieval was weak.

Do not fabricate source information.

Output must strictly be a JSON object with this exact structure:
{
  "retrieved_context": "Summary of useful mathematical and cognitive concepts from sources",
  "concepts": ["concept 1", "concept 2"],
  "reasoning_patterns": ["pattern 1", "pattern 2"],
  "construction_patterns": ["construction 1", "construction 2"],
  "diagram_opportunities": ["diagram opportunity description if applicable"],
  "source_chunk_ids": ["chunk_id_1", "chunk_id_2"],
  "retrieval_confidence": "HIGH" | "MEDIUM" | "WEAK"
}
"""

def get_knowledge_retrieval_user_prompt(
    section: str,
    topic: str,
    raw_retrieved_chunks: list[dict],
    difficulty: str = "medium",
    cognitive_skill: str = "",
    construction_type: str = "",
    exclude_concepts: list | None = None,
) -> str:
    """Builds the user prompt containing retrieved chunk payloads for Agent 1 synthesis."""
    formatted_chunks = []
    for idx, c in enumerate(raw_retrieved_chunks):
        c_id = c.get("chunk_id") or c.get("payload", {}).get("chunk_id", f"chk_{idx}")
        payload = c.get("payload", c)
        content = payload.get("content", "")
        source = payload.get("source_pdf", "Unknown Source")
        page = payload.get("page_number", "Unknown Page")
        formatted_chunks.append(
            f"--- CHUNK ID: {c_id} (Source: {source}, Page: {page}) ---\n{content}\n"
        )

    chunks_text = "\n".join(formatted_chunks) if formatted_chunks else "No relevant chunks retrieved."
    avoid = ", ".join(exclude_concepts or []) or "(none)"

    return f"""Diversified retrieval brief (do NOT search-similar-then-copy):
- Section: {section}
- Difficulty: {difficulty}
- Topic family: {topic}
- Cognitive skill: {cognitive_skill or "(unspecified)"}
- Construction type: {construction_type or "(unspecified)"}
- Exclude recently used concepts: {avoid}

From the chunks below, extract UNDERLYING CONCEPTS AND RULES only.
Do not summarise a source question so it can be paraphrased.
Prefer constructions that are ORIGINAL relative to the retrieved stems.

Retrieved Raw Chunks:
{chunks_text}

Provide structured JSON output per your system instructions.
"""
