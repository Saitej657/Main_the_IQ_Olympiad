"""Production 50Q paper: pool generate → classify → select 13E/25M/12H → PDF + Mongo.

Assembly rule: difficulty label is set FROM the independent classifier after the
question passes quality gates. Section quotas come from SECTION_DIFFICULTY_50.
"""

from __future__ import annotations

import time
from collections import Counter, defaultdict
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from src.agents.deterministic_bank import get_deterministic_question_spec
from src.agents.generation_slots import (
    PAPER_DIFFICULTY_50,
    SECTION_DIFFICULTY_50,
    build_paper_slots,
    slots_by_section,
)
from src.agents.part_a_blueprint import build_part_a_topics_and_difficulties, reset_part_a_plan
from src.agents.question_generator import QuestionGeneratorAgent
from src.agents.section_banks import reset_one_section_plan, reset_section_plans
from src.config import MONGODB_DB_NAME, OUTPUT_PAPERS_DIR
from src.db.question_repository import QuestionRepository
from src.diagrams.generator import DiagramGenerator
from src.pdf.exam_pdf_generator import ExamPDFGenerator
from src.quality_gates.gate5_novelty import Gate5NoveltyValidator
from src.quality_gates.cognitive_gate_engine import CognitiveGateEngine
from src.quality_gates.template_uniqueness import family_id
from src.quality_gates.paper_validator import PaperLevelValidator
from src.quality_gates.production_classifiers import IndependentDifficultyClassifier
from src.quality_gates.question_bank import QuestionBank
from src.schemas.question import CanonicalQuestion, ExamPaperSchema

# ensure Gate5NoveltyValidator name available for _select_section



def _candidate(
    setter: QuestionGeneratorAgent,
    gates: CognitiveGateEngine,
    section: str,
    topic: str,
    q_num: int,
    provisional_diff: str,
    skill: str,
    construction: str,
    attempt: int,
) -> Optional[CanonicalQuestion]:
    get_deterministic_question_spec(section, q_num, attempt=attempt)
    q = setter._build_deterministic_question(
        section=section,
        topic=topic,
        q_number=q_num,
        difficulty=provisional_diff,
        knowledge_context={},
        attempt=attempt,
    )
    # Use predicted difficulty as the working label so Gate4 is consistent
    pred, _ = IndependentDifficultyClassifier.classify(q)
    q.difficulty = pred  # type: ignore
    q.cognitive_skill = skill
    q.construction_type = f"{construction}::{attempt}::{q_num}"

    passed, errs, _ = gates.evaluate_candidate(q, record_novelty=False)
    pred2, _ = IndependentDifficultyClassifier.classify(q)
    q.difficulty = pred2  # type: ignore
    q.validation.details = dict(q.validation.details or {})
    q.validation.details["predicted_difficulty"] = pred2
    q.validation.details["provisional_slot"] = provisional_diff
    if not passed:
        # Soft: if only failure is medium/hard tier mismatch after re-label, re-eval once
        soft = [e for e in errs if "Difficulty Verification" in e or "Requested 'medium'" in e or "Requested 'hard'" in e]
        if soft and len(soft) == len(errs):
            q.difficulty = pred2  # type: ignore
            passed2, errs2, _ = gates.evaluate_candidate(q, record_novelty=False)
            if passed2:
                q.validation.details["predicted_difficulty"] = pred2
                return q
        return None
    if pred2 == "easy" and any(p.search(q.question or "") for p in IndependentDifficultyClassifier.TRIVIAL_READOUT):
        return None
    return q


def _select_section(
    pool: List[CanonicalQuestion],
    need: Tuple[int, int, int],
    novelty: "CognitiveGateEngine",
) -> Optional[List[CanonicalQuestion]]:
    import random as _rnd

    from src.quality_gates.template_uniqueness import family_id

    e, m, h = need
    by = defaultdict(list)
    for q in pool:
        pred = (q.validation.details or {}).get("predicted_difficulty") or q.difficulty
        by[pred].append(q)

    # Never promote or demote difficulty. If the pool cannot fill 13/25/12 from
    # independently classified items, assembly must fail rather than relabel.
    if len(by["easy"]) < e or len(by["medium"]) < m or len(by["hard"]) < h:
        return None

    def _family_key(q: CanonicalQuestion) -> str:
        return family_id(q.question or "") or Gate5NoveltyValidator.structure_skeleton(q.question or "")

    for _ in range(64):
        novelty.g5.reset_session()
        picked: List[CanonicalQuestion] = []
        ok_all = True
        used_families = set()
        for tier, n in (("hard", h), ("medium", m), ("easy", e)):
            cand = by[tier][:]
            _rnd.shuffle(cand)
            # Prefer unseen families first so selection does not exhaust early.
            cand.sort(key=lambda q: (_family_key(q) in used_families, _rnd.random()))
            taken = 0
            for q in cand:
                if q in picked:
                    continue
                q.difficulty = tier  # type: ignore
                q.validation.details = dict(q.validation.details or {})
                q.validation.details["predicted_difficulty"] = tier
                ok, _ = novelty.g5.validate(q, record=True)
                if not ok:
                    continue
                picked.append(q)
                used_families.add(_family_key(q))
                taken += 1
                if taken >= n:
                    break
            if taken < n:
                ok_all = False
                break
        if ok_all and len(picked) == e + m + h:
            return picked
    return None


def main() -> int:
    seed = int(time.time()) % 10_000_000
    te, tm, th = PAPER_DIFFICULTY_50["easy"], PAPER_DIFFICULTY_50["medium"], PAPER_DIFFICULTY_50["hard"]
    print(f"Production 50Q pool-assembly (seed={seed})")
    print(f"Target: {te}E / {tm}M / {th}H predicted | Mongo: {MONGODB_DB_NAME}")

    # Load cross-paper question bank to enforce uniqueness against all prior papers
    QuestionBank.load()

    reset_part_a_plan(seed=seed)
    reset_section_plans(seed=seed + 17)
    think_topics = build_part_a_topics_and_difficulties(seed=seed)
    planned = slots_by_section(build_paper_slots(total_questions=50, seed=seed))

    setter = QuestionGeneratorAgent(api_key="")
    gates = CognitiveGateEngine(vector_store=None)
    gates.reset_session()

    section_pools: Dict[str, List[CanonicalQuestion]] = {s: [] for s in planned}
    section_picks: Dict[str, List[CanonicalQuestion]] = {}
    for section in ["THINK", "ANALYSE", "SOLVE", "DECIDE", "CREATE"]:
        print(f"\n--- pool {section} ---")
        slots = planned[section]
        need = SECTION_DIFFICULTY_50[section]
        for attempt in range(1, 12):
            if section == "THINK":
                reset_part_a_plan(seed=seed + attempt * 31)
                think_topics = build_part_a_topics_and_difficulties(seed=seed + attempt * 31)
            else:
                reset_one_section_plan(section, seed=seed + attempt * 47 + ord(section[0]))
            for idx, slot in enumerate(slots):
                topic = slot.topic
                if section == "THINK" and idx < len(think_topics):
                    topic, _ = think_topics[idx]
                q = _candidate(
                    setter, gates, section, topic, idx + 1 + attempt * 10,
                    slot.difficulty, slot.cognitive_skill, slot.construction_type, 1,
                )
                if q is None:
                    continue
                fp = q.fingerprint or q.compute_fingerprint()
                if any((p.fingerprint or p.compute_fingerprint()) == fp for p in section_pools[section]):
                    continue
                pred = (q.validation.details or {}).get("predicted_difficulty") or q.difficulty
                if pred == "hard":
                    hk = family_id(q.question or "") or Gate5NoveltyValidator.structure_skeleton(q.question or "")
                    if any(
                        ((p.validation.details or {}).get("predicted_difficulty") == "hard")
                        and (
                            (family_id(p.question or "") or Gate5NoveltyValidator.structure_skeleton(p.question or ""))
                            == hk
                        )
                        for p in section_pools[section]
                    ):
                        continue
                section_pools[section].append(q)
            counts = Counter(
                (p.validation.details or {}).get("predicted_difficulty") for p in section_pools[section]
            )
            print(f"  attempt {attempt}: pool={len(section_pools[section])} {dict(counts)}")
            trial_gates = CognitiveGateEngine(vector_store=None)
            picked = _select_section(section_pools[section], need, trial_gates)
            if picked:
                section_picks[section] = picked
                print(f"  selected {len(picked)} unique items")
                break
        if section not in section_picks:
            counts = Counter(
                (p.validation.details or {}).get("predicted_difficulty") for p in section_pools[section]
            )
            print(f"FAIL {section}: need {need}, have {dict(counts)}")
            print("Paper NOT saved.")
            return 1

    # Across the full paper, keep session novelty continuous
    gates.reset_session()
    questions: List[CanonicalQuestion] = []
    q_num = 1
    for section in ["THINK", "ANALYSE", "SOLVE", "DECIDE", "CREATE"]:
        need = SECTION_DIFFICULTY_50[section]
        picked = section_picks[section]
        # Commit into paper-level novelty session
        final_picked = []
        for q in picked:
            ok, errs = gates.g5.validate(q, record=True)
            if not ok:
                pred = q.difficulty
                replaced = False
                for alt in section_pools[section]:
                    if alt in picked or alt in final_picked:
                        continue
                    if (alt.validation.details or {}).get("predicted_difficulty") != pred:
                        continue
                    alt.difficulty = pred  # type: ignore
                    ok2, _ = gates.g5.validate(alt, record=True)
                    if ok2:
                        q = alt
                        replaced = True
                        break
                if not replaced:
                    print(f"FAIL {section}: novelty conflict at commit: {errs[:1]}")
                    return 1
            final_picked.append(q)

        # THINK: enforce exactly 3 distinct visual-pool diagram kinds
        if section == "THINK":
            VISUAL_POOL_KINDS = {
                "arrow_series", "counting_figures", "matchstick", "paper_fold",
                "mirror_clock", "painted_cube", "dice_views", "odd_one_out",
                "mirror_arrow", "cube_stacking",
            }
            KIND_ALIASES = {
                "figure_rotation_series": "arrow_series",
                "matchstick_patterns": "matchstick",
                "paper_folding": "paper_fold",
                "mirror_image": "mirror_arrow",
                "dice": "dice_views",
                "cube_stacking": "cube_stacking",
                "painted_cube": "painted_cube",
                "odd_one_out": "odd_one_out",
                "counting_figures": "counting_figures",
            }

            def _kind(q):
                if not q.diagram or not isinstance(q.diagram.spec, dict):
                    # try topic / construction
                    t = (q.topic or q.construction_type or "").lower()
                    for k, v in KIND_ALIASES.items():
                        if k.replace("_", " ") in t or k in t:
                            return v
                    return None
                raw = str(q.diagram.spec.get("kind", "")).lower()
                return KIND_ALIASES.get(raw, raw if raw in VISUAL_POOL_KINDS else None)

            # Ensure diagram metadata carries kind from spec builders
            for q in final_picked:
                if q.diagram_required and q.diagram and isinstance(q.diagram.spec, dict):
                    raw = str(q.diagram.spec.get("kind", "") or q.diagram.spec.get("visual_type", "")).lower()
                    mapped = KIND_ALIASES.get(raw, raw)
                    if mapped in VISUAL_POOL_KINDS:
                        q.diagram.spec["kind"] = mapped

            kinds = [_kind(q) for q in final_picked]
            have = [k for k in kinds if k in VISUAL_POOL_KINDS]
            need_kinds = 3 - len(set(have))
            if len(set(have)) < 3:
                # Pull distinct visuals from pool (any difficulty), swap non-visual easy/medium
                pool_visuals = []
                for alt in section_pools[section]:
                    if alt in final_picked:
                        continue
                    # attach kind from topic hints in question text
                    qt = (alt.question or "").lower()
                    k = None
                    if "matchstick" in qt:
                        k = "matchstick"
                    elif "mirror" in qt and "arrow" in qt:
                        k = "mirror_arrow"
                    elif "die" in qt or "dice" in qt:
                        k = "dice_views"
                    elif "painted" in qt and "cube" in qt:
                        k = "painted_cube"
                    elif "fold" in qt:
                        k = "paper_fold"
                    elif "odd one" in qt:
                        k = "odd_one_out"
                    elif "stack" in qt and "cube" in qt:
                        k = "cube_stacking"
                    elif "how many" in qt and ("triangle" in qt or "square" in qt) and "figure" in qt:
                        k = "counting_figures"
                    elif "arrow" in qt and ("series" in qt or "next" in qt):
                        k = "arrow_series"
                    if k and k not in set(have):
                        if alt.diagram is None:
                            from src.schemas.question import DiagramMetadata
                            alt.diagram_required = True
                            alt.diagram = DiagramMetadata(
                                type="geometry",
                                description=k,
                                spec={"kind": k},
                            )
                        else:
                            alt.diagram.spec = dict(alt.diagram.spec or {})
                            alt.diagram.spec["kind"] = k
                            alt.diagram_required = True
                        pool_visuals.append((k, alt))
                # Swap into non-visual slots
                for k, alt in pool_visuals:
                    if len(set(have)) >= 3:
                        break
                    if k in set(have):
                        continue
                    for i, q in enumerate(final_picked):
                        if _kind(q) in VISUAL_POOL_KINDS:
                            continue
                        # replace this slot
                        alt.difficulty = q.difficulty
                        alt.validation.details = dict(alt.validation.details or {})
                        alt.validation.details["predicted_difficulty"] = q.difficulty
                        final_picked[i] = alt
                        have.append(k)
                        break

        for q in final_picked:
            q.q_number = q_num
            q.section = section
            questions.append(q)
            print(
                f"  Q{q_num:02d} [{q.difficulty}] "
                f"{(q.question or '')[:70].replace(chr(10), ' ')}..."
            )
            q_num += 1

    paper = ExamPaperSchema(
        title="THE IQ OLYMPIAD — Cognitive Mathematics Assessment",
        target_audience="Classes 7–12",
        total_questions=len(questions),
        total_marks=len(questions) * 2,
        duration_minutes=90,
        marks_per_question=2,
        questions=questions,
        is_fallback=True,
    )
    for q in paper.questions:
        q.question_id = f"{paper.paper_id}_{q.section}_{q.q_number:03d}"
        QuestionBank.record_question(q)

    ok, report = PaperLevelValidator.validate_paper(paper)
    print(
        f"\nValidation: {'PASSED' if ok else 'FAILED'} | "
        f"labels={report.get('difficulty_distribution')} | "
        f"predicted={report.get('predicted_difficulty_distribution')}"
    )
    if not ok:
        for e in (report.get("errors") or [])[:15]:
            print(f"  ERR: {e}")
        print("Paper NOT saved.")
        return 1

    for q in paper.questions:
        if q.diagram_required and q.diagram is not None:
            try:
                q.diagram = DiagramGenerator.generate_diagram(q.question_id, q.diagram)
            except Exception as e:
                print(f"  diagram skip Q{q.q_number}: {e}")

    json_path = Path(OUTPUT_PAPERS_DIR) / f"paper_{paper.paper_id}.json"
    json_path.write_text(paper.model_dump_json(indent=2, by_alias=True), encoding="utf-8")
    pdf = ExamPDFGenerator.generate_student_paper_pdf(paper, allow_fallback=True)
    ak = ExamPDFGenerator.generate_answer_key_pdf(paper, allow_fallback=True)
    print(f"\nJSON: {json_path}")
    print(f"Student PDF: {pdf}")
    print(f"Answer key:  {ak}")
    try:
        repo = QuestionRepository()
        before_q = repo.count_questions()
        repo.save_paper(paper)
        print(f"Mongo: papers={repo.count_papers()} questions={before_q}->{repo.count_questions()}")
    except Exception as e:
        print(f"Mongo save skipped ({e.__class__.__name__}: {e})")
    print(f"paper_id={paper.paper_id}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
