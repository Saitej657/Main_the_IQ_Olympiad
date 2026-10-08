import json
from src.quality_gates.question_bank import QuestionBank

with open("output_papers/paper_fd551cb31630449dbf71a7db.json", encoding="utf-8") as f:
    d = json.load(f)

banned = QuestionBank.get_historical_fingerprints(lookback=10)

exact_stems = []
fam_num_colls = []

for q in d["questions"]:
    stem = q.get("question") or q.get("stem", "")
    fam, nums, names = QuestionBank.extract_fingerprint(stem)
    stem_norm = " ".join(stem.lower().split()[:16])
    if stem_norm in banned["exact_stems"]:
        exact_stems.append((q.get("q_number"), stem[:60]))
    if nums and (fam, nums) in banned["fam_nums"]:
        fam_num_colls.append((q.get("q_number"), fam, nums))

print("=== AUDIT OF paper_fd551cb31630449dbf71a7db.json ===")
print(f"Exact stem collisions with past 10 papers: {len(exact_stems)}")
for c in exact_stems:
    print("  Stem collision:", c)

print(f"Family + numbers collisions with past 10 papers: {len(fam_num_colls)}")
for c in fam_num_colls:
    print("  Fam+Num collision:", c)

# Check all 14 user-reported items explicitly:
user_patterns = [
    ("GCD LCM (12, 18)", ["gcd", "12", "18"]),
    ("Profit ₹250 -> ₹287", ["250", "287"]),
    ("7¹⁰ mod 4", ["7^10", "7¹⁰"]),
    ("8 km at 6 km/h", ["8 km", "6 km/h"]),
    ("Prime gap 47 and 53", ["47", "53"]),
    ("Isosceles (Angle A = Angle B)", ["isosceles", "angle a"]),
    ("Latin square 1 2 3", ["latin square", "1 2 3"]),
    ("Digits 1, 2, 7 -> 594", ["594", "1, 2, 7"]),
    ("Partition {2, 4, 5, 7, 8}", ["2, 4, 5, 7, 8"]),
    ("Grid path barrier at (1, 1)", ["barrier", "(1, 1)"]),
    ("Monday + 10 days", ["monday", "10 days"]),
    ("Boat 12 km/h, 2 km/h, 42 km", ["boat", "12 km/h", "42"]),
    ("Printers 5 h and 20 h", ["printers", "5 h", "20 h"]),
    ("A number plus 7 equals twice", ["plus 7", "twice"]),
]

found = 0
for label, kws in user_patterns:
    match = False
    for q in d["questions"]:
        s = (q.get("question") or q.get("stem", "")).lower()
        if all(kw.lower() in s for kw in kws):
            print(f"  [REPEAT DETECTED] {label}: Q{q.get('q_number')}")
            match = True
            found += 1
    if not match:
        print(f"  [CLEAN - ZERO REPEATS] {label}")

print(f"\nTotal repeats of user-flagged questions: {found} / 14")
