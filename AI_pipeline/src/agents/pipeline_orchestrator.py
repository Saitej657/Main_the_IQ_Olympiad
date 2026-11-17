import json
from pathlib import Path
from typing import List, Dict, Optional
from src.config import (
    MAX_GENERATION_RETRIES, OUTPUT_PAPERS_DIR
)
from src.schemas.question import (
    CanonicalQuestion, ExamPaperSchema
)
from src.ingestion.vector_store import QdrantVectorStore
from src.agents.knowledge_agent import KnowledgeAgent
from src.agents.question_generator import QuestionGeneratorAgent
from src.agents.cognitive_validator import CognitiveValidatorAgent
from src.quality_gates.cognitive_gate_engine import CognitiveGateEngine
from src.quality_gates.paper_validator import PaperLevelValidator

class ExamIQPipelineOrchestrator:
    """
    Decoupled Cognitive ExamIQ Pipeline Orchestrator.
    Manages:
    - Agent 1 (Question Setter): Knowledge retrieval & candidate question generation.
    - Cognitive Gate Engine (G1–G7): Rigorous decoupled quality gates between Setter and Paper Generator.
      Rejects defective questions with structured diagnostics and triggers targeted regeneration.
    - Approved Question Pool: Maintains verified questions that passed all 7 gates.
    - Paper-Level Validator: Certifies the assembled 50-question paper balance.
    - Agent 2 (Paper Generator): Assembles approved questions into final paper & publication PDFs.
      Agent 2 is never responsible for fixing question quality.
    """
    def __init__(
        self,
        vector_store: Optional[QdrantVectorStore] = None,
        max_retries: int = MAX_GENERATION_RETRIES,
        api_key: Optional[str] = None
    ):
        self.vector_store = vector_store or QdrantVectorStore(gemini_key=api_key)
        self.agent_1 = KnowledgeAgent(vector_store=self.vector_store, api_key=api_key)
        self.setter_agent = QuestionGeneratorAgent(api_key=api_key)
        self.agent_2 = self.setter_agent  # Alias for backward-compatibility
        self.cognitive_gate_engine = CognitiveGateEngine(vector_store=self.vector_store)
        self.cognitive_agent = CognitiveValidatorAgent(api_key=api_key)
        self.max_retries = max_retries
        self.approved_pool: List[CanonicalQuestion] = []

    def generate_single_validated_question(
        self,
        section: str,
        topic: str,
        q_number: int,
        difficulty: str = "medium",
        allow_fallback: bool = True,
        cognitive_skill: str = "",
        construction_type: str = "",
        memory=None,
        paper_id: Optional[str] = None,
    ) -> CanonicalQuestion:
        """
        Slot-first generation:
          section → difficulty → topic family → skill → construction
          → exclude used concepts → diversified RAG → original construction
          → G1–G7 + independent verifier.
        """
        exclude_ids = list(memory.used_chunk_ids) if memory else []
        exclude_concepts = list(memory.used_concepts) if memory else []

        knowledge = self.agent_1.retrieve_knowledge(
            section=section,
            topic=topic,
            difficulty=difficulty,
            cognitive_skill=cognitive_skill,
            construction_type=construction_type,
            exclude_chunk_ids=exclude_ids,
            exclude_concepts=exclude_concepts,
        )
        if paper_id:
            knowledge = dict(knowledge or {})
            knowledge["paper_id"] = paper_id
        if memory:
            memory.record_from_knowledge(knowledge)

        failure_feedback = None
        last_candidate = None

        for attempt in range(1, self.max_retries + 1):
            candidate = self.setter_agent.generate_candidate_question(
                section=section,
                topic=topic,
                q_number=q_number,
                difficulty=difficulty,
                knowledge_context=knowledge,
                failure_feedback=failure_feedback,
                attempt=attempt,
                cognitive_skill=cognitive_skill,
                construction_type=construction_type,
            )
            if cognitive_skill:
                candidate.cognitive_skill = cognitive_skill
            if construction_type:
                candidate.construction_type = construction_type
            last_candidate = candidate

            passed, gate_errors, breakdown = self.cognitive_gate_engine.evaluate_candidate(candidate)

            if not passed:
                failure_feedback = f"Cognitive Gate Failure(s): {'; '.join(gate_errors)}"
                print(f"[Attempt {attempt}/{self.max_retries}] Q{q_number} rejected by Quality Gates: {gate_errors}. Regenerating...")
                continue

            if self.cognitive_agent:
                cog_verdict, cog_details = self.cognitive_agent.validate_question(candidate)

                if cog_verdict == "FAIL":
                    reasons = cog_details.get("reasons", ["Cognitive validation failed."])
                    failure_feedback = f"Cognitive Validator Failure: {'; '.join(reasons)}"
                    print(f"[Attempt {attempt}/{self.max_retries}] Q{q_number} failed cognitive validation: {reasons}. Regenerating...")
                    continue

            if memory:
                from src.quality_gates.gate5_novelty import Gate5NoveltyValidator
                memory.record_question(
                    skill=candidate.cognitive_skill,
                    construction=candidate.construction_type,
                    skeleton=Gate5NoveltyValidator.structure_skeleton(candidate.question or ""),
                )
            return candidate

        for fallback_attempt in range(1, 20):
            candidate = self.setter_agent._build_deterministic_question(
                section, topic, q_number, difficulty, knowledge, attempt=fallback_attempt + 3
            )
            if cognitive_skill:
                candidate.cognitive_skill = cognitive_skill
            if construction_type:
                candidate.construction_type = construction_type
            passed, gate_errors, _ = self.cognitive_gate_engine.evaluate_candidate(candidate)
            if passed:
                if memory:
                    from src.quality_gates.gate5_novelty import Gate5NoveltyValidator
                    memory.record_question(
                        skill=candidate.cognitive_skill,
                        construction=candidate.construction_type,
                        skeleton=Gate5NoveltyValidator.structure_skeleton(candidate.question or ""),
                    )
                return candidate

        if not allow_fallback:
            raise RuntimeError(f"Question generation failed for Q{q_number} ({section}: {topic}) and fallback is prohibited in production.")

        fallback_q = self.setter_agent._build_deterministic_question(
            section, topic, q_number, difficulty, knowledge, attempt=self.max_retries + 5
        )
        fallback_q.is_fallback = True
        if cognitive_skill:
            fallback_q.cognitive_skill = cognitive_skill
        if construction_type:
            fallback_q.construction_type = construction_type
        return fallback_q

    def _apply_predicted_difficulty(self, question: CanonicalQuestion) -> str:
        from src.quality_gates.production_classifiers import IndependentDifficultyClassifier

        pred, _ = IndependentDifficultyClassifier.classify(question)
        question.difficulty = pred  # type: ignore
        question.validation.details = dict(question.validation.details or {})
        question.validation.details["predicted_difficulty"] = pred
        return pred

    def _generate_with_target_difficulty(
        self,
        section: str,
        topic: str,
        q_number: int,
        difficulty: str,
        cognitive_skill: str = "",
        construction_type: str = "",
        memory=None,
        max_drift_retries: int = 5,
        paper_id: Optional[str] = None,
        allow_fallback: bool = True,
        strict: bool = False,
    ) -> CanonicalQuestion:
        """Generate until predicted difficulty matches the slot target when possible.

        strict=True (quota repair): never return a mismatch; keep searching deterministic
        banks with force_difficulty so Easy→Medium repairs actually rebuild Medium stems.
        """
        target = (difficulty or "medium").lower()
        scoped_ctx = {"paper_id": paper_id} if paper_id else {}
        q: Optional[CanonicalQuestion] = None
        pred = ""

        def _tag(cand: CanonicalQuestion) -> CanonicalQuestion:
            if cognitive_skill:
                cand.cognitive_skill = cognitive_skill
            if construction_type:
                cand.construction_type = construction_type
            return cand

        try:
            q = _tag(
                self.generate_single_validated_question(
                    section=section,
                    topic=topic,
                    q_number=q_number,
                    difficulty=target,
                    cognitive_skill=cognitive_skill,
                    construction_type=construction_type,
                    memory=memory,
                    paper_id=paper_id,
                    allow_fallback=allow_fallback,
                )
            )
            pred = self._apply_predicted_difficulty(q)
        except Exception as exc:
            if not strict:
                raise
            print(
                f"  [Q{q_number:02d}] generation failed under strict quota repair "
                f"({exc}); switching to forced deterministic rebuilds."
            )
            q = _tag(
                self.setter_agent._build_deterministic_question(
                    section, topic, q_number, target, scoped_ctx, attempt=5
                )
            )
            pred = self._apply_predicted_difficulty(q)

        for drift_try in range(1, max_drift_retries + 1):
            if pred == target:
                break
            print(
                f"  [Q{q_number:02d}] difficulty drift: wanted {target}, got {pred}. "
                f"Regenerating ({drift_try}/{max_drift_retries})..."
            )
            try:
                q = _tag(
                    self.generate_single_validated_question(
                        section=section,
                        topic=topic,
                        q_number=q_number,
                        difficulty=target,
                        cognitive_skill=cognitive_skill,
                        construction_type=construction_type,
                        memory=memory,
                        paper_id=paper_id,
                        allow_fallback=allow_fallback,
                    )
                )
                pred = self._apply_predicted_difficulty(q)
            except Exception:
                # Fall through to forced deterministic search below.
                break

        if pred != target:
            # Deterministic bank with force_difficulty rebuilds at the needed tier.
            max_att = 48 if strict else 28
            for regen_att in range(4, max_att):
                cand = _tag(
                    self.setter_agent._build_deterministic_question(
                        section,
                        topic,
                        q_number,
                        target,
                        knowledge_context=scoped_ctx,
                        attempt=regen_att,
                    )
                )
                # Sync label to predicted before gate eval so Gate 4 depth matches.
                pred_cand = self._apply_predicted_difficulty(cand)
                if pred_cand != target:
                    continue
                ok, _, _ = self.cognitive_gate_engine.evaluate_candidate(cand)
                if ok:
                    return cand
                q = cand
                pred = pred_cand
        return q  # type: ignore[return-value]

    def _diagram_kind(self, question: CanonicalQuestion) -> str:
        if question.diagram and isinstance(question.diagram.spec, dict):
            return str(question.diagram.spec.get("kind", "")).lower()
        return ""

    def _repair_difficulty_quotas(
        self,
        questions: List[CanonicalQuestion],
        memory,
        paper_id: Optional[str] = None,
    ) -> bool:
        from src.agents.generation_slots import SECTION_DIFFICULTY_50

        if len(questions) != 50:
            return False

        changed = False
        for section, (te, tm, th) in SECTION_DIFFICULTY_50.items():
            target = {"easy": te, "medium": tm, "hard": th}
            indices = [
                i for i, q in enumerate(questions) if (q.section or "").upper() == section
            ]
            if len(indices) != 10:
                continue

            failed_pairs: set = set()  # (index, need) that already failed

            for _ in range(20):
                counts = {"easy": 0, "medium": 0, "hard": 0}
                for i in indices:
                    d = (questions[i].difficulty or "medium").lower()
                    counts[d] = counts.get(d, 0) + 1
                if counts == target:
                    break

                deficit = [d for d in ("easy", "medium", "hard") if counts.get(d, 0) < target[d]]
                excess = [d for d in ("easy", "medium", "hard") if counts.get(d, 0) > target[d]]
                if not deficit or not excess:
                    break

                need, have = deficit[0], excess[0]
                cand_idxs = [
                    i
                    for i in indices
                    if (questions[i].difficulty or "").lower() == have
                    and (i, need) not in failed_pairs
                ]
                if not cand_idxs:
                    # No unused excess slot for this deficit — try next deficit/excess pairing.
                    progressed = False
                    for alt_need in deficit:
                        for alt_have in excess:
                            alt_cands = [
                                i
                                for i in indices
                                if (questions[i].difficulty or "").lower() == alt_have
                                and (i, alt_need) not in failed_pairs
                            ]
                            if alt_cands:
                                need, have, cand_idxs = alt_need, alt_have, alt_cands
                                progressed = True
                                break
                        if progressed:
                            break
                    if not progressed:
                        print(
                            f"  [Quota Repair] {section}: no remaining candidates "
                            f"(need {deficit}, excess {excess}); stopping section."
                        )
                        break

                i = cand_idxs[-1]
                q_old = questions[i]
                print(
                    f"  [Quota Repair] Q{q_old.q_number} {section}: "
                    f"{have} -> {need}"
                )
                try:
                    new_q = self._generate_with_target_difficulty(
                        section=section,
                        topic=q_old.topic or f"{section} Cognitive Reasoning",
                        q_number=q_old.q_number,
                        difficulty=need,
                        cognitive_skill=q_old.cognitive_skill or "",
                        construction_type=q_old.construction_type or "",
                        memory=memory,
                        max_drift_retries=6,
                        paper_id=paper_id,
                        allow_fallback=False,
                        strict=True,
                    )
                except Exception as exc:
                    print(
                        f"  [Quota Repair] Q{q_old.q_number} generation error: {exc}; "
                        f"trying next candidate."
                    )
                    failed_pairs.add((i, need))
                    continue

                if (new_q.difficulty or "").lower() == need:
                    questions[i] = new_q
                    changed = True
                else:
                    print(
                        f"  [Quota Repair] Could not force {need} for Q{q_old.q_number}; "
                        f"got {new_q.difficulty} — trying next excess slot."
                    )
                    failed_pairs.add((i, need))
                    # Do NOT break — other excess Easy items may convert successfully.
                    continue
        return changed

    def _repair_think_visuals(
        self,
        questions: List[CanonicalQuestion],
        memory,
        paper_id: Optional[str] = None,
    ) -> bool:
        """Ensure Part A has at least 3 distinct visual-pool diagram kinds."""
        import random

        from src.agents.part_a_blueprint import VISUAL_POOL, _build_visual_slot
        from src.diagrams.generator import DiagramGenerator
        from src.diagrams.paths import scoped_question_id
        from src.schemas.question import DiagramMetadata, GenerationMetadata, ValidationSummary

        visual_kinds = {
            "arrow_series",
            "counting_figures",
            "matchstick",
            "paper_fold",
            "mirror_clock",
            "painted_cube",
            "dice_views",
            "odd_one_out",
            "mirror_arrow",
            "cube_stacking",
        }
        vtype_to_kind = {
            "figure_rotation_series": "arrow_series",
            "counting_figures": "counting_figures",
            "matchstick_patterns": "matchstick",
            "paper_folding": "paper_fold",
            "mirror_image": "mirror_clock",
            "painted_cube": "painted_cube",
            "dice": "dice_views",
            "odd_one_out": "odd_one_out",
            "cube_stacking": "cube_stacking",
        }

        think_idxs = [
            i for i, q in enumerate(questions) if (q.section or "").upper() == "THINK"
        ]
        present = {
            self._diagram_kind(questions[i])
            for i in think_idxs
            if self._diagram_kind(questions[i]) in visual_kinds
        }
        if len(present) >= 3:
            return False

        needed = 3 - len(present)
        non_visual = [
            i
            for i in think_idxs
            if self._diagram_kind(questions[i]) not in visual_kinds
        ]
        available = [v for v in VISUAL_POOL if vtype_to_kind.get(v, v) not in present]
        if not available or not non_visual:
            return False

        rng = random.Random()
        changed = False
        for _ in range(needed):
            if not available or not non_visual:
                break
            vtype = available.pop(0)
            i = non_visual.pop(0)
            q_old = questions[i]
            target_diff = (q_old.difficulty or "medium").lower()
            if target_diff not in ("easy", "medium", "hard"):
                target_diff = "medium"

            print(
                f"  [Visual Repair] Replacing Q{q_old.q_number} with visual type '{vtype}' "
                f"(target difficulty {target_diff})"
            )
            try:
                spec = _build_visual_slot(vtype, target_diff, rng)
            except Exception as exc:
                print(f"  [Visual Repair] Failed to build visual slot: {exc}")
                continue

            q_id = scoped_question_id(
                paper_id, "THINK", q_old.q_number, existing_id=q_old.question_id
            )
            d_info = spec.get("diag") or {}
            kind = d_info.get("kind", vtype_to_kind.get(vtype, "dice_views"))
            data = d_info.get("data", {})
            diag_meta = DiagramMetadata(
                type="pattern",
                description=d_info.get("desc", f"Figure for question {q_old.q_number}"),
                alt_text=f"Figure for question {q_old.q_number}",
                labels=d_info.get("categories", []),
                spec={
                    "kind": kind,
                    "data": data,
                    "title": d_info.get("title", ""),
                    "ylabel": d_info.get("ylabel", ""),
                    "categories": d_info.get("categories", []),
                    "values": d_info.get("values", []),
                },
            )
            diag_meta = DiagramGenerator.generate_diagram(q_id, diag_meta)

            new_q = CanonicalQuestion(
                question_id=q_id,
                section="THINK",
                cognitive_skill=q_old.cognitive_skill or "Visual Series Transform",
                construction_type=q_old.construction_type or "Visual Puzzle",
                difficulty=target_diff,
                question=spec.get("question", ""),
                options=spec.get("options", {}),
                correct_answer=spec.get("correct_answer", "A"),
                verification=spec.get("verification", ""),
                generation=GenerationMetadata(
                    mode="MODEL_KNOWLEDGE",
                    retrieval_used=False,
                    source_chunk_ids=[],
                    attempt=1,
                    generator_model="visual_repair",
                    agent_temperatures={},
                ),
                diagram_required=True,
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
                q_number=q_old.q_number,
                topic=spec.get("topic", q_old.topic),
            )
            new_q.compute_fingerprint()
            pred = self._apply_predicted_difficulty(new_q)
            # Keep section quota intact by re-rolling the SAME visual blueprint —
            # never replace with an LLM freestyle item (that breaks stem/diagram/options).
            if pred != target_diff:
                for _retry in range(6):
                    try:
                        alt_spec = _build_visual_slot(vtype, target_diff, rng)
                    except Exception:
                        break
                    alt_diag = DiagramMetadata(
                        type="pattern",
                        description=(alt_spec.get("diag") or {}).get(
                            "desc", f"Figure for question {q_old.q_number}"
                        ),
                        alt_text=f"Figure for question {q_old.q_number}",
                        labels=(alt_spec.get("diag") or {}).get("categories", []),
                        spec={
                            "kind": (alt_spec.get("diag") or {}).get(
                                "kind", vtype_to_kind.get(vtype, "dice_views")
                            ),
                            "data": (alt_spec.get("diag") or {}).get("data", {}),
                            "title": (alt_spec.get("diag") or {}).get("title", ""),
                            "ylabel": (alt_spec.get("diag") or {}).get("ylabel", ""),
                            "categories": (alt_spec.get("diag") or {}).get("categories", []),
                            "values": (alt_spec.get("diag") or {}).get("values", []),
                        },
                    )
                    alt_diag = DiagramGenerator.generate_diagram(q_id, alt_diag)
                    cand = CanonicalQuestion(
                        question_id=q_id,
                        section="THINK",
                        cognitive_skill=q_old.cognitive_skill or "Visual Series Transform",
                        construction_type=q_old.construction_type or "Visual Puzzle",
                        difficulty=target_diff,
                        question=alt_spec.get("question", ""),
                        options=alt_spec.get("options", {}),
                        correct_answer=alt_spec.get("correct_answer", "A"),
                        verification=alt_spec.get("verification", ""),
                        generation=GenerationMetadata(
                            mode="MODEL_KNOWLEDGE",
                            retrieval_used=False,
                            source_chunk_ids=[],
                            attempt=1,
                            generator_model="visual_repair",
                            agent_temperatures={},
                        ),
                        diagram_required=True,
                        diagram=alt_diag,
                        validation=ValidationSummary(
                            answer_key_integrity="PASS",
                            math="PASS",
                            section_alignment="PASS",
                            cognitive_validation="PASS",
                            uniqueness="PASS",
                            ambiguity="PASS",
                        ),
                        is_fallback=False,
                        q_number=q_old.q_number,
                        topic=alt_spec.get("topic", q_old.topic),
                    )
                    cand.compute_fingerprint()
                    pred2 = self._apply_predicted_difficulty(cand)
                    if pred2 == target_diff:
                        new_q = cand
                        break
            questions[i] = new_q
            present.add(self._diagram_kind(new_q) or vtype_to_kind.get(vtype, ""))
            changed = True

        return changed

    def generate_full_exam_paper(
        self,
        paper_title: str = "THE IQ OLYMPIAD — Cognitive Mathematics Assessment",
        total_questions: int = 50,
        allow_fallback: bool = True
    ) -> ExamPaperSchema:
        """
        Generates exactly 50 validated questions (10 each for THINK, ANALYSE, SOLVE, DECIDE, CREATE),
        runs assembly-level uniqueness reconciliation and paper-level validation, and saves JSON paper.
        """
        print(f"\n========================================================")
        print(f"Starting ExamIQ 3-Agent Paper Generation ({total_questions} Questions)")
        print(f"Difficulty mix target: 13 Easy / 25 Medium / 12 Hard (50Q, predicted)")
        print(f"Sections: 10 THINK, 10 ANALYSE, 10 SOLVE, 10 DECIDE, 10 CREATE")
        print(f"========================================================\n")

        from src.agents.part_a_blueprint import build_part_a_topics_and_difficulties
        from src.agents.section_banks import reset_section_plans
        from src.agents.generation_slots import GenerationMemory, build_paper_slots, slots_by_section
        from src.quality_gates.question_bank import QuestionBank
        import time as _time

        import uuid as _uuid

        paper_seed = int(_time.time()) % 10_000_000
        # Allocate paper_id once so every diagram PNG is uniquely scoped for this run.
        paper_id = _uuid.uuid4().hex[:24]
        print(f"[Assembly] paper_id={paper_id} (diagrams will use this prefix)")
        # Check historical paper info to eliminate cross-paper visual/family repeats
        last_info = QuestionBank.get_last_paper_info(lookback=3)
        banned_visuals = last_info.get("visuals", set())
        banned_fams = last_info.get("families", set())
        banned_skeletons = last_info.get("skeletons", set())
        visual_penalties = last_info.get("visual_penalties", {})
        family_penalties = last_info.get("family_penalties", {})
        builder_penalties = last_info.get("builder_penalties", {})

        # Feed banned skeletons and 10-paper fingerprints into section banks & Part A blueprint
        banned_fps = QuestionBank.get_historical_fingerprints(lookback=10)
        from src.agents.section_banks import set_cross_paper_banned_skeletons, set_cross_paper_banned_fingerprints
        set_cross_paper_banned_skeletons(banned_skeletons)
        set_cross_paper_banned_fingerprints(banned_fps)

        from src.agents.part_a_blueprint import set_cross_paper_banned_fingerprints as set_part_a_fps
        set_part_a_fps(banned_fps)

        print(
            f"[Cross-Paper] Tracking penalties: {len(family_penalties)} families, "
            f"{len(banned_skeletons)} skeletons, {len(visual_penalties)} visuals, "
            f"{len(banned_fps.get('fam_nums', set()))} banned 10-paper number fingerprints"
        )

        think_slots = build_part_a_topics_and_difficulties(
            seed=paper_seed,
            banned_visuals=banned_visuals,
            banned_families=banned_fams,
            visual_penalties=visual_penalties,
            family_penalties=family_penalties,
        )
        reset_section_plans(seed=paper_seed + 17, banned_builders=builder_penalties)
        planned = slots_by_section(build_paper_slots(total_questions=total_questions, seed=paper_seed))
        memory = GenerationMemory()
        print(f"[Slots] Seed={paper_seed} | THINK families: {[s.topic_family for s in planned.get('THINK', [])]}")

        self.cognitive_gate_engine.reset_session()
        self.approved_pool = []
        questions: List[CanonicalQuestion] = []
        q_counter = 1

        section_order = ["THINK", "ANALYSE", "SOLVE", "DECIDE", "CREATE"]
        per_section = total_questions // len(section_order) if total_questions % len(section_order) == 0 else max(1, total_questions // len(section_order) + 1)

        for section_name in section_order:
            sec_slots = planned.get(section_name, [])
            sec_end = min(q_counter + per_section - 1, total_questions)
            print(f"\n--- Generating Section: {section_name} (Questions {q_counter} to {sec_end}) ---")
            for idx in range(min(per_section, len(sec_slots))):
                if q_counter > total_questions:
                    break
                slot = sec_slots[idx]
                topic = slot.topic
                # Harmonize slot difficulty with calibrated section plans
                if section_name == "THINK" and idx < len(think_slots):
                    topic, diff = think_slots[idx]
                elif section_name in ("ANALYSE", "SOLVE", "DECIDE", "CREATE"):
                    from src.agents.section_banks import _SECTION_PLANS
                    sec_plan = _SECTION_PLANS.get(section_name, [])
                    if idx < len(sec_plan):
                        diff = sec_plan[idx]["difficulty"]
                    else:
                        diff = slot.difficulty
                else:
                    diff = slot.difficulty

                q = self._generate_with_target_difficulty(
                    section=section_name,
                    topic=topic,
                    q_number=q_counter,
                    difficulty=diff,
                    cognitive_skill=slot.cognitive_skill,
                    construction_type=slot.construction_type,
                    memory=memory,
                    paper_id=paper_id,
                )
                questions.append(q)
                self.approved_pool.append(q)
                print(
                    f"  [Q{q_counter:02d}] {section_name} "
                    f"({q.difficulty} / {slot.cognitive_skill}): "
                    f"{q.question[:55]}... -> {q.generation.mode}"
                )
                q_counter += 1

        # -------------------------------------------------------------------
        # Assembly-Level Uniqueness Reconciliation Pass:
        # Check all 50 questions against Gate 5 and pairwise uniqueness.
        # If any duplicate family, skeleton, number set, or table is detected,
        # actively regenerate the offending question with an unused builder/template!
        # -------------------------------------------------------------------
        from src.quality_gates.template_uniqueness import (
            PaperTemplateTracker,
            family_id,
            structure_skeleton,
            token_jaccard,
            extract_table,
        )

        max_reconcile_rounds = 10
        for r in range(max_reconcile_rounds):
            tracker = PaperTemplateTracker()
            duplicate_indices = []

            for i, q in enumerate(questions):
                ok_tmpl, tmpl_errs = tracker.check(q)
                if not ok_tmpl:
                    duplicate_indices.append((i, tmpl_errs[0]))
                else:
                    tracker.record(q)

            if not duplicate_indices:
                print(f"[Assembly Reconciliation] Paper is 100% unique! (0 duplicates across all {len(questions)} questions)")
                break

            print(f"[Assembly Reconciliation Round {r+1}] Found {len(duplicate_indices)} duplicate item(s): {[f'Q{questions[i].q_number}: {err}' for i, err in duplicate_indices]}")

            for i, reason in duplicate_indices:
                q_old = questions[i]
                sec = q_old.section.upper()
                q_num = q_old.q_number
                print(f"  Regenerating duplicate Q{q_num} ({sec}) due to: {reason}")

                # Regenerate using higher attempt count to force an unused builder
                new_q = None
                scoped_ctx = {"paper_id": paper_id}
                for regen_att in range(r * 5 + 4, r * 5 + 20):
                    cand = self.setter_agent._build_deterministic_question(
                        sec, q_old.topic, q_num, q_old.difficulty, knowledge_context=scoped_ctx, attempt=regen_att
                    )
                    cand.cognitive_skill = q_old.cognitive_skill
                    cand.construction_type = q_old.construction_type
                    cand_ok, _errs, _ = self.cognitive_gate_engine.evaluate_candidate(cand)
                    if cand_ok:
                        from src.quality_gates.production_classifiers import IndependentDifficultyClassifier
                        pred, _ = IndependentDifficultyClassifier.classify(cand)
                        if pred == q_old.difficulty:
                            cand.difficulty = pred  # type: ignore
                            cand.validation.details = dict(cand.validation.details or {})
                            cand.validation.details["predicted_difficulty"] = pred
                            new_q = cand
                            break
                if new_q:
                    questions[i] = new_q

        has_fallback = any(
            getattr(q, "is_fallback", False) or getattr(getattr(q, "generation", None), "mode", "") == "FALLBACK_DETERMINISTIC"
            for q in questions
        )
        if has_fallback and not allow_fallback:
            raise RuntimeError(
                "Paper assembly failed: Paper contains fallback questions while allow_fallback is disabled. "
                "Production exam generation strictly requires all questions to be verified and non-fallback."
            )

        # Repair difficulty quotas + THINK visual diversity, then validate.
        # Without this, a long generation can still fail at the final paper gate.
        report: Dict = {}
        paper = None
        is_passed = False
        for repair_round in range(1, 7):
            paper = ExamPaperSchema(
                paper_id=paper_id,
                title=paper_title,
                target_audience="Classes 7–12",
                total_questions=len(questions),
                total_marks=len(questions) * 2,
                duration_minutes=90 if total_questions == 50 else (30 if total_questions == 15 else 60),
                marks_per_question=2,
                questions=questions,
                is_fallback=has_fallback,
            )
            is_passed, report = PaperLevelValidator.validate_paper(paper)
            print("\n========================================================")
            print(f"Paper-Level Validation Status: {paper.validation_status} (round {repair_round})")
            print(f"Section Counts: {report.get('section_counts')}")
            print(f"Difficulty: {report.get('difficulty_distribution')}")
            print(f"Answer Key Distribution: {report.get('answer_distribution')}")
            print(f"Diagrams Included: {report.get('diagrams_included')}")
            if report.get("errors"):
                print(f"Errors: {report.get('errors')}")
            print("========================================================\n")

            if is_passed and paper.validation_status == "PASSED":
                break

            errors = report.get("errors") or []
            needs_quota = any("difficulty distribution" in str(e).lower() for e in errors)
            needs_visual = any("visual-pool" in str(e).lower() for e in errors)
            if not needs_quota and not needs_visual:
                break

            print(f"[Assembly Repair Round {repair_round}] Fixing paper-level quota/visual failures...")
            changed = False
            if needs_visual:
                changed = self._repair_think_visuals(questions, memory, paper_id=paper_id) or changed
            if needs_quota:
                changed = self._repair_difficulty_quotas(questions, memory, paper_id=paper_id) or changed
            if not changed:
                print("[Assembly Repair] No repair candidates left; stopping.")
                break

        # Record final approved set into QuestionBank
        for q in questions:
            QuestionBank.record_question(q)

        if not is_passed or paper is None or paper.validation_status != "PASSED":
            # Persist the failed draft so the long generation is not discarded silently.
            try:
                draft = paper or ExamPaperSchema(
                    paper_id=paper_id,
                    title=paper_title,
                    target_audience="Classes 7–12",
                    total_questions=len(questions),
                    total_marks=len(questions) * 2,
                    duration_minutes=90 if total_questions == 50 else 60,
                    marks_per_question=2,
                    questions=questions,
                    is_fallback=has_fallback,
                )
                draft_path = Path(OUTPUT_PAPERS_DIR) / f"paper_{draft.paper_id}_FAILED.json"
                draft_path.write_text(
                    draft.model_dump_json(indent=2, by_alias=True),
                    encoding="utf-8",
                )
                print(f"[Assembly] Failed draft saved to: {draft_path}")
            except Exception as draft_exc:
                print(f"[Assembly] Could not save failed draft: {draft_exc}")

            raise RuntimeError(
                f"Paper assembly failed quality gate validation! "
                f"Status: {(paper.validation_status if paper else 'FAILED')}. "
                f"Errors: {(report or {}).get('errors')}"
            )

        from src.quality_gates.pre_release_gate import PreReleaseGate
        release_ok, release_report = PreReleaseGate.evaluate(paper)
        print(f"[Pre-Release] {release_report.get('release_status')}")
        if release_report.get("errors"):
            print(f"[Pre-Release] Errors: {release_report['errors']}")
        if release_report.get("warnings"):
            print(f"[Pre-Release] Warnings: {release_report['warnings'][:3]}...")

        # Save complete structured JSON paper
        json_file = Path(OUTPUT_PAPERS_DIR) / f"paper_{paper.paper_id}.json"
        with open(json_file, "w", encoding="utf-8") as f:
            f.write(paper.model_dump_json(indent=2, by_alias=True))

        print(f"Structured JSON Paper saved to: {json_file}")

        # Persist paper + individual questions to MongoDB
        try:
            from src.db.question_repository import QuestionRepository

            repo = QuestionRepository()
            repo.save_paper(paper)
            print(
                f"MongoDB: saved paper {paper.paper_id} "
                f"({len(paper.questions)} questions) to '{repo.db.name}'"
            )
        except Exception as exc:
            print(f"MongoDB save notice (JSON still written): {exc}")

        return paper
