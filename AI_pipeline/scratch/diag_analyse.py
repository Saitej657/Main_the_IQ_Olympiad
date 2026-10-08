from collections import Counter

from src.agents.section_banks import get_section_spec, reset_section_plans
from src.quality_gates.production_classifiers import IndependentDifficultyClassifier
from src.quality_gates.template_uniqueness import PaperTemplateTracker, family_id
from src.schemas.question import CanonicalQuestion


def main() -> None:
    reset_section_plans(seed=99)
    tr = PaperTemplateTracker()
    c = Counter()
    for i in range(10):
        s = get_section_spec("ANALYSE", i)
        q = CanonicalQuestion(
            question_id="x",
            section="ANALYSE",
            question=s["question"],
            options=s["options"],
            correct_answer=s["correct_answer"],
            verification=s["verification"],
            difficulty=s["difficulty"],
        )
        pred, _ = IndependentDifficultyClassifier.classify(q)
        c[pred] += 1
        ok, errs = tr.check(q)
        mark = "OK" if ok else "DUP"
        print(
            f"{mark} label={s['difficulty']} pred={pred} fam={family_id(s['question'])} "
            f"{s['topic'][:35]} | {s['question'][:55].replace(chr(10), ' ')}"
        )
        if not ok:
            print(" ", errs[0][:120])
        else:
            tr.record(q)
        if pred != s["difficulty"]:
            print("  MISMATCH")
    print("predicted", dict(c), "labels", Counter(get_section_spec("ANALYSE", i)["difficulty"] for i in range(10)))


if __name__ == "__main__":
    main()
