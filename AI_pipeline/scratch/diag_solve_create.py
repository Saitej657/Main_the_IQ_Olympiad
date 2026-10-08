from collections import Counter

from src.agents.section_banks import get_section_spec, reset_section_plans
from src.quality_gates.production_classifiers import IndependentDifficultyClassifier
from src.quality_gates.template_uniqueness import PaperTemplateTracker, family_id
from src.schemas.question import CanonicalQuestion


def check(sec: str, seed: int = 99) -> None:
    reset_section_plans(seed=seed)
    tr = PaperTemplateTracker()
    c = Counter()
    print(f"=== {sec} ===")
    for i in range(10):
        s = get_section_spec(sec, i)
        q = CanonicalQuestion(
            question_id="x",
            section=sec if sec != "CREATE" else "CREATE",
            question=s["question"],
            options=s["options"],
            correct_answer=s["correct_answer"],
            verification=s["verification"],
            difficulty=s["difficulty"],
        )
        pred, _ = IndependentDifficultyClassifier.classify(q)
        c[pred] += 1
        ok, errs = tr.check(q)
        mis = " MIS" if pred != s["difficulty"] else ""
        print(
            f"{'OK' if ok else 'DUP'} {s['difficulty']}->{pred}{mis} "
            f"fam={family_id(s['question'])} {s['topic'][:32]} | "
            f"{s['question'][:50].replace(chr(10), ' ')}"
        )
        if ok:
            tr.record(q)
        elif errs:
            print(" ", errs[0][:100])
    print("pred", dict(c), "labels", Counter(get_section_spec(sec, i)["difficulty"] for i in range(10)))


if __name__ == "__main__":
    check("SOLVE")
    check("CREATE")
