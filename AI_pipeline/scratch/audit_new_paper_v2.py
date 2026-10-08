import json
from pathlib import Path
from src.quality_gates.question_bank import QuestionBank

new_paper_path = Path("output_papers/paper_e2635fbf5a33489a98b5f63b.json")
with open(new_paper_path, "r", encoding="utf-8") as f:
    new_paper = json.load(f)

new_questions = new_paper.get("questions", [])
print(f"Total questions in new paper: {len(new_questions)}")

banned_fps = QuestionBank.get_historical_fingerprints(lookback=10)
print(f"Historical pools: {len(banned_fps['exact_stems'])} stems, {len(banned_fps['fam_nums'])} fam_nums, {len(banned_fps['pure_nums'])} pure_nums")

stem_collisions = []
fam_num_collisions = []

for q in new_questions:
    qnum = q.get("q_number") or q.get("question_number", "?")
    stem = q.get("question") or q.get("stem", "")
    fam = q.get("family", "") or q.get("topic", "")
    fp = QuestionBank.extract_fingerprint(stem, fam)
    
    fam_fp, nums, names = fp
    fam = fam or fam_fp
    
    # Check stem
    stem_norm = " ".join(stem.lower().split()[:16])
    if stem_norm in banned_fps["exact_stems"]:
        stem_collisions.append((qnum, fam, stem[:60]))
        
    fam_num_key = (fam, nums)
    if nums and fam_num_key in banned_fps["fam_nums"]:
        fam_num_collisions.append((qnum, fam, nums))

print(f"Exact stem collisions: {len(stem_collisions)}")
for c in stem_collisions:
    print("  Stem collision:", c)

print(f"Family + Numbers collisions: {len(fam_num_collisions)}")
for c in fam_num_collisions:
    print("  Fam+Num collision:", c)

print("\n--- USER REPORTED QUESTIONS AUDIT ---")
user_patterns = [
    ("GCD LCM", ["gcd", "lcm"]),
    ("Profit ₹250", ["profit", "250", "287"]),
    ("7^10 mod 4", ["7^10", "7¹⁰", "mod 4"]),
    ("8 km at 6 km/h", ["8 km", "6 km/h", "8/6"]),
    ("Prime gap 47 and 53", ["47", "53"]),
    ("Isosceles Angle A = B", ["isosceles", "angle a"]),
    ("Latin square 1 2 3", ["latin square", "1 2 3"]),
    ("Digits 1, 2, 7 -> 594", ["594", "1, 2, 7"]),
    ("Partition {2, 4, 5, 7, 8}", ["2, 4, 5, 7, 8"]),
    ("Grid path barrier at (1, 1)", ["barrier", "(1, 1)"]),
    ("Monday + 10 days", ["monday", "10 days"]),
    ("Boat 12 km/h, 2 km/h, 42 km", ["boat", "12 km/h", "42"]),
    ("Printers 5 h and 20 h", ["printers", "5 h", "20 h"]),
    ("A number plus 7 equals twice", ["number plus 7", "twice the number"]),
]

found_repeats = 0
for label, keywords in user_patterns:
    matched = False
    for q in new_questions:
        s = (q.get("question") or q.get("stem", "")).lower()
        if all(kw.lower() in s for kw in keywords):
            print(f"  [FOUND REPEAT] {label}: Q{q.get('q_number')} -> {s[:100]}")
            matched = True
            found_repeats += 1
    if not matched:
        print(f"  [CLEAN] {label} -> NOT in this paper!")

print(f"\nTotal User-Flagged Exact Repeats Found: {found_repeats}/14")

print("\n--- DIFFICULTY AND QUALITY GATES CHECK ---")
diff_counts = {}
for q in new_questions:
    d = q.get("difficulty", "unknown")
    diff_counts[d] = diff_counts.get(d, 0) + 1
print(f"Difficulty counts: {diff_counts}")

print("\n--- ARCHETYPE UNIQUENESS IN SECTIONS ---")
from src.agents.section_banks import BUILDER_ARCHETYPES
builders_used = [q.get("family") for q in new_questions]
print(f"Total questions: {len(builders_used)}, Unique families: {len(set(builders_used))}")

