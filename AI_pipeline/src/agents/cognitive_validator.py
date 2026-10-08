import json
import warnings
from typing import Dict, Any, Tuple
from google import genai
from google.genai import types

from src.config import (
    GEMINI_API_KEY, GEMINI_FLASH_MODEL, AGENT_3_TEMPERATURE, MAX_AGENT_TEMPERATURE
)
from src.schemas.question import CanonicalQuestion
from src.agents.prompts.cognitive_validator import (
    COGNITIVE_VALIDATOR_SYSTEM_PROMPT, get_cognitive_validation_user_prompt
)

warnings.filterwarnings("ignore")

class CognitiveValidatorAgent:
    """
    Agent 3 — Cognitive Validation Agent
    Independently evaluates candidate questions produced by Agent 2 for cognitive depth,
    section alignment, age fairness, ambiguity, and diagram consistency.

    STRICT AUTHORITY BOUNDARIES:
    - CANNOT change correct_answer.
    - CANNOT override independent solver or answer-key integrity.
    - CANNOT rescue a mathematically invalid question.
    """
    def __init__(self, api_key: str = None, temperature: float = None):
        key = api_key if api_key is not None else GEMINI_API_KEY
        if key and key != "your_gemini_api_key_here" and key != "mock":
            self.client = genai.Client(api_key=key)
        else:
            self.client = None

        # Strictly enforce temperature <= 0.3
        temp = temperature if temperature is not None else AGENT_3_TEMPERATURE
        self.temperature = min(float(temp), MAX_AGENT_TEMPERATURE)

    def validate_question(self, question: CanonicalQuestion) -> Tuple[str, Dict[str, Any]]:
        """
        Runs independent cognitive evaluation.
        Returns (verdict: PASS | FAIL | REVIEW_REQUIRED, evaluation_details: dict)
        """
        # Defensive check: Save original correct_answer and math solver status
        immutable_correct_answer = question.correct_answer
        original_math_status = question.validation.math

        candidate_dict = {
            "question_id": question.question_id,
            "section": question.section,
            "cognitive_skill": question.cognitive_skill,
            "construction_type": question.construction_type,
            "difficulty": question.difficulty,
            "question": question.question,
            "options": question.options,
            "correct_answer": question.correct_answer,
            "verification": question.verification,
            "diagram_required": question.diagram_required,
            "diagram": question.diagram.model_dump() if question.diagram else None
        }

        eval_result = None
        if self.client:
            user_prompt = get_cognitive_validation_user_prompt(candidate_dict)
            try:
                response = self.client.models.generate_content(
                    model=GEMINI_FLASH_MODEL,
                    contents=user_prompt,
                    config=types.GenerateContentConfig(
                        system_instruction=COGNITIVE_VALIDATOR_SYSTEM_PROMPT,
                        temperature=self.temperature,
                        response_mime_type="application/json"
                    )
                )
                eval_result = json.loads(response.text)
            except Exception as e:
                print(f"[Agent 3 Validator] Gemini validation failed: {e}. Using deterministic evaluation fallback.")

        if not eval_result:
            eval_result = self._build_deterministic_evaluation(question)

        verdict = eval_result.get("verdict", "PASS").upper()
        if verdict not in {"PASS", "FAIL", "REVIEW_REQUIRED"}:
            verdict = "REVIEW_REQUIRED"

        # BOUNDARY ENFORCEMENT:
        # 1. Guarantee correct_answer was not mutated
        if question.correct_answer != immutable_correct_answer:
            question.correct_answer = immutable_correct_answer

        # 2. If mathematical validation failed earlier, Agent 3 cannot rescue it
        if original_math_status == "FAIL":
            verdict = "FAIL"
            eval_result["reasons"] = eval_result.get("reasons", []) + [
                "Mathematical solver failed; cognitive validation cannot rescue mathematically invalid question."
            ]

        # Populate question validation fields
        question.validation.cognitive_validation = verdict
        question.validation.ambiguity = "FAIL" if eval_result.get("ambiguity_detected") else "PASS"
        question.validation.details["cognitive_agent"] = eval_result
        question.generation.validator_model = GEMINI_FLASH_MODEL if self.client else "deterministic_validator"
        question.generation.agent_temperatures["agent_3"] = self.temperature

        return verdict, eval_result

    def _build_deterministic_evaluation(self, question: CanonicalQuestion) -> Dict[str, Any]:
        """Deterministic fallback — fails trivial / section-mismatch / bad keys instead of auto-PASS."""
        from src.quality_gates.independent_verifier import IndependentAnswerVerifier
        from src.quality_gates.production_classifiers import (
            IndependentDifficultyClassifier,
            SectionBehaviorClassifier,
        )

        ok, iv_errs = IndependentAnswerVerifier.validate(question)
        sec_ok, sec_errs = SectionBehaviorClassifier.validate(question)
        pred, _ = IndependentDifficultyClassifier.classify(question)
        label = (question.difficulty or "medium").lower()

        reasons = []
        if not ok:
            reasons.extend(iv_errs)
        if not sec_ok:
            reasons.extend(sec_errs)
        if pred != label and label in ("medium", "hard"):
            reasons.append(
                f"Independent difficulty predicted '{pred}' but slot label is '{label}'."
            )

        if reasons:
            return {
                "verdict": "FAIL",
                "declared_section": question.section,
                "inferred_section": question.section,
                "section_fit": "WEAK",
                "reasoning_depth": "LOW",
                "ambiguity_detected": True,
                "sufficiency": "INSUFFICIENT",
                "age_fair": True,
                "construction_fit": "WEAK",
                "diagram_consistency": "NOT_APPLICABLE",
                "predicted_difficulty": pred,
                "reasons": reasons,
                "recommendation": "Reject: production classifiers failed.",
            }

        diag_consistency = "NOT_APPLICABLE"
        if question.diagram_required:
            diag_consistency = "CONSISTENT" if question.diagram and question.diagram.validated else "INCONSISTENT"

        return {
            "verdict": "PASS",
            "declared_section": question.section,
            "inferred_section": question.section,
            "section_fit": "STRONG",
            "reasoning_depth": pred.upper(),
            "ambiguity_detected": False,
            "sufficiency": "SUFFICIENT",
            "age_fair": True,
            "construction_fit": "STRONG",
            "diagram_consistency": diag_consistency,
            "predicted_difficulty": pred,
            "reasons": [
                f"Question aligns with declared {question.section} section.",
                f"Independent difficulty predicts '{pred}' matching label '{label}'.",
            ],
            "recommendation": "Approved pending remaining gates.",
        }
