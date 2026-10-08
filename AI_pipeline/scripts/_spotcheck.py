import json
from pathlib import Path

qs = json.loads(Path("output_papers/paper_08c9e418bf454cb69faa0621.json").read_text(encoding="utf-8"))["questions"]
for n in [1, 2, 12, 21, 28, 41, 44, 49, 50]:
    q = next(x for x in qs if x["q_number"] == n)
    print("=" * 60)
    print(f"Q{n} [{q['section']}/{q['difficulty']}] key={q['correct_answer']}")
    print((q["question"] or "")[:300].replace("\n", " | "))
    print("opts:", q["options"])
    print("verif:", (q["verification"] or "")[:220].replace("\n", " | "))
