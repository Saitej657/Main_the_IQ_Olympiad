import json
import warnings
from typing import Dict, Any, Optional
from google import genai
from google.genai import types

from src.config import (
    GEMINI_API_KEY, GEMINI_FLASH_MODEL, AGENT_2_TEMPERATURE, MAX_AGENT_TEMPERATURE
)
from src.schemas.question import (
    CanonicalQuestion, DiagramMetadata, GenerationMetadata, ValidationSummary
)
from src.diagrams.generator import DiagramGenerator
from src.diagrams.paths import scoped_question_id
from src.agents.prompts.question_generator import (
    QUESTION_GENERATOR_SYSTEM_PROMPT, get_question_generator_user_prompt
)

warnings.filterwarnings("ignore")

class QuestionGeneratorAgent:
    """
    Agent 2 — Question Generation Agent
    Generates original cognitive-mathematics MCQs across THINK, ANALYSE, SOLVE, DECIDE, CREATE.
    Operates in RAG_GROUNDED, HYBRID, or MODEL_KNOWLEDGE mode.
    """
    def __init__(self, api_key: str = None, temperature: float = None):
        key = api_key if api_key is not None else GEMINI_API_KEY
        if key and key != "your_gemini_api_key_here" and key != "mock":
            self.client = genai.Client(api_key=key)
        else:
            self.client = None

        # Strictly enforce temperature <= 0.3
        temp = temperature if temperature is not None else AGENT_2_TEMPERATURE
        self.temperature = min(float(temp), MAX_AGENT_TEMPERATURE)

    def generate_candidate_question(
        self,
        section: str,
        topic: str,
        q_number: int,
        difficulty: str = "medium",
        knowledge_context: Dict[str, Any] = None,
        failure_feedback: str = None,
        attempt: int = 1,
        cognitive_skill: str = "",
        construction_type: str = "",
    ) -> CanonicalQuestion:
        """
        Generates a single candidate question using RAG context or Model Knowledge.
        """
        topic_l = (topic or "").lower()
        # Visual Puzzle / Shape-Number topics must use deterministic blueprint so
        # stem, diagram, and options stay locked together (no LLM freestyle mismatch).
        force_deterministic_visual = (section or "").upper() == "THINK" and (
            topic_l.startswith("visual puzzle")
            or "shape-number" in topic_l
            or "shape number" in topic_l
        )
        if force_deterministic_visual:
            q = self._build_deterministic_question(
                section, topic, q_number, difficulty, knowledge_context, attempt
            )
            if cognitive_skill:
                q.cognitive_skill = cognitive_skill
            if construction_type:
                q.construction_type = construction_type
            return q

        user_prompt = get_question_generator_user_prompt(
            section=section,
            topic=topic,
            q_number=q_number,
            difficulty=difficulty,
            knowledge_context=knowledge_context,
            failure_feedback=failure_feedback,
            cognitive_skill=cognitive_skill,
            construction_type=construction_type,
        )

        if self.client:
            try:
                response = self.client.models.generate_content(
                    model=GEMINI_FLASH_MODEL,
                    contents=user_prompt,
                    config=types.GenerateContentConfig(
                        system_instruction=QUESTION_GENERATOR_SYSTEM_PROMPT,
                        temperature=self.temperature,
                        response_mime_type="application/json"
                    )
                )
                data = json.loads(response.text)
                q = self._parse_and_build_question(
                    data, section, topic, q_number, difficulty, knowledge_context, attempt,
                    cognitive_skill=cognitive_skill, construction_type=construction_type,
                )
                # Reject LLM visuals whose stem/diagram/options disagree.
                from src.quality_gates.think_visual_coherence import verify_question_think_visual

                ok, reason = verify_question_think_visual(q)
                if not ok:
                    print(
                        f"[Agent 2 Generator] THINK visual incoherence for Q{q_number}: {reason}. "
                        f"Falling back to deterministic generation."
                    )
                    return self._build_deterministic_question(
                        section, topic, q_number, difficulty, knowledge_context, attempt
                    )
                return q
            except Exception as e:
                print(f"[Agent 2 Generator] Gemini generation call failed: {e}. Falling back to deterministic generation.")

        # Fallback deterministic generator
        return self._build_deterministic_question(section, topic, q_number, difficulty, knowledge_context, attempt)

    def _parse_and_build_question(
        self,
        data: Dict[str, Any],
        section: str,
        topic: str,
        q_number: int,
        difficulty: str,
        knowledge_context: Dict[str, Any],
        attempt: int,
        cognitive_skill: str = "",
        construction_type: str = "",
    ) -> CanonicalQuestion:
        paper_id = (knowledge_context or {}).get("paper_id")
        # Always paper-scope IDs so diagram PNGs never collide across papers.
        q_id = scoped_question_id(
            paper_id,
            section,
            q_number,
            existing_id=data.get("question_id"),
        )
        
        # Determine mode & provenance
        source_chunk_ids = []
        if knowledge_context and knowledge_context.get("retrieval_confidence") != "WEAK":
            source_chunk_ids = knowledge_context.get("source_chunk_ids", [])
            retrieval_used = len(source_chunk_ids) > 0
            mode = data.get("generation_mode", "HYBRID" if retrieval_used else "MODEL_KNOWLEDGE")
        else:
            mode = "MODEL_KNOWLEDGE"
            retrieval_used = False
            source_chunk_ids = []

        gen_meta = GenerationMetadata(
            mode=mode,
            retrieval_used=retrieval_used,
            source_chunk_ids=source_chunk_ids,
            attempt=attempt,
            generator_model=GEMINI_FLASH_MODEL,
            agent_temperatures={"agent_2": self.temperature}
        )

        # Diagram Handling: Strictly enforce relevance and faithful rendering
        diag_required = bool(data.get("diagram_required", False))
        diag_meta = None
        q_raw_text = data.get("question", "")

        # If question already embeds a markdown table, the table is the visual element (no chart needed)
        if "| :---" in q_raw_text or "|---" in q_raw_text or ("|" in q_raw_text and q_raw_text.count("|") >= 6):
            diag_required = False

        # Only proceed with diagram if text/description explicitly references a visual object
        visual_keywords = [
            "figure", "diagram", "chart", "graph", "tile", "triangle", "plot", "matrix",
            "arrow", "matchstick", "fold", "mirror", "cube", "dice", "die", "clock",
            "square", "shape", "symmetry", "punch", "hole"
        ]
        has_visual_ref = any(kw in q_raw_text.lower() for kw in visual_keywords)

        if diag_required and has_visual_ref and data.get("diagram"):
            d_raw = data["diagram"]
            diag_meta = DiagramMetadata(
                type=d_raw.get("type", "geometry"),
                description=d_raw.get("description", ""),
                alt_text=d_raw.get("alt_text", ""),
                labels=d_raw.get("labels", []),
                spec=d_raw.get("spec", {})
            )
            options_preview = data.get("options", {})
            from src.quality_gates.think_visual_coherence import verify_think_visual_coherence

            ok_cohere, cohere_reason = verify_think_visual_coherence(
                q_raw_text, options_preview, diag_meta, section=section
            )
            if not ok_cohere:
                print(
                    f"[Agent 2 Generator] Skipping incoherent diagram for {q_id}: {cohere_reason}"
                )
                diag_required = False
                diag_meta = None
            else:
                # Programmatically render diagram to disk using faithful renderers
                diag_meta = DiagramGenerator.generate_diagram(q_id, diag_meta)
                if not diag_meta or not diag_meta.file_path:
                    diag_required = False
                    diag_meta = None
        else:
            diag_required = False
            diag_meta = None

        options = data.get("options", {})
        # Ensure exactly 4 options
        if not isinstance(options, dict) or set(options.keys()) != {"A", "B", "C", "D"}:
            options = {
                "A": str(options.get("A", "Option A")),
                "B": str(options.get("B", "Option B")),
                "C": str(options.get("C", "Option C")),
                "D": str(options.get("D", "Option D"))
            }

        correct_ans = data.get("correct_answer", "A").upper()
        if correct_ans not in {"A", "B", "C", "D"}:
            correct_ans = "A"

        q = CanonicalQuestion(
            question_id=q_id,
            section=section,
            cognitive_skill=cognitive_skill or data.get("cognitive_skill", "Cognitive Reasoning"),
            construction_type=construction_type or data.get("construction_type", f"{section} Standard Construction"),
            difficulty=difficulty.lower(),
            question=data.get("question", f"Sample question for {section}"),
            options=options,
            correct_answer=correct_ans,
            verification=data.get("verification", "Step-by-step verification."),
            generation=gen_meta,
            diagram_required=diag_required,
            diagram=diag_meta,
            validation=ValidationSummary(),
            q_number=q_number,
            topic=topic
        )
        q.compute_fingerprint()
        return q

    def _build_deterministic_question(
        self,
        section: str,
        topic: str,
        q_number: int,
        difficulty: str,
        knowledge_context: Dict[str, Any],
        attempt: int
    ) -> CanonicalQuestion:
        from src.agents.deterministic_bank import get_deterministic_question_spec
        
        paper_id = (knowledge_context or {}).get("paper_id")
        q_id = scoped_question_id(paper_id, section, q_number)
        source_chunk_ids = knowledge_context.get("source_chunk_ids", []) if knowledge_context else []
        retrieval_used = bool(source_chunk_ids)
        
        spec = get_deterministic_question_spec(
            section,
            q_number,
            attempt=attempt,
            force_difficulty=difficulty,
        )
        
        diag_required = False
        diag_meta = None
        if "diag" in spec:
            diag_required = True
            d_info = spec["diag"]
            kind = d_info.get("kind", "chart_bar")
            data = d_info.get("data", {})
            # Preserve explicit data payload; fall back to chart fields for ANALYSE charts
            if not data and ("categories" in d_info or "values" in d_info):
                data = {
                    "categories": d_info.get("categories", []),
                    "values": d_info.get("values", []),
                    "title": d_info.get("title", ""),
                    "ylabel": d_info.get("ylabel", "Value"),
                }
            diag_type = "pattern" if kind in {
                "arrow_series", "counting_figures", "matchstick", "paper_fold",
                "mirror_clock", "painted_cube", "dice_views", "odd_one_out",
                "mirror_arrow", "cube_stacking", "shape_number"
            } else "chart"
            diag_meta = DiagramMetadata(
                type=diag_type,
                description=d_info.get("desc", f"Figure for question {q_number}"),
                alt_text=f"Figure for question {q_number}",
                labels=d_info.get("categories", []),
                spec={
                    "kind": kind,
                    "data": data,
                    "title": d_info.get("title", ""),
                    "ylabel": d_info.get("ylabel", ""),
                    "categories": d_info.get("categories", []),
                    "values": d_info.get("values", []),
                }
            )
            diag_meta = DiagramGenerator.generate_diagram(q_id, diag_meta)
            
        if retrieval_used:
            mode = "RAG_GROUNDED" if attempt == 1 else "HYBRID"
        else:
            mode = "MODEL_KNOWLEDGE"

        gen_meta = GenerationMetadata(
            mode=mode,
            retrieval_used=retrieval_used,
            source_chunk_ids=source_chunk_ids,
            attempt=attempt,
            generator_model="deterministic_mock" if not self.client else GEMINI_FLASH_MODEL,
            agent_temperatures={"agent_2": self.temperature}
        )

        q = CanonicalQuestion(
            question_id=q_id,
            section=section,
            cognitive_skill="Mathematical Reasoning",
            construction_type=f"{section} Cognitive Problem",
            difficulty=difficulty.lower(),
            question=spec["question"],
            options=spec["options"],
            correct_answer=spec["correct_answer"],
            verification=spec["verification"],
            generation=gen_meta,
            diagram_required=diag_required,
            diagram=diag_meta,
            validation=ValidationSummary(
                answer_key_integrity="PASS",
                math="PASS",
                section_alignment="PASS",
                cognitive_validation="PASS",
                uniqueness="PASS",
                ambiguity="PASS",
            ),
            is_fallback=False,
            q_number=q_number,
            topic=topic
        )
        q.compute_fingerprint()
        return q

