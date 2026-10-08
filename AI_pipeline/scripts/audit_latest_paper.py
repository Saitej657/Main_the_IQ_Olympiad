"""Independent production audit of the latest generated paper."""
from __future__ import annotations

import json
import re
from collections import Counter, defaultdict
from pathlib import Path

from src.quality_gates.gate2_solvability import Gate2SolvabilityValidator
from src.quality_gates.gate3_options import Gate3OptionsValidator
from src.quality_gates.gate7_clarity import Gate7ClarityValidator
from src.quality_gates.independent_verifier import IndependentAnswerVerifier
from src.quality_gates.math_solver import SymPyMathSolver
from src.quality_gates.paper_validator import PaperLevelValidator
from src.quality_gates.production_classifiers import (
    DistractorSanityValidator,
    IndependentDifficultyClassifier,
    SectionBehaviorClassifier,
)
from src.schemas.question import ExamPaperSchema


def main() -> int:
    path = Path("output_papers/paper_08c9e418bf454cb69faa0621.json")
    paper = ExamPaperSchema.model_validate(json.loads(path.read_text(encoding="utf-8")))
    qs = paper.questions
    print(f"paper_id={paper.paper_id} n={len(qs)}")

    labels = Counter((q.difficulty or "").lower() for q in qs)
    preds = Counter()
    mismatches = []
    for q in qs:
        pred, _ = IndependentDifficultyClassifier.classify(q)
        preds[pred] += 1
        if pred != (q.difficulty or "").lower():
            mismatches.append((q.q_number, q.section, q.difficulty, pred))

    print("labels", dict(labels))
    print("fresh_classifier", dict(preds))
    print("label_vs_fresh_mismatches", len(mismatches))
    for row in mismatches[:20]:
        print(" ", row)

    issues: dict[str, list] = defaultdict(list)
    counts = {
        "solvability": 0,
        "options": 0,
        "independent_key": 0,
        "distractors": 0,
        "section": 0,
        "clarity": 0,
    }
    for q in qs:
        g2, e2 = Gate2SolvabilityValidator.validate(q)
        g3, e3 = Gate3OptionsValidator.validate(q)
        iv, eiv = IndependentAnswerVerifier.validate(q)
        ds, eds = DistractorSanityValidator.validate(q)
        sec, esec = SectionBehaviorClassifier.validate(q)
        g7, e7 = Gate7ClarityValidator.validate(q)
        arith_ok, arith_e = SymPyMathSolver.verify_arithmetic_equations(q.verification or "")

        if g2:
            counts["solvability"] += 1
        else:
            issues["solvability"].append((q.q_number, q.section, e2[:2]))
        if g3:
            counts["options"] += 1
        else:
            issues["options"].append((q.q_number, q.section, e3[:2]))
        if iv:
            counts["independent_key"] += 1
        else:
            issues["independent_key"].append((q.q_number, q.section, eiv[:2]))
        if ds:
            counts["distractors"] += 1
        else:
            issues["distractors"].append((q.q_number, q.section, eds[:2]))
        if sec:
            counts["section"] += 1
        else:
            issues["section"].append((q.q_number, q.section, esec[:2]))
        if g7:
            counts["clarity"] += 1
        else:
            issues["clarity"].append((q.q_number, q.section, e7[:2]))
        if not arith_ok:
            issues["arithmetic"].append((q.q_number, q.section, arith_e[:2]))

    print("\n=== PRODUCTION CHECKLIST ===")
    print(f"Solvable / Gate2:              {counts['solvability']}/50")
    print(f"Exactly-one / Gate3:           {counts['options']}/50")
    print(f"Independent answer-key:        {counts['independent_key']}/50")
    print(f"Distractor sanity (no absurd): {counts['distractors']}/50")
    print(f"Cognitive section classifier:  {counts['section']}/50")
    print(f"Clarity / ambiguity gate:      {counts['clarity']}/50")
    print(f"Verification arithmetic errs:  {len(issues['arithmetic'])}")
    print(f"Difficulty labels:             {dict(labels)} (target 13/25/12)")
    print(f"Fresh predicted difficulty:    {dict(preds)}")

    skels: dict[str, list[int]] = defaultdict(list)
    fps: dict[str, list[int]] = defaultdict(list)
    for q in qs:
        text = q.question or ""
        skel = re.sub(r"'[^']+'|\"[^\"]+\"", "<STR>", text)
        skel = re.sub(r"\b\d+(?:\.\d+)?\b", "<NUM>", skel)
        skel = re.sub(r"\s+", " ", skel).strip()
        skels[skel].append(q.q_number)
        fp = q.fingerprint or q.compute_fingerprint()
        fps[fp].append(q.q_number)

    dup_fp = {k: v for k, v in fps.items() if len(v) > 1}
    dup_skel = {k: v for k, v in skels.items() if len(v) > 1}
    print(f"\nExact fingerprint duplicates: {len(dup_fp)}")
    print(f"Parameter-swapped skeletons:  {len(dup_skel)}")
    for skel, nums in sorted(dup_skel.items(), key=lambda x: -len(x[1]))[:15]:
        print(f"  x{len(nums)} Q{nums}: {skel[:100]}")

    ok, report = PaperLevelValidator.validate_paper(paper)
    print(f"\nPaperLevelValidator: {'PASS' if ok else 'FAIL'}")
    for e in (report.get("errors") or [])[:12]:
        print(" ERR:", e)
    for w in (report.get("warnings") or [])[:8]:
        print(" WARN:", w)

    print("\n=== FAILURE DETAIL ===")
    for key in (
        "arithmetic",
        "solvability",
        "independent_key",
        "options",
        "distractors",
        "section",
        "clarity",
    ):
        rows = issues.get(key) or []
        if not rows:
            continue
        print(f"\n{key} ({len(rows)})")
        for row in rows[:8]:
            print(" ", row)

    # Verdict
    hard_fails = (
        len(issues["arithmetic"])
        + len(issues["solvability"])
        + len(issues["independent_key"])
        + len(issues["options"])
        + len(issues["distractors"])
    )
    soft_fails = len(issues["section"]) + len(issues["clarity"]) + len(dup_skel)
    print("\n=== VERDICT ===")
    print(f"hard_quality_failures={hard_fails} soft_or_diversity_issues={soft_fails}")
    if (
        labels.get("easy") == 13
        and labels.get("medium") == 25
        and labels.get("hard") == 12
        and hard_fails == 0
        and len(dup_fp) == 0
        and ok
    ):
        print("PRODUCTION_RELEASE: CONDITIONAL — mix + core math/options gates pass; review soft issues.")
    else:
        print("PRODUCTION_RELEASE: NO")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
