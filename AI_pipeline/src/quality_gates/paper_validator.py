from pathlib import Path
from typing import Tuple, List, Dict, Any
from src.schemas.question import ExamPaperSchema

class PaperLevelValidator:
    """
    Deterministic Paper-Level Quality Gate.
    Verifies complete exam paper criteria before publication:
    1. Exactly 50 questions
    2. Exactly 10 questions per section (THINK, ANALYSE, SOLVE, DECIDE, CREATE)
    3. All questions individually passed validation
    4. Unique fingerprints (no duplicates)
    5. Valid answer-key distribution across A, B, C, D
    6. Diagram existence and mapping for all diagram_required questions
    7. Difficulty balance
    """
    REQUIRED_SECTIONS = {"THINK": 10, "ANALYSE": 10, "SOLVE": 10, "DECIDE": 10, "CREATE": 10}

    @classmethod
    def validate_paper(cls, paper: ExamPaperSchema) -> Tuple[bool, Dict[str, Any]]:
        errors: List[str] = []
        warnings: List[str] = []
        questions = paper.questions
        expected_total = paper.total_questions if paper.total_questions > 0 else 50
        per_section = expected_total // 5 if expected_total % 5 == 0 else 10
        required_sections = {sec: per_section for sec in ["THINK", "ANALYSE", "SOLVE", "DECIDE", "CREATE"]}

        # 1. Total Question Count
        if len(questions) != expected_total:
            errors.append(f"Paper must have exactly {expected_total} questions, found {len(questions)}.")

        # 2. Section Distribution
        section_counts = {}
        for q in questions:
            sec = q.section.upper()
            section_counts[sec] = section_counts.get(sec, 0) + 1

        for sec, expected in required_sections.items():
            actual = section_counts.get(sec, 0)
            if actual != expected:
                errors.append(f"Section {sec} has {actual} questions, expected exactly {expected}.")

        # 3. Individual Question Validations
        unvalidated = []
        for q in questions:
            if q.validation.cognitive_validation == "FAIL":
                errors.append(f"Question {q.question_id} has failed cognitive validation.")
            if q.validation.math == "FAIL":
                errors.append(f"Question {q.question_id} has failed independent math solver.")
            if q.validation.answer_key_integrity != "PASS":
                errors.append(f"Question {q.question_id} has failed answer-key integrity.")

        # 4. Fingerprint uniqueness + one template / one number-set per paper
        from src.quality_gates.template_uniqueness import (
            family_id,
            number_signature,
            structure_skeleton,
            token_jaccard,
            extract_table,
        )

        fingerprints = set()
        template_skeletons: Dict[str, int] = {}
        families: Dict[str, int] = {}
        number_sets: Dict[tuple, int] = {}
        skeletons_in_order: List[str] = []
        table_snippets: Dict[str, int] = {}
        chart_snippets: Dict[str, int] = {}

        for q in questions:
            fp = q.fingerprint or q.compute_fingerprint()
            if fp in fingerprints:
                errors.append(f"Duplicate question detected in paper: {q.question_id}")
            fingerprints.add(fp)

            raw_text = q.question or ""
            skel = structure_skeleton(raw_text)
            skeletons_in_order.append(skel)
            if skel:
                template_skeletons[skel] = template_skeletons.get(skel, 0) + 1
            fam = family_id(raw_text)
            if fam:
                families[fam] = families.get(fam, 0) + 1
            nums = number_signature(raw_text)
            if len(nums) >= 3:
                number_sets[nums] = number_sets.get(nums, 0) + 1

            tbl = extract_table(raw_text)
            if tbl:
                if tbl in table_snippets:
                    errors.append(
                        f"Questions {table_snippets[tbl]} and {q.q_number} reuse the exact same table. "
                        "Never reuse tables within a paper."
                    )
                else:
                    table_snippets[tbl] = q.q_number

            if q.diagram and isinstance(q.diagram.spec, dict):
                vals = q.diagram.spec.get("values")
                cats = q.diagram.spec.get("categories")
                if vals and cats:
                    chart_sig = f"{cats}|{vals}"
                    if chart_sig in chart_snippets:
                        errors.append(
                            f"Questions {chart_snippets[chart_sig]} and {q.q_number} reuse the exact same chart data. "
                            "Never reuse chart data within a paper."
                        )
                    else:
                        chart_snippets[chart_sig] = q.q_number

        for skel, count in template_skeletons.items():
            if count > 1:
                errors.append(
                    f"Structural duplicate template: {count} questions share the same reasoning structure "
                    f"('{skel[:75]}...'). One template per paper."
                )
        for fam, count in families.items():
            if count > 1:
                errors.append(
                    f"Template family '{fam}' appears {count} times. One template per paper."
                )
        for nums, count in number_sets.items():
            if count > 1:
                errors.append(
                    f"Number set {nums} is reused {count} times. Never use the same numbers twice."
                )
        for i in range(len(skeletons_in_order)):
            for j in range(i + 1, len(skeletons_in_order)):
                a, b = skeletons_in_order[i], skeletons_in_order[j]
                if a and b and a != b and token_jaccard(a, b) >= 0.62:
                    errors.append(
                        f"Questions {questions[i].q_number} and {questions[j].q_number} are paraphrases "
                        f"of the same structure (Jaccard {token_jaccard(a, b):.2f} ≥ 0.62). "
                        f"One template per paper."
                    )

        # 5. Diagram Verification & Semantic Consistency Gate
        diagram_count = 0
        from src.diagrams.generator import DiagramGenerator
        for q in questions:
            if q.diagram_required:
                diagram_count += 1
                if not q.diagram or not q.diagram.file_path:
                    errors.append(f"Question {q.question_id} requires a diagram, but diagram file path is missing.")
                else:
                    d_path = Path(q.diagram.file_path)
                    if not d_path.exists():
                        errors.append(f"Question {q.question_id} diagram file not found on disk: {d_path}")
                    else:
                        is_match, mismatch_reason = DiagramGenerator.verify_chart_matches_question(
                            q.question, q.diagram, options=q.options, section=q.section
                        )
                        if not is_match:
                            errors.append(f"Question {q.question_id} chart semantic mismatch: {mismatch_reason}")

        # 5a. THINK stem/diagram/options coherence (all diagram questions)
        from src.quality_gates.think_visual_coherence import coherence_errors_for_paper
        from src.quality_gates.production_reliability import (
            coherence_errors_for_claim_dupes,
            validate_question_reliability,
        )

        errors.extend(coherence_errors_for_paper(questions))
        errors.extend(coherence_errors_for_claim_dupes(questions))
        for q in questions:
            ok_rel, rel_errs = validate_question_reliability(q)
            if not ok_rel:
                for e in rel_errs:
                    errors.append(f"Question {q.q_number} ({q.question_id}) reliability: {e}")

        # 5b. Part A (THINK): exactly 3 distinct visual-pool diagram types
        VISUAL_POOL_KINDS = {
            "arrow_series", "counting_figures", "matchstick", "paper_fold",
            "mirror_clock", "painted_cube", "dice_views", "odd_one_out",
            "mirror_arrow", "cube_stacking",
        }
        think_visual_kinds = []
        for q in questions:
            if (q.section or "").upper() != "THINK":
                continue
            kind = None
            if q.diagram and isinstance(q.diagram.spec, dict):
                kind = str(q.diagram.spec.get("kind", "")).lower()
            if kind in VISUAL_POOL_KINDS:
                think_visual_kinds.append(kind)
        if section_counts.get("THINK", 0) == per_section:
            distinct = set(think_visual_kinds)
            if len(distinct) < 3:
                errors.append(
                    f"Part A (THINK) must contain at least 3 distinct visual-pool diagram types, found "
                    f"{len(distinct)} unique (kinds={think_visual_kinds})."
                )

        # 6. Answer Key Distribution & Cycle Pattern Gate
        answer_dist = {"A": 0, "B": 0, "C": 0, "D": 0}
        ans_sequence = []
        for q in questions:
            ans = q.correct_answer.upper()
            ans_sequence.append(ans)
            if ans in answer_dist:
                answer_dist[ans] += 1
            else:
                errors.append(f"Invalid answer option '{ans}' in question {q.question_id}")

        # Cycle pattern check: Detect repeating periodic sequences (e.g. A, B, C, D, A, B, C, D...)
        if len(ans_sequence) >= 12:
            # Check period 4
            p4_matches = sum(1 for i in range(len(ans_sequence) - 4) if ans_sequence[i] == ans_sequence[i+4])
            if p4_matches / (len(ans_sequence) - 4) > 0.65:
                errors.append("Predictable answer cycle detected: answers follow a repeating 4-step sequence (e.g. A->B->C->D). Options must be randomly shuffled.")
            # Check period 2
            p2_matches = sum(1 for i in range(len(ans_sequence) - 2) if ans_sequence[i] == ans_sequence[i+2])
            if p2_matches / (len(ans_sequence) - 2) > 0.70:
                errors.append("Predictable answer cycle detected: answers follow a repeating 2-step sequence. Options must be randomly shuffled.")

        # Ensure no single option dominates > 45% of the paper
        max_opt_allowed = max(5, int(len(questions) * 0.45)) if len(questions) > 10 else len(questions)
        for opt, count in answer_dist.items():
            if count > max_opt_allowed:
                warnings.append(f"Option {opt} appears {count} times (>{max_opt_allowed}), consider rebalancing options.")

        # 7. Difficulty Distribution — author labels AND independent predicted difficulty
        from src.agents.generation_slots import PAPER_DIFFICULTY_50, SECTION_DIFFICULTY_50
        from src.quality_gates.production_classifiers import IndependentDifficultyClassifier

        diff_counts = {"easy": 0, "medium": 0, "hard": 0}
        pred_counts = {"easy": 0, "medium": 0, "hard": 0}
        sec_diff_counts = {sec: {"easy": 0, "medium": 0, "hard": 0} for sec in section_counts}
        for q in questions:
            diff = (q.difficulty or "medium").lower()
            diff_counts[diff] = diff_counts.get(diff, 0) + 1
            sec = q.section
            if sec in sec_diff_counts:
                sec_diff_counts[sec][diff] = sec_diff_counts[sec].get(diff, 0) + 1
            # Prefer gate-persisted prediction; else classify now
            pred = (q.validation.details or {}).get("predicted_difficulty")
            if pred not in ("easy", "medium", "hard"):
                pred, _ = IndependentDifficultyClassifier.classify(q)
                q.validation.details = dict(q.validation.details or {})
                q.validation.details["predicted_difficulty"] = pred
            pred_counts[pred] = pred_counts.get(pred, 0) + 1
            # Label must match independent prediction (production gate)
            if pred != diff:
                errors.append(
                    f"Question {q.question_id} (Q{q.q_number}): label={diff} but predicted={pred}. "
                    f"Difficulty must be set from the independent classifier, not metadata alone."
                )

        # Hard validation rule for production 50-question paper: 13 Easy / 25 Medium / 12 Hard
        if len(questions) == 50:
            te, tm, th = PAPER_DIFFICULTY_50["easy"], PAPER_DIFFICULTY_50["medium"], PAPER_DIFFICULTY_50["hard"]
            if (
                diff_counts.get("easy", 0) != te
                or diff_counts.get("medium", 0) != tm
                or diff_counts.get("hard", 0) != th
            ):
                errors.append(
                    f"Paper difficulty distribution violation (PAPER_VALIDATION_FAIL): "
                    f"Expected exactly {te} Easy, {tm} Medium, {th} Hard for entire paper. "
                    f"Got {diff_counts.get('easy', 0)} Easy, {diff_counts.get('medium', 0)} Medium, {diff_counts.get('hard', 0)} Hard."
                )
            if (
                pred_counts.get("easy", 0) != te
                or pred_counts.get("medium", 0) != tm
                or pred_counts.get("hard", 0) != th
            ):
                errors.append(
                    f"Predicted-difficulty distribution violation (PAPER_VALIDATION_FAIL): "
                    f"Independent classifier must yield {te} Easy / {tm} Medium / {th} Hard. "
                    f"Got {pred_counts.get('easy', 0)} Easy, {pred_counts.get('medium', 0)} Medium, "
                    f"{pred_counts.get('hard', 0)} Hard. Regenerating labels alone is insufficient."
                )
            for sec, (e, m, h) in SECTION_DIFFICULTY_50.items():
                counts = sec_diff_counts.get(sec, {})
                if counts.get("easy", 0) != e or counts.get("medium", 0) != m or counts.get("hard", 0) != h:
                    errors.append(
                        f"Section '{sec}' difficulty distribution violation (PAPER_VALIDATION_FAIL): "
                        f"Expected exactly {e} Easy, {m} Medium, {h} Hard. "
                        f"Got {counts.get('easy', 0)} Easy, {counts.get('medium', 0)} Medium, {counts.get('hard', 0)} Hard."
                    )
        elif len(questions) == 15:
            if diff_counts.get("easy", 0) != 4 or diff_counts.get("medium", 0) != 7 or diff_counts.get("hard", 0) != 4:
                errors.append(
                    f"Paper difficulty distribution violation (15Q testing): "
                    f"Expected exactly 4 Easy, 7 Medium, 4 Hard for entire paper. "
                    f"Got {diff_counts.get('easy', 0)} Easy, {diff_counts.get('medium', 0)} Medium, {diff_counts.get('hard', 0)} Hard."
                )
        elif len(questions) >= 5:
            if diff_counts.get("easy", 0) == len(questions):
                errors.append("Difficulty distribution violation: paper is entirely Easy.")

        is_passed = (len(errors) == 0)
        report = {
            "passed": is_passed,
            "total_questions": len(questions),
            "section_counts": section_counts,
            "difficulty_distribution": diff_counts,
            "predicted_difficulty_distribution": pred_counts,
            "answer_distribution": answer_dist,
            "diagrams_included": diagram_count,
            "errors": errors,
            "warnings": warnings
        }

        paper.validation_status = "PASSED" if is_passed else "FAILED"
        paper.validation_report = report
        paper.section_counts = section_counts
        paper.answer_key = {q.q_number: q.correct_answer for q in questions}

        return is_passed, report
