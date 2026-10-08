"""Reproduce THINK pool + selection failure."""
from collections import Counter, defaultdict

from src.agents.generation_slots import SECTION_DIFFICULTY_50, build_paper_slots, slots_by_section
from src.agents.part_a_blueprint import build_part_a_topics_and_difficulties, reset_part_a_plan
from src.agents.question_generator import QuestionGeneratorAgent
from src.agents.section_banks import reset_section_plans
from src.quality_gates.cognitive_gate_engine import CognitiveGateEngine
from src.quality_gates.production_classifiers import IndependentDifficultyClassifier
from src.quality_gates.question_bank import QuestionBank
from src.quality_gates.template_uniqueness import family_id, structure_skeleton
from src.schemas.question import CanonicalQuestion

# Import select from script
import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location(
    "gen", Path("scripts/generate_paper_to_mongo.py")
)
gen = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gen)


def main() -> None:
    seed = 600292
    QuestionBank.clear()
    reset_part_a_plan(seed=seed)
    reset_section_plans(seed=seed + 17)
    think_topics = build_part_a_topics_and_difficulties(seed=seed)
    planned = slots_by_section(build_paper_slots(total_questions=50, seed=seed))
    setter = QuestionGeneratorAgent(api_key="")
    gates = CognitiveGateEngine(vector_store=None)
    gates.reset_session()
    pool = []
    section = "THINK"
    slots = planned[section]
    for attempt in range(1, 8):
        for idx, slot in enumerate(slots):
            topic = slot.topic
            if idx < len(think_topics):
                topic, _ = think_topics[idx]
            q = gen._candidate(
                setter, gates, section, topic, idx + 1 + attempt * 10,
                slot.difficulty, slot.cognitive_skill, slot.construction_type, attempt,
            )
            if q is None:
                continue
            fp = q.fingerprint or q.compute_fingerprint()
            if any((p.fingerprint or p.compute_fingerprint()) == fp for p in pool):
                continue
            pool.append(q)
        counts = Counter((p.validation.details or {}).get("predicted_difficulty") for p in pool)
        print(f"attempt {attempt}: pool={len(pool)} {dict(counts)}")
        need = SECTION_DIFFICULTY_50[section]
        if (
            counts.get("easy", 0) >= need[0] + 1
            and counts.get("medium", 0) >= need[1] + 2
            and counts.get("hard", 0) >= need[2] + 1
        ):
            break

    by = defaultdict(list)
    for q in pool:
        pred = (q.validation.details or {}).get("predicted_difficulty") or q.difficulty
        by[pred].append(q)
    print("\nHARD families:")
    for q in by["hard"]:
        print(" ", family_id(q.question), structure_skeleton(q.question)[:80])
    print("MEDIUM families:", Counter(family_id(q.question) for q in by["medium"]))

    trial = CognitiveGateEngine(vector_store=None)
    picked = gen._select_section(pool, need, trial)
    print("select", None if picked is None else len(picked))
    if picked is None:
        # manual greedy diagnose
        trial.g5.reset_session()
        for tier, n in (("hard", need[2]), ("medium", need[1]), ("easy", need[0])):
            taken = 0
            for q in by[tier]:
                ok, errs = trial.g5.validate(q, record=True)
                if ok:
                    taken += 1
                    print(f"  take {tier}", family_id(q.question), (q.question or "")[:50].replace("\n", " "))
                    if taken >= n:
                        break
                else:
                    print(f"  skip {tier}", errs[0][:100] if errs else "")
            print(f"  {tier} taken {taken}/{n}")


if __name__ == "__main__":
    main()
