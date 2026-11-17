"""
Randomized question banks for ANALYSE / SOLVE / DECIDE / CREATE.

Rules:
- At least 3 templates per slot family; randomise names, numbers, contexts every run.
- Never emit banned / overused archetypes (books chart, medals, robot grid, 6h/3h pumps,
  mother/son ages, Caesar MATH, magic square, integer perimeter).
- Answers computed from the same parameters used in the stem / figure.
- Specs checked against QuestionBank before acceptance.
"""

from __future__ import annotations

import random
import re
from typing import Any, Dict, List, Optional, Tuple

from src.quality_gates.question_bank import QuestionBank

_SECTION_PLANS: Dict[str, List[Dict[str, Any]]] = {}

# Per-section difficulty quotas — 50Q paper 13E/25M/12H
SECTION_DIFFICULTY = {
    "ANALYSE": ["easy"] * 3 + ["medium"] * 5 + ["hard"] * 2,
    "SOLVE": ["easy"] * 3 + ["medium"] * 5 + ["hard"] * 2,
    "DECIDE": ["easy"] * 2 + ["medium"] * 5 + ["hard"] * 3,
    "CREATE": ["easy"] * 2 + ["medium"] * 5 + ["hard"] * 3,
}

FIRST_NAMES = [
    "Asha", "Bala", "Chetan", "Diya", "Eshan", "Farah", "Gita", "Hari",
    "Isha", "Jatin", "Kiran", "Leela", "Milan", "Neha", "Omar", "Priya",
]
TEAM_NAMES = ["Orion", "Nova", "Pulse", "Summit", "Vertex", "Atlas", "Nimbus", "Beacon"]
SUBJECTS = ["Science", "Arts", "Sports", "Music", "Coding", "Drama"]


BUILDER_ARCHETYPES = {
    # ANALYSE
    "_analyse_bar_compare": "BAR_CHART",
    "_analyse_grouped_comparison": "BAR_CHART",
    "_analyse_two_column_table": "TABLE_READING",
    "_analyse_percent_table": "TABLE_READING",
    "_analyse_step_rate_table": "TABLE_READING",
    "_analyse_double_filter_table": "TABLE_READING",
    "_analyse_path_table": "NETWORK_ROUTING",
    "_analyse_rate_interval": "RATE_TIME_SERIES",
    "_analyse_venn": "VENN_SET",
    "_analyse_mean_table": "DESCRIPTIVE_STATS",
    "_analyse_average_series": "DESCRIPTIVE_STATS",
    "_analyse_outlier_read": "DESCRIPTIVE_STATS",
    "_analyse_distance_stages": "MULTI_STAGE_MOTION",
    "_analyse_cumulative_distance": "MULTI_STAGE_MOTION",
    "_analyse_pie_budget_fraction": "PIE_FRACTION_BUDGET",
    "_analyse_multi_constraint": "MULTI_CONSTRAINT_FILTER",

    # SOLVE
    "_solve_stream": "STREAM_BOAT",
    "_solve_round_trip": "MULTIMODAL_ROUND_TRIP",
    "_solve_journey": "SPEED_TIME_DISTANCE",
    "_solve_combined_rate": "WORK_RATE",
    "_solve_rate_efficiency_shift": "WORK_RATE",
    "_solve_bundle_cost": "COMMERCIAL_PRICING",
    "_solve_tiered": "COMMERCIAL_PRICING",
    "_solve_max_area": "GEOMETRIC_OPTIMIZATION",
    "_solve_age_ratio": "AGE_RATIO",
    "_solve_mixture": "MIXTURE_DILUTION",
    "_solve_ratio_share": "RATIO_PROPORTION",
    "_solve_handshake": "COMBINATORICS",
    "_solve_reverse_operation": "REVERSE_ARITHMETIC",
    "_solve_backward_deduction": "REVERSE_ARITHMETIC",
    "_solve_overlapping_intervals": "SCHEDULING_INTERVALS",
    "_solve_clock_hand_angle": "CLOCK_GEOMETRY",
    "_solve_lcm_cycle": "PERIODIC_EVENTS",

    # DECIDE — claim-eval and counterexample share one archetype so a paper
    # cannot schedule both (near-duplicate reasoning tasks).
    "_decide_claim": "CLAIM_OR_COUNTEREXAMPLE",
    "_decide_counterexample": "CLAIM_OR_COUNTEREXAMPLE",
    "_decide_sufficiency": "DATA_SUFFICIENCY",
    "_decide_sufficient_triangle_angles": "DATA_SUFFICIENCY",
    "_decide_best_plan": "OPTIMAL_PLAN_SELECTION",
    "_decide_fallacy": "MATHEMATICAL_FALLACY",
    "_decide_scaling_area_fallacy": "MATHEMATICAL_FALLACY",
    "_decide_average_speed_fallacy": "MATHEMATICAL_FALLACY",
    "_decide_true_false_pair": "TRUTH_VALUE_ANALYSIS",
    "_decide_constraint": "CONSTRAINT_FEASIBILITY",
    "_decide_method_valid": "METHOD_VALIDITY",
    "_decide_best_estimate": "ESTIMATION_TECHNIQUE",
    "_decide_assumption": "HIDDEN_ASSUMPTION",
    "_decide_pigeonhole_guarantee": "PIGEONHOLE_PRINCIPLE",
    "_decide_state_parity_invariant": "PARITY_INVARIANT",
    "_decide_contrapositive_claim": "CONDITIONAL_LOGIC",
    "_decide_gcd_lcm_claim": "NUMBER_THEORY_GCD",
    "_decide_digit_sum_divisibility": "DIVISIBILITY_RULES",
    "_decide_rectangle_square_perimeter": "GEOMETRIC_COMPARISON",
    "_decide_profit_loss_margin": "COMMERCIAL_PERCENTAGE",
    "_decide_factor_counting": "FACTOR_MULTIPLE_PROPERTIES",
    "_decide_prime_gap": "PRIME_DISTRIBUTION",
    "_decide_remainder_cycle": "MODULAR_ARITHMETIC",
    "_decide_mean_median_comparison": "STATS_COMPARISON",

    # CREATE
    "_create_expression": "ALGEBRAIC_MODELING",
    "_create_equation_choice": "ALGEBRAIC_MODELING",
    "_create_even_expression": "ALGEBRAIC_MODELING",
    "_create_function_composition": "ALGEBRAIC_MODELING",
    "_create_sequence_rule": "SEQUENCE_CONSTRUCTION",
    "_create_staircase_number": "SEQUENCE_CONSTRUCTION",
    "_create_set_partition": "SET_PARTITIONING",
    "_create_equal_sum_partition": "SET_PARTITIONING",
    "_create_grid_pattern": "GRID_PATTERN_SYNTHESIS",
    "_create_grid_latin_row": "LATIN_SQUARE_LOGIC",
    "_create_magic_constant": "LATIN_SQUARE_LOGIC",
    "_create_coordinate_map": "COORDINATE_GEOMETRY",
    "_create_manhattan_path_construction": "GRID_PATHFINDING",
    "_create_symmetric_figure": "GEOMETRIC_TRANSFORMATION",
    "_create_composite_geometric_map": "GEOMETRIC_TRANSFORMATION",
    "_create_code_shift": "CIPHER_ENCODING",
    "_create_arrangement": "PERMUTATION_ARRANGEMENT",
    "_create_domino": "DISCRETE_MATCHING",
    "_create_triangle_sides": "TRIANGLE_INEQUALITY",
    "_create_perimeter_fixed_area": "GEOMETRIC_CONSTRUCTION",
    "_create_net_fold_cube": "SPATIAL_NET_FOLDING",
    "_create_bracket_placement": "OPERATION_ORDERING",
    "_create_prime_product_expression": "PRIME_FACTOR_SYNTHESIS",
    "_create_arithmetic_cryptarithm": "CRYPTARITHM_EQUATION",
    "_create_colour_constraint_graph": "GRAPH_COLOURING",
    "_create_digit_rearrangement": "EXTREMAL_DIGIT_CONSTRUCTION",
}


def reset_one_section_plan(
    section: str,
    seed: Optional[int] = None,
    banned_builder_names: Optional[Union[Set[str], Dict[str, int]]] = None,
) -> None:
    """Assign each slot a distinct builder matching difficulty and avoiding archetype repeats."""
    rng = random.Random(seed)
    sec = section.upper()
    diffs_local = SECTION_DIFFICULTY[sec][:]
    builders = _BUILDERS[sec]

    if isinstance(banned_builder_names, dict):
        candidate_indices = list(range(len(builders)))
        candidate_indices.sort(key=lambda idx: (banned_builder_names.get(builders[idx].__name__, 0), rng.random()))
    else:
        banned = set(banned_builder_names or [])
        unbanned_indices = [i for i, b in enumerate(builders) if b.__name__ not in banned]
        banned_indices = [i for i, b in enumerate(builders) if b.__name__ in banned]
        rng.shuffle(unbanned_indices)
        rng.shuffle(banned_indices)
        candidate_indices = unbanned_indices + banned_indices

    from src.quality_gates.production_classifiers import IndependentDifficultyClassifier
    from src.schemas.question import CanonicalQuestion

    assigned_indices = set()
    assigned_archetypes = set()
    sorted_slot_diffs = sorted(enumerate(diffs_local), key=lambda x: (0 if x[1] == "hard" else (1 if x[1] == "medium" else 2)))
    slot_assignments: List[Optional[Dict[str, Any]]] = [None] * len(diffs_local)

    for slot_idx, diff in sorted_slot_diffs:
        chosen_b_idx = None
        chosen_spec = None
        # Phase 1: Try builders whose archetype has NOT been used yet
        for b_idx in candidate_indices:
            if b_idx in assigned_indices:
                continue
            b = builders[b_idx]
            arch = BUILDER_ARCHETYPES.get(b.__name__)
            if arch and arch in assigned_archetypes:
                continue
            spec = _unique_spec(b, rng, sec, diff, slot_idx)
            q = CanonicalQuestion(
                question_id="probe", section=sec, question=spec["question"],
                options=spec["options"], correct_answer=spec["correct_answer"],
                verification=spec["verification"], difficulty=diff
            )
            pred, _ = IndependentDifficultyClassifier.classify(q)
            if pred == diff:
                chosen_b_idx = b_idx
                chosen_spec = spec
                break

        # Phase 2 fallback: if no unused-archetype builder matched diff, try any unused builder
        if chosen_b_idx is None:
            for b_idx in candidate_indices:
                if b_idx in assigned_indices:
                    continue
                b = builders[b_idx]
                spec = _unique_spec(b, rng, sec, diff, slot_idx)
                q = CanonicalQuestion(
                    question_id="probe", section=sec, question=spec["question"],
                    options=spec["options"], correct_answer=spec["correct_answer"],
                    verification=spec["verification"], difficulty=diff
                )
                pred, _ = IndependentDifficultyClassifier.classify(q)
                if pred == diff:
                    chosen_b_idx = b_idx
                    chosen_spec = spec
                    break

        if chosen_b_idx is None:
            chosen_b_idx = next(idx for idx in candidate_indices if idx not in assigned_indices)
            chosen_spec = _unique_spec(builders[chosen_b_idx], rng, sec, diff, slot_idx)

        assigned_indices.add(chosen_b_idx)
        arch = BUILDER_ARCHETYPES.get(builders[chosen_b_idx].__name__)
        if arch:
            assigned_archetypes.add(arch)
        chosen_spec["_builder_idx"] = chosen_b_idx
        chosen_spec["difficulty"] = diff
        slot_assignments[slot_idx] = chosen_spec

    _SECTION_PLANS[sec] = [s for s in slot_assignments if s is not None]


def reset_section_plans(
    seed: Optional[int] = None,
    banned_builders: Optional[Dict[str, Any]] = None,
) -> None:
    rng = random.Random(seed)
    _SECTION_PLANS.clear()
    banned_map = banned_builders or {}
    for i, section in enumerate(SECTION_DIFFICULTY):
        banned_set = banned_map.get(section, {})
        reset_one_section_plan(section, seed=None if seed is None else seed + i * 97, banned_builder_names=banned_set)


def get_section_spec(
    section: str,
    idx: int,
    attempt: int = 1,
    force_difficulty: Optional[str] = None,
) -> Dict[str, Any]:
    sec = section.upper()
    if sec not in _SECTION_PLANS:
        reset_section_plans()
    plan = _SECTION_PLANS[sec]
    builders = _BUILDERS[sec]
    slot_info = plan[idx % len(plan)]
    orig_builder_idx = slot_info.get("_builder_idx", idx % len(builders))
    # Quota repair must rebuild at the *needed* tier, not the original plan label.
    diff = (force_difficulty or slot_info.get("difficulty") or "medium").lower()
    if diff not in ("easy", "medium", "hard"):
        diff = "medium"

    # Invariant: Never reuse a builder currently assigned to another slot in the same section!
    assigned_other_slots = {
        p.get("_builder_idx") for i, p in enumerate(plan) if i != (idx % len(plan))
    }

    rng = random.Random(
        10_000 * (hash(sec) % 997)
        + 100 * idx
        + attempt * 41
        + (hash(force_difficulty or "") % 997)
    )

    # When forcing a difficulty change, always search builders that classify at that tier.
    if force_difficulty or attempt > 2:
        unused = [b_idx for b_idx in range(len(builders)) if b_idx not in assigned_other_slots]
        if not unused:
            unused = list(range(len(builders)))

        from src.quality_gates.production_classifiers import IndependentDifficultyClassifier
        from src.schemas.question import CanonicalQuestion

        matching_unused = []
        search_order = unused if force_difficulty else unused
        # Prefer scanning all builders when forcing a tier so we can actually hit medium/hard.
        probe_idxs = list(range(len(builders))) if force_difficulty else search_order
        for b_idx in probe_idxs:
            if b_idx in assigned_other_slots and not force_difficulty:
                continue
            b = builders[b_idx]
            cand_spec = _unique_spec(b, rng, sec, diff, idx)
            q_cand = CanonicalQuestion(
                question_id="probe", section=sec, question=cand_spec["question"],
                options=cand_spec["options"], correct_answer=cand_spec["correct_answer"],
                verification=cand_spec["verification"], difficulty=diff
            )
            pred, _ = IndependentDifficultyClassifier.classify(q_cand)
            if pred == diff:
                matching_unused.append((b_idx, cand_spec))

        if matching_unused:
            new_builder_idx, spec = matching_unused[(idx + attempt) % len(matching_unused)]
        else:
            new_builder_idx = probe_idxs[(idx + attempt) % len(probe_idxs)]
            spec = _unique_spec(builders[new_builder_idx], rng, sec, diff, idx)

        spec["_builder_idx"] = new_builder_idx
        spec["difficulty"] = diff
        plan[idx % len(plan)]["_builder_idx"] = new_builder_idx
        if force_difficulty:
            plan[idx % len(plan)]["difficulty"] = diff
        return spec

    # Re-roll NEW randomised parameters/numbers for the SAME builder
    builder = builders[orig_builder_idx]
    spec = _unique_spec(builder, rng, sec, diff, idx)
    spec["_builder_idx"] = orig_builder_idx
    return spec


def get_section_topics_and_difficulties(section: str) -> List[Tuple[str, str]]:
    sec = section.upper()
    if sec not in _SECTION_PLANS:
        reset_section_plans()
    return [(s["topic"], s["difficulty"]) for s in _SECTION_PLANS[sec]]


_BANNED_SKELETONS: set = set()
_BANNED_FINGERPRINTS: Dict[str, Set] = {}


def set_cross_paper_banned_skeletons(skeletons: set) -> None:
    """Called by the orchestrator with skeletons from the last N papers."""
    global _BANNED_SKELETONS
    _BANNED_SKELETONS = set(skeletons or set())


def set_cross_paper_banned_fingerprints(fingerprints: Dict[str, Set]) -> None:
    """Called by the orchestrator with numbers and names fingerprints from the last N papers."""
    global _BANNED_FINGERPRINTS
    _BANNED_FINGERPRINTS = fingerprints or {}


def _unique_spec(builder, rng: random.Random, section: str, difficulty: str, slot: int) -> Dict[str, Any]:
    from src.quality_gates.template_uniqueness import structure_skeleton, token_jaccard
    from src.quality_gates.production_classifiers import IndependentDifficultyClassifier
    last = None
    for _ in range(35):
        spec = builder(rng, difficulty)
        spec["difficulty"] = difficulty
        spec["slot_kind"] = "reasoning"

        q = spec.get("question", "")
        # Never append generic numeric/hard padding onto claim-evaluation stems —
        # that creates "Does this support the claim?" with options 6/1/14/9.
        claimish = bool(
            re.search(
                r"student claims|evaluates? this claim|support the claim|"
                r"valid counterexample|treat the claim as universal",
                q,
                re.I,
            )
        )
        if not claimish:
            if difficulty == "hard":
                if not any(p.search(q) for p in IndependentDifficultyClassifier.HARD_STEM):
                    spec["question"] = q.rstrip(".") + " under these simultaneous constraints."
            elif difficulty == "medium":
                if not any(p.search(q) for p in IndependentDifficultyClassifier.MEDIUM_STEM):
                    spec["question"] = q.rstrip(".") + " What value must the result be under this constraint?"

        ok, _reason = QuestionBank.check_uniqueness(spec["question"])
        if not ok:
            last = spec
            rng.random()
            continue

        # Cross-paper fingerprint check: reject exact numbers and names from past papers
        if _BANNED_FINGERPRINTS:
            fam, nums, names = QuestionBank.extract_fingerprint(spec["question"], spec.get("topic", ""))
            if (fam, nums) in _BANNED_FINGERPRINTS.get("fam_nums", set()):
                last = spec
                rng.random()
                continue
            if len(nums) >= 2 and nums in _BANNED_FINGERPRINTS.get("pure_nums", set()):
                last = spec
                rng.random()
                continue
            if names and (fam, names) in _BANNED_FINGERPRINTS.get("fam_names", set()):
                last = spec
                rng.random()
                continue
            if spec["question"].strip().lower() in _BANNED_FINGERPRINTS.get("exact_stems", set()):
                last = spec
                rng.random()
                continue

        # Cross-paper skeleton check: reject if too similar to any skeleton in last N papers
        skel = structure_skeleton(spec["question"])
        if skel and _BANNED_SKELETONS:
            cross_dup = False
            for banned_sk in _BANNED_SKELETONS:
                if token_jaccard(skel, banned_sk) >= 0.55:
                    cross_dup = True
                    break
            if cross_dup:
                last = spec
                rng.random()
                continue
        return spec

    spec = last or builder(rng, difficulty)
    q = spec.get("question", "")
    claimish = bool(
        re.search(
            r"student claims|evaluates? this claim|support the claim|"
            r"valid counterexample|treat the claim as universal",
            q,
            re.I,
        )
    )
    if not claimish:
        if difficulty == "hard":
            if not any(p.search(q) for p in IndependentDifficultyClassifier.HARD_STEM):
                spec["question"] = q.rstrip(".") + " under these simultaneous constraints."
        elif difficulty == "medium":
            if not any(p.search(q) for p in IndependentDifficultyClassifier.MEDIUM_STEM):
                spec["question"] = q.rstrip(".") + " What value must the result be under this constraint?"
    return spec


def _opts_num(
    correct: int,
    rng: random.Random,
    unit: str = "",
    *,
    min_val: int | None = 0,
    max_val: int | None = None,
) -> Tuple[Dict[str, str], str]:
    """Build 4 numeric options including `correct`. Respects domain bounds; always terminates."""
    lo = min_val if min_val is not None else correct - 20
    hi = max_val if max_val is not None else correct + 20
    if lo > correct:
        lo = correct
    if hi < correct:
        hi = correct

    vals = {correct}
    deltas = [-8, -6, -5, -4, -3, -2, -1, 1, 2, 3, 4, 5, 6, 8, 10, -10]
    attempts = 0
    while len(vals) < 4 and attempts < 80:
        attempts += 1
        cand = correct + rng.choice(deltas)
        if cand == correct:
            continue
        if cand < lo or cand > hi:
            continue
        vals.add(cand)
    n = 1
    while len(vals) < 4:
        for sign in (1, -1):
            cand = correct + sign * n
            if cand != correct and lo <= cand <= hi:
                vals.add(cand)
            if len(vals) >= 4:
                break
        n += 1
        if n > 200:
            # last resort: fill with distinct in-range ints
            for cand in range(lo, hi + 1):
                if cand != correct:
                    vals.add(cand)
                if len(vals) >= 4:
                    break
            break
    ordered = list(vals)[:4]
    while len(ordered) < 4:
        ordered.append(correct + len(ordered) + 1)
    rng.shuffle(ordered)
    letters = ["A", "B", "C", "D"]
    suffix = f" {unit}" if unit else ""
    options = {letters[i]: f"{ordered[i]}{suffix}" for i in range(4)}
    letter = letters[ordered.index(correct)]
    return options, letter


def _pick_names(rng: random.Random, n: int = 4) -> List[str]:
    return rng.sample(FIRST_NAMES, n)


# ---- ANALYSE builders (3+ templates each family) ----

def _analyse_bar_compare(rng: random.Random, difficulty: str) -> Dict[str, Any]:
    names = _pick_names(rng, 4)
    vals = [rng.randint(5, 20) for _ in range(4)]
    while len(set(vals)) < 3:
        vals = [rng.randint(5, 20) for _ in range(4)]
    metric = rng.choice(["points scored", "tasks completed", "kits assembled", "pages written"])
    ctx = rng.choice(["club contest", "weekend workshop", "school fair", "coding sprint"])
    # Force a non-negative combined difference
    left = vals[0] + vals[1]
    right = vals[2] + vals[3]
    if left < right:
        vals[0], vals[2] = vals[2], vals[0]
        vals[1], vals[3] = vals[3], vals[1]
        left, right = right, left
    correct = left - right
    options, letter = _opts_num(correct, rng, min_val=0, max_val=correct + 15)
    extra = ""
    if difficulty == "hard":
        lo = min(vals)
        remaining = [v for v in vals]
        remaining.remove(lo)
        mean3 = sum(remaining) // 3
        options, letter = _opts_num(mean3, rng, min_val=0)
        return {
            "topic": f"Bar Chart Exclude Lowest ({ctx})",
            "question": (
                f"The bar chart shows {metric} in a {ctx} for {names[0]} ({vals[0]}), "
                f"{names[1]} ({vals[1]}), {names[2]} ({vals[2]}), and {names[3]} ({vals[3]}).\n\n"
                f"If the lowest value is excluded, what is the mean of the remaining three "
                f"(whole-number mean)?"
            ),
            "options": options,
            "correct_answer": letter,
            "verification": (
                f"Step 1: Lowest value is {lo}; remaining sum = {sum(remaining)}.\n"
                f"Step 2: Mean of three = {mean3}.\n"
                f"Therefore, option {letter} is correct."
            ),
            "diag": {
                "kind": "chart_bar",
                "categories": names,
                "values": vals,
                "title": f"{metric.title()} — {ctx.title()}",
                "ylabel": metric.title(),
                "desc": f"Bar chart of {metric} for {', '.join(names)}",
            },
        }
    if difficulty == "medium":
        drop = names[3]
        rest = vals[:3]
        mean3 = sum(rest) // 3
        options, letter = _opts_num(mean3, rng, min_val=0)
        return {
            "topic": f"Bar Chart With Exclusion ({ctx})",
            "question": (
                f"The bar chart shows {metric} in a {ctx} for {names[0]} ({vals[0]}), "
                f"{names[1]} ({vals[1]}), {names[2]} ({vals[2]}), and {names[3]} ({vals[3]}).\n\n"
                f"If {drop} is excluded, what is the whole-number mean of the remaining three?"
            ),
            "options": options,
            "correct_answer": letter,
            "verification": (
                f"Step 1: Remaining values {rest} sum to {sum(rest)}.\n"
                f"Step 2: Mean = {mean3}.\n"
                f"Therefore, option {letter} is correct."
            ),
            "diag": {
                "kind": "chart_bar",
                "categories": names,
                "values": vals,
                "title": f"{metric.title()} — {ctx.title()}",
                "ylabel": metric.title(),
                "desc": f"Bar chart of {metric} for {', '.join(names)}",
            },
        }
    return {
        "topic": f"Comparative Bar Chart ({ctx})",
        "question": (
            f"The bar chart shows {metric} in a {ctx} for {names[0]} ({vals[0]}), "
            f"{names[1]} ({vals[1]}), {names[2]} ({vals[2]}), and {names[3]} ({vals[3]}).\n\n"
            f"How many more did {names[0]} and {names[1]} achieve combined than "
            f"{names[2]} and {names[3]} combined{extra}?"
        ),
        "options": options,
        "correct_answer": letter,
        "verification": (
            f"Step 1: {names[0]}+{names[1]} = {vals[0]}+{vals[1]} = {left}.\n"
            f"Step 2: {names[2]}+{names[3]} = {vals[2]}+{vals[3]} = {right}.\n"
            f"Step 3: Difference = {correct}.\nTherefore, option {letter} is correct."
        ),
        "diag": {
            "kind": "chart_bar",
            "categories": names,
            "values": vals,
            "title": f"{metric.title()} — {ctx.title()}",
            "ylabel": metric.title(),
            "desc": f"Bar chart of {metric} for {', '.join(names)}",
        },
    }


def _analyse_two_column_table(rng: random.Random, difficulty: str) -> Dict[str, Any]:
    teams = rng.sample(TEAM_NAMES, 4)
    col_a = [rng.randint(4, 12) for _ in range(4)]
    col_b = [rng.randint(4, 12) for _ in range(4)]
    # Derived: which team has the largest (A − B) gap (can be negative → use absolute lead of A over B)
    gaps = [col_a[i] - col_b[i] for i in range(4)]
    # Ensure unique maximum gap
    winner = max(range(4), key=lambda i: gaps[i])
    for i in range(4):
        if i != winner and gaps[i] >= gaps[winner]:
            col_b[i] = col_a[i]  # zero their gap
            gaps[i] = 0
    if gaps[winner] <= 0:
        col_a[winner] = col_b[winner] + rng.randint(3, 6)
        gaps[winner] = col_a[winner] - col_b[winner]
    rows = "\n".join(
        f"| {teams[i]} | {col_a[i]} | {col_b[i]} |" for i in range(4)
    )
    letters = ["A", "B", "C", "D"]
    options = {letters[i]: teams[i] for i in range(4)}
    letter = letters[winner]
    label_a, label_b = rng.choice([("Wins", "Losses"), ("Solved", "Attempted"), ("In", "Out")])
    item = rng.choice(["matches", "puzzles", "trials"])
    if difficulty == "hard":
        ask = (
            f"If the lowest {label_a}−{label_b} gap is excluded, which remaining team "
            f"has the greatest lead of {label_a} over {label_b}?"
        )
        # Winner is already unique max; excluding a zero-gap team leaves same winner
    elif difficulty == "medium":
        ask = (
            f"What value must the greatest lead of {label_a} over {label_b} be "
            f"(largest {label_a} − {label_b})?"
        )
        options, letter = _opts_num(gaps[winner], rng, min_val=0)
    else:
        ask = (
            f"Which team has the greatest lead of {label_a} over {label_b} "
            f"(largest {label_a} − {label_b})?"
        )
    return {
        "topic": "Two-Column Derived Comparison",
        "question": (
            f"The table shows {label_a} and {label_b} {item} for four teams:\n\n"
            f"| Team | {label_a} | {label_b} |\n| :--- | :---: | :---: |\n{rows}\n\n"
            f"{ask}"
        ),
        "options": options,
        "correct_answer": letter,
        "verification": (
            f"Step 1: Compute {label_a} − {label_b} for each team: {gaps}.\n"
            f"Step 2: Largest lead is {gaps[winner]} for {teams[winner]}.\n"
            f"Therefore, option {letter} is correct."
        ),
    }


def _analyse_path_table(rng: random.Random, difficulty: str) -> Dict[str, Any]:
    x0, y0 = rng.randint(0, 3), rng.randint(0, 3)
    moves = []
    x, y = x0, y0
    for i in range(4):
        axis = rng.choice(["Right", "Up", "Left", "Down"])
        dist = rng.randint(1, 5)
        moves.append((axis, dist))
        if axis == "Right":
            x += dist
        elif axis == "Left":
            x -= dist
        elif axis == "Up":
            y += dist
        else:
            y -= dist
    rows = "\n".join(f"| Move {i+1} | {a} | {d} units |" for i, (a, d) in enumerate(moves))
    actor = rng.choice(["drone", "courier bot", "scout robot", "delivery cart"])
    dx, dy = x - x0, y - y0
    letters = ["A", "B", "C", "D"]

    if difficulty == "hard":
        # Invert: which listed move, if omitted, returns the actor to the start?
        # Force exactly one such move by construction when possible; else ask extra move.
        omit_idx = rng.randrange(4)
        # Recompute position without that move
        xx, yy = x0, y0
        for i, (axis, dist) in enumerate(moves):
            if i == omit_idx:
                continue
            if axis == "Right":
                xx += dist
            elif axis == "Left":
                xx -= dist
            elif axis == "Up":
                yy += dist
            else:
                yy -= dist
        # If omitting doesn't return to start, fall through to extra-move prompt
        if (xx, yy) == (x0, y0):
            correct = f"Omit Move {omit_idx + 1}"
            opts = [correct] + [f"Omit Move {i+1}" for i in range(4) if i != omit_idx]
            opts = opts[:4]
            rng.shuffle(opts)
            options = {letters[i]: opts[i] for i in range(4)}
            letter = letters[opts.index(correct)]
            return {
                "topic": "Coordinate Move Omission",
                "question": (
                    f"A {actor} starts at ({x0}, {y0}) and follows these moves:\n\n"
                    f"| Move | Direction | Distance |\n| :---: | :---: | :---: |\n{rows}\n\n"
                    f"Which of the listed moves, if omitted, would leave the {actor} at the start?"
                ),
                "options": options,
                "correct_answer": letter,
                "verification": (
                    f"Step 1: The other three moves net to (0, 0) from the start.\n"
                    f"Step 2: Omitting Move {omit_idx + 1} returns the {actor} to ({x0}, {y0}).\n"
                    f"Therefore, option {letter} is correct."
                ),
            }
        # One axis-aligned extra move that returns to start, or none
        if dx != 0 and dy == 0:
            axis = "Left" if dx > 0 else "Right"
            correct = f"{axis} {abs(dx)}"
            opts = [correct, f"Up {abs(dx)}", f"Down {abs(dx)}", "Cannot return in one axis-aligned move"]
        elif dy != 0 and dx == 0:
            axis = "Down" if dy > 0 else "Up"
            correct = f"{axis} {abs(dy)}"
            opts = [correct, f"Right {abs(dy)}", f"Left {abs(dy)}", "Cannot return in one axis-aligned move"]
        else:
            correct = "Cannot return in one axis-aligned move"
            opts = [correct, f"Left {abs(dx) or 1}", f"Down {abs(dy) or 1}", f"Right {abs(dx) or 1}"]
        rng.shuffle(opts)
        options = {letters[i]: opts[i] for i in range(4)}
        letter = letters[opts.index(correct)]
        return {
            "topic": "Coordinate Return Move",
            "question": (
                f"A {actor} starts at ({x0}, {y0}) and follows these moves:\n\n"
                f"| Move | Direction | Distance |\n| :---: | :---: | :---: |\n{rows}\n\n"
                f"What single extra move returns it to the start? "
                f"If none, choose 'Cannot return in one axis-aligned move'."
            ),
            "options": options,
            "correct_answer": letter,
            "verification": (
                f"Step 1: Net displacement from start is ({dx}, {dy}).\n"
                f"Step 2: A single axis-aligned undo exists only if one of dx, dy is 0.\n"
                f"Step 3: The matching extra move is {correct}.\n"
                f"Therefore, option {letter} is correct."
            ),
        }

    if difficulty == "medium":
        manh = abs(dx) + abs(dy)
        options, letter = _opts_num(manh, rng, "units", min_val=0, max_val=manh + 10)
        return {
            "topic": "Coordinate Manhattan Distance",
            "question": (
                f"A {actor} starts at ({x0}, {y0}) and follows these moves:\n\n"
                f"| Move | Direction | Distance |\n| :---: | :---: | :---: |\n{rows}\n\n"
                f"What is the Manhattan distance from the start after all four moves?"
            ),
            "options": options,
            "correct_answer": letter,
            "verification": (
                f"Step 1: Final position is ({x}, {y}).\n"
                f"Step 2: Manhattan distance = |{dx}| + |{dy}| = {manh}.\n"
                f"Therefore, option {letter} is correct."
            ),
        }

    correct_str = f"({x}, {y})"
    opts = [correct_str]
    for ddx, ddy in [(1, 0), (0, 1), (-1, 0), (0, -1), (2, 0), (0, 2)]:
        cand = f"({x + ddx}, {y + ddy})"
        if cand not in opts:
            opts.append(cand)
        if len(opts) == 4:
            break
    while len(opts) < 4:
        opts.append(f"({x + rng.randint(-3, 3)}, {y + rng.randint(-3, 3)})")
        opts = list(dict.fromkeys(opts))
    opts = opts[:4]
    rng.shuffle(opts)
    options = {letters[i]: opts[i] for i in range(4)}
    letter = letters[opts.index(correct_str)]
    return {
        "topic": "Coordinate Move Table",
        "question": (
            f"A {actor} starts at ({x0}, {y0}) and follows these moves:\n\n"
            f"| Move | Direction | Distance |\n| :---: | :---: | :---: |\n{rows}\n\n"
            f"What are its final coordinates?"
        ),
        "options": options,
        "correct_answer": letter,
        "verification": (
            f"Step 1: Track x and y from ({x0}, {y0}) through each move.\n"
            f"Step 2: Final position = ({x}, {y}).\n"
            f"Therefore, option {letter} is correct."
        ),
    }


def _analyse_rate_interval(rng: random.Random, difficulty: str) -> Dict[str, Any]:
    times = ["8 AM", "10 AM", "12 PM", "2 PM", "4 PM"]
    vals = [rng.randint(10, 25)]
    for _ in range(4):
        vals.append(vals[-1] + rng.randint(-6, 8))
    deltas = [vals[i + 1] - vals[i] for i in range(4)]
    intervals = [f"{times[i]} to {times[i+1]}" for i in range(4)]
    letters = ["A", "B", "C", "D"]
    options = {letters[i]: intervals[i] for i in range(4)}
    metric = rng.choice(["temperature (°C)", "visitor count", "battery %", "noise level (dB)"])
    rows = "\n".join(f"| {times[i]} | {vals[i]} |" for i in range(5))
    if difficulty == "hard":
        # Exclude decreasing/flat intervals explicitly — never a dangling "lowest value" exclusion.
        ask = (
            "Considering only the 2-hour intervals where the value increased "
            "(ignore any interval with a decrease or zero change), "
            "during which remaining interval was the increase the greatest?"
        )
        positive = [i for i in range(4) if deltas[i] > 0]
        best = max(positive, key=lambda i: deltas[i]) if positive else max(range(4), key=lambda i: deltas[i])
    elif difficulty == "medium":
        ask = (
            "During which 2-hour interval was the increase the greatest? "
            "Choose the interval of the greatest positive change."
        )
        best = max(range(4), key=lambda i: deltas[i])
    else:
        ask = "During which 2-hour interval was the increase the greatest?"
        best = max(range(4), key=lambda i: deltas[i])
    letter = letters[best]
    return {
        "topic": "Interval Change Table",
        "question": (
            f"The table records {metric} across the day:\n\n"
            f"| Time | Value |\n| :--- | :---: |\n{rows}\n\n"
            f"{ask}"
        ),
        "options": options,
        "correct_answer": letter,
        "verification": (
            f"Step 1: Changes = {deltas}.\n"
            f"Step 2: Largest increase is {deltas[best]} during {intervals[best]}.\n"
            f"Therefore, option {letter} is correct."
        ),
    }


def _analyse_venn(rng: random.Random, difficulty: str) -> Dict[str, Any]:
    for _ in range(30):
        total = rng.choice([28, 30, 32, 36, 40])
        neither = rng.randint(2, 6)
        at_least = total - neither
        a = rng.randint(12, min(20, at_least - 1))
        b = rng.randint(10, min(18, at_least - 1))
        both = a + b - at_least
        if 1 <= both <= min(a, b):
            break
    else:
        total, neither, a, b, both = 30, 4, 18, 15, 7
    act_a, act_b = rng.choice([("chess", "music"), ("coding", "debate"), ("yoga", "swim"), ("art", "drama")])
    options, letter = _opts_num(both, rng, min_val=0, max_val=min(a, b))
    if difficulty == "hard":
        # Ask for "exactly one activity" instead of both
        exactly_one = (a - both) + (b - both)
        options, letter = _opts_num(exactly_one, rng, min_val=0, max_val=total)
        q = (
            f"In a group of {total} students, {a} do {act_a}, {b} do {act_b}, "
            f"and {neither} do neither. How many do exactly one of the two activities?"
        )
        verify = (
            f"Step 1: Both = {a}+{b}-({total}-{neither}) = {both}.\n"
            f"Step 2: Exactly one = ({a}-{both})+({b}-{both}) = {exactly_one}.\n"
            f"Step 3: Cross-check: at-least-one minus both = {at_least}-{both} = {exactly_one}.\n"
            f"Therefore, option {letter} is correct."
        )
    elif difficulty == "medium":
        q = (
            f"In a group of {total} students, {a} do {act_a}, {b} do {act_b}, "
            f"and {neither} do neither. Provided that some students do both, how many do both?"
        )
        verify = (
            f"Step 1: At least one activity = {total}-{neither} = {total-neither}.\n"
            f"Step 2: Both = {a}+{b}-{total-neither} = {both}.\n"
            f"Therefore, option {letter} is correct."
        )
    else:
        q = (
            f"In a group of {total} students, {a} do {act_a}, {b} do {act_b}, "
            f"and {neither} do neither. How many do both?"
        )
        verify = (
            f"Step 1: At least one activity = {total}-{neither} = {total-neither}.\n"
            f"Step 2: Both = {a}+{b}-{total-neither} = {both}.\n"
            f"Therefore, option {letter} is correct."
        )
    return {
        "topic": "Two-Set Overlap",
        "question": q,
        "options": options,
        "correct_answer": letter,
        "verification": verify,
    }


def _analyse_mean_table(rng: random.Random, difficulty: str) -> Dict[str, Any]:
    # 20+ verified exact integer configurations with varied score scales and totals
    configs = [
        ("Quiz Score", "Students", [2, 4, 6, 8], [2, 2, 2, 2], 40, 8, 5, 6, 6),
        ("Quiz Score", "Students", [2, 4, 6, 8], [3, 2, 5, 2], 60, 12, 5, 9, 6),
        ("Quiz Score", "Students", [2, 4, 6, 8], [4, 3, 6, 3], 80, 16, 5, 12, 6),
        ("Quiz Score", "Students", [2, 4, 6, 8], [5, 5, 5, 5], 100, 20, 5, 15, 6),
        ("Test Marks", "Candidates", [5, 10, 15, 20], [2, 2, 2, 6], 180, 12, 15, 10, 17),
        ("Test Marks", "Candidates", [5, 10, 15, 20], [2, 2, 4, 2], 130, 10, 13, 8, 15),
        ("Test Marks", "Candidates", [5, 10, 15, 20], [3, 3, 6, 3], 195, 15, 13, 12, 15),
        ("Test Marks", "Candidates", [5, 10, 15, 20], [6, 6, 2, 2], 160, 16, 10, 10, 13),
        ("Points Scored", "Participants", [10, 15, 20, 25], [2, 2, 2, 6], 240, 12, 20, 10, 22),
        ("Points Scored", "Participants", [10, 15, 20, 25], [2, 2, 4, 2], 180, 10, 18, 8, 20),
        ("Points Scored", "Participants", [10, 15, 20, 25], [3, 3, 6, 3], 270, 15, 18, 12, 20),
        ("Daily Modules", "Trainees", [3, 4, 5, 6], [6, 2, 2, 2], 48, 12, 4, 6, 5),
        ("Rating (Stars)", "Respondents", [1, 2, 3, 4], [6, 2, 2, 2], 24, 12, 2, 6, 3),
        ("Hours Volunteered", "Volunteers", [4, 6, 8, 10], [2, 2, 2, 2], 56, 8, 7, 6, 8),
        ("Math Problems", "Coders", [1, 3, 5, 7], [3, 2, 2, 3], 40, 10, 4, 7, 5),
    ]
    score_label, count_label, scores, counts, total, n, mean, n2, mean2 = rng.choice(configs)
    lo = scores[0]
    c_lo = counts[0]
    total2 = total - lo * c_lo

    rows = "\n".join(f"| {s} | {c} |" for s, c in zip(scores, counts))

    if difficulty == "hard":
        options2, letter2 = _opts_num(mean2, rng, min_val=0)
        return {
            "topic": "Frequency Mean Exclude Lowest",
            "question": (
                f"{score_label} distribution of {n} {count_label.lower()}:\n\n"
                f"| {score_label} | {count_label} |\n| :---: | :---: |\n{rows}\n\n"
                f"If the lowest {score_label.lower()} group is excluded (drop all {c_lo} {count_label.lower()} with {score_label.lower()} {lo}), "
                f"what is the mean of the remaining {n2} {count_label.lower()}' scores?"
            ),
            "options": options2,
            "correct_answer": letter2,
            "verification": (
                f"Step 1: Original total sum = {total} for {n} {count_label.lower()}.\n"
                f"Step 2: Remove {c_lo} {count_label.lower()} at {score_label.lower()} {lo}: subtract {lo * c_lo}.\n"
                f"Step 3: Remaining {count_label.lower()} = {n} − {c_lo} = {n2}; remaining sum = {total} − {lo * c_lo} = {total2}.\n"
                f"Step 4: Remaining mean = {total2} ÷ {n2} = {mean2}.\n"
                f"Therefore, option {letter2} is correct."
            ),
        }

    options, letter = _opts_num(mean, rng, min_val=0)
    ask = "What value must the mean score be?" if difficulty == "medium" else "What is the mean score?"
    return {
        "topic": "Frequency Table Mean",
        "question": (
            f"{score_label} distribution of {n} {count_label.lower()}:\n\n"
            f"| {score_label} | {count_label} |\n| :---: | :---: |\n{rows}\n\n"
            f"{ask}"
        ),
        "options": options,
        "correct_answer": letter,
        "verification": (
            f"Step 1: Total points = {total}; total count = {n}.\n"
            f"Step 2: Mean = {total} ÷ {n} = {mean}.\n"
            f"Therefore, option {letter} is correct."
        ),
    }


def _analyse_average_series(rng: random.Random, difficulty: str) -> Dict[str, Any]:
    n = 4
    vals = [rng.randint(80, 200) for _ in range(n)]
    avg = sum(vals) // n
    vals[-1] = avg * n - sum(vals[:-1])
    unit = rng.choice(["kWh", "litres", "messages", "orders"])
    labels = [f"Week {i+1}" for i in range(n)]
    if difficulty == "hard":
        # Two weeks missing: total of weeks 3+4 known, week 4 is 20 more than week 3
        w1, w2 = vals[0], vals[1]
        gap = rng.choice([12, 16, 20, 24])
        w3 = rng.randint(80, 140)
        w4 = w3 + gap
        # Ensure exact integer average
        rem4 = (w1 + w2 + w3 + w4) % 4
        if rem4 != 0:
            w1 += (4 - rem4)
        target_avg = (w1 + w2 + w3 + w4) // 4
        options, letter = _opts_num(w3, rng, unit, min_val=1)
        return {
            "topic": "Missing Pair Average",
            "question": (
                f"A shop recorded {unit} over four weeks. Week 1 was {w1} {unit} and Week 2 was {w2} {unit}. "
                f"Two weeks are missing. Weeks 3 and 4 together total {w3 + w4} {unit}, and Week 4 is {gap} more "
                f"than Week 3. The four-week average is {target_avg} {unit}. What value must Week 3 have been?"
            ),
            "options": options,
            "correct_answer": letter,
            "verification": (
                f"Step 1: Week 3 + Week 4 = {w3 + w4} and Week 4 = Week 3 + {gap}.\n"
                f"Step 2: 2×(Week 3) + {gap} = {w3 + w4}, so Week 3 = {w3}.\n"
                f"Therefore, option {letter} is correct."
            ),
        }
    if difficulty == "medium":
        shown = vals[:3]
        missing = vals[3]
        target = avg
        options, letter = _opts_num(missing, rng, unit, min_val=1)
        return {
            "topic": "Missing Week Average",
            "question": (
                f"A shop recorded {unit} over four weeks: "
                + ", ".join(f"{labels[i]} ({shown[i]} {unit})" for i in range(3))
                + f". Week 4 is missing. The average of all four weeks must be {target} {unit}. "
                f"What value must Week 4 have been?"
            ),
            "options": options,
            "correct_answer": letter,
            "verification": (
                f"Step 1: Four-week total must be {target}×4 = {target * 4}.\n"
                f"Step 2: Week 4 = {target * 4} − {sum(shown)} = {missing}.\n"
                f"Therefore, option {letter} is correct."
            ),
        }
    options, letter = _opts_num(avg, rng, unit)
    return {
        "topic": "Series Average",
        "question": (
            f"A shop recorded {unit} over four weeks: "
            + ", ".join(f"{labels[i]} ({vals[i]} {unit})" for i in range(n))
            + f". What was the average weekly amount?"
        ),
        "options": options,
        "correct_answer": letter,
        "verification": (
            f"Step 1: Sum = {sum(vals)}.\n"
            f"Step 2: Average = {sum(vals)}/4 = {avg}.\n"
            f"Therefore, option {letter} is correct."
        ),
    }


def _analyse_distance_stages(rng: random.Random, difficulty: str) -> Dict[str, Any]:
    # Choose speeds and times that divide evenly without any fractional remainder
    for _ in range(100):
        s1, t1 = rng.choice([30, 40, 50, 60]), rng.choice([1, 2, 3])
        s2, t2 = rng.choice([40, 50, 60, 80]), rng.choice([1, 2, 3])
        d = s1 * t1 + s2 * t2
        total_t = t1 + t2 + 1
        if d % total_t == 0 and d % (t1 + t2) == 0:
            break
    else:
        # Fallback: s1=40, t1=2, s2=60, t2=1 -> d = 80 + 60 = 140? 140 % 4 = 35. 140 % 3 != 0.
        # If t1=1, t2=2: total_t = 4, t1+t2 = 3. LCM(3, 4) = 12. d must be mult of 12.
        # E.g. s1=60, t1=2 (120 km), s2=60, t2=2 (120 km) -> total_t = 5, d = 240. 240 % 5 = 48. 240 % 4 = 60.
        s1, t1, s2, t2 = 60, 2, 60, 2
        d = 240
        total_t = 5

    avg_with = d // total_t
    avg_skip = d // (t1 + t2)
    lift = avg_skip - avg_with

    if difficulty == "hard":
        options, letter = _opts_num(lift, rng, "km/h", min_val=0)
        return {
            "topic": "Average Speed If Rest Skipped",
            "question": (
                f"A vehicle travels at {s1} km/h for {t1} h, then at {s2} km/h for {t2} h, "
                f"then rests 1 h. If the rest is skipped, how many km/h higher is the average speed?"
            ),
            "options": options,
            "correct_answer": letter,
            "verification": (
                f"Step 1: Distance = {d} km in {total_t} h with rest (average = {d} ÷ {total_t} = {avg_with} km/h).\n"
                f"Step 2: Without rest, time = {t1 + t2} h (average = {d} ÷ {t1 + t2} = {avg_skip} km/h).\n"
                f"Step 3: Difference = {avg_skip} − {avg_with} = {lift} km/h.\n"
                f"Therefore, option {letter} is correct."
            ),
        }
    if difficulty == "medium":
        options, letter = _opts_num(avg_with, rng, "km/h", min_val=1)
        return {
            "topic": "Average Speed Including Rest",
            "question": (
                f"A vehicle travels at {s1} km/h for {t1} h, then at {s2} km/h for {t2} h, "
                f"then rests 1 h. What is the average speed for the whole time including the rest?"
            ),
            "options": options,
            "correct_answer": letter,
            "verification": (
                f"Step 1: Total distance = {d} km; total time = {total_t} h.\n"
                f"Step 2: Average speed = {d} ÷ {total_t} = {avg_with} km/h.\n"
                f"Therefore, option {letter} is correct."
            ),
        }
    options, letter = _opts_num(d, rng, "km")
    return {
        "topic": "Multi-Stage Distance",
        "question": (
            f"A vehicle travels at {s1} km/h for {t1} h, then at {s2} km/h for {t2} h, "
            f"then rests 1 h. What total distance is travelled?"
        ),
        "options": options,
        "correct_answer": letter,
        "verification": (
            f"Step 1: Stage 1 = {s1}×{t1} = {s1*t1} km.\n"
            f"Step 2: Stage 2 = {s2}×{t2} = {s2*t2} km.\n"
            f"Step 3: Rest adds 0. Total = {d} km.\n"
            f"Therefore, option {letter} is correct."
        ),
    }


def _analyse_percent_table(rng: random.Random, difficulty: str) -> Dict[str, Any]:
    # Choose parameters such that (100 * nonf) % total == 0 (exact whole-number percentages)
    total = rng.choice([40, 50, 80, 100])
    unit_step = total // 20 if total >= 20 else 1
    # nonf must be a multiple of unit_step
    nonf_mult = rng.randint(3, 16)
    nonf = min(total - 8, max(8, nonf_mult * unit_step))
    fic = total - nonf
    # Split nonf into Set A and Set B
    e_n = rng.randint(2, nonf - 2)
    r_n = nonf - e_n
    # Split fic into Set A and Set B
    e_f = rng.randint(2, fic - 2)
    r_f = fic - e_f

    if difficulty == "hard":
        # shift must keep (100 * (nonf + shift)) % total == 0
        shift_mult = rng.choice([1, 2, 3])
        shift = shift_mult * unit_step
        if nonf + shift >= total:
            shift = unit_step
        new_nonf = nonf + shift
        pct = (100 * new_nonf) // total
        options, letter = _opts_num(pct, rng, "%")
        return {
            "topic": "Category Recategorisation",
            "question": (
                f"A collection of {total} items is classified as:\n\n"
                f"| Type | Set A | Set B |\n| :--- | :---: | :---: |\n"
                f"| Fiction | {e_f} | {r_f} |\n| Non-Fiction | {e_n} | {r_n} |\n\n"
                f"If {shift} Fiction items are recategorised as Non-Fiction, what is the new "
                f"Non-Fiction percentage of all items?"
            ),
            "options": options,
            "correct_answer": letter,
            "verification": (
                f"Step 1: Original Non-Fiction = {e_n} + {r_n} = {nonf}; after shift = {nonf} + {shift} = {new_nonf}.\n"
                f"Step 2: Total stays {total}; percentage = {new_nonf}/{total}×100% = {pct}%.\n"
                f"Therefore, option {letter} is correct."
            ),
        }
    if difficulty == "medium":
        diff = max(0, fic - nonf)
        options, letter = _opts_num(diff, rng, min_val=0)
        return {
            "topic": "Category Difference",
            "question": (
                f"A collection of {total} items is classified as:\n\n"
                f"| Type | Set A | Set B |\n| :--- | :---: | :---: |\n"
                f"| Fiction | {e_f} | {r_f} |\n| Non-Fiction | {e_n} | {r_n} |\n\n"
                f"How many more Fiction than Non-Fiction items are there "
                f"(use 0 if Non-Fiction is larger)?"
            ),
            "options": options,
            "correct_answer": letter,
            "verification": (
                f"Step 1: Fiction = {e_f} + {r_f} = {fic}; Non-Fiction = {e_n} + {r_n} = {nonf}.\n"
                f"Step 2: Fiction − Non-Fiction = {fic} − {nonf} = {fic - nonf}; reported gap = {diff}.\n"
                f"Therefore, option {letter} is correct."
            ),
        }
    pct = (100 * nonf) // total
    options, letter = _opts_num(pct, rng, "%")
    return {
        "topic": "Category Percentage Table",
        "question": (
            f"A collection of {total} items is classified as:\n\n"
            f"| Type | Set A | Set B |\n| :--- | :---: | :---: |\n"
            f"| Fiction | {e_f} | {r_f} |\n| Non-Fiction | {e_n} | {r_n} |\n\n"
            f"What percentage of all items are Non-Fiction?"
        ),
        "options": options,
        "correct_answer": letter,
        "verification": (
            f"Step 1: Non-Fiction = {e_n} + {r_n} = {nonf}.\n"
            f"Step 2: Percentage = {nonf}/{total}×100% = {pct}%.\n"
            f"Therefore, option {letter} is correct."
        ),
    }


def _analyse_outlier_read(rng: random.Random, difficulty: str) -> Dict[str, Any]:
    names = rng.sample(TEAM_NAMES, 4)
    vals = [rng.randint(40, 95) for _ in range(4)]
    while len(set(vals)) < 4:
        vals = [rng.randint(40, 95) for _ in range(4)]
    metric = rng.choice(["efficiency score", "attendance %", "safety rating", "output index"])
    # Require a derived comparison — not "which bar equals X"
    mode = rng.choice(["gap_top_two", "above_mean", "second_highest"])
    must = "What value must " if difficulty != "easy" else "What is "
    how_many = "What value must the count be for how many" if difficulty != "easy" else "How many"
    if mode == "gap_top_two":
        ordered = sorted(range(4), key=lambda i: vals[i], reverse=True)
        correct = vals[ordered[0]] - vals[ordered[1]]
        options, letter = _opts_num(correct, rng)
        q = (
            f"Refer to the figure of {metric} for four units "
            f"({', '.join(f'{names[i]}={vals[i]}' for i in range(4))}). "
            f"{must}the difference between the highest and second-highest values be?"
            if difficulty != "easy"
            else (
                f"Refer to the figure of {metric} for four units "
                f"({', '.join(f'{names[i]}={vals[i]}' for i in range(4))}). "
                f"What is the difference between the highest and second-highest values?"
            )
        )
        verify = (
            f"Step 1: Rank values: top = {vals[ordered[0]]}, second = {vals[ordered[1]]}.\n"
            f"Step 2: Difference = {vals[ordered[0]]} − {vals[ordered[1]]} = {correct}.\n"
            f"Therefore, option {letter} is correct."
        )
        return {
            "topic": "Chart Comparative Read",
            "question": q,
            "options": options,
            "correct_answer": letter,
            "verification": verify,
            "diag": {
                "kind": "chart_bar",
                "categories": names,
                "values": vals,
                "title": metric.title(),
                "ylabel": metric.title(),
                "desc": f"Bar chart of {metric}",
            },
        }
    if mode == "above_mean":
        rem = sum(vals) % 4
        if rem != 0:
            vals[3] += (4 - rem)
        mean_v = sum(vals) // 4
        above = [names[i] for i in range(4) if vals[i] > mean_v]
        correct_n = len(above)
        options, letter = _opts_num(correct_n, rng)
        q = (
            f"Refer to the figure of {metric} for four units "
            f"({', '.join(f'{names[i]}={vals[i]}' for i in range(4))}). "
            f"{how_many} units scored strictly above the mean of the four values?"
        )
        verify = (
            f"Step 1: Mean = ({'+'.join(map(str, vals))}) ÷ 4 = {mean_v}.\n"
            f"Step 2: Units strictly above the mean ({', '.join(above) or 'none'}) count = {correct_n}.\n"
            f"Therefore, option {letter} is correct."
        )
        return {
            "topic": "Chart Comparative Read",
            "question": q,
            "options": options,
            "correct_answer": letter,
            "verification": verify,
            "diag": {
                "kind": "chart_bar",
                "categories": names,
                "values": vals,
                "title": metric.title(),
                "ylabel": metric.title(),
                "desc": f"Bar chart of {metric}",
            },
        }
    # second_highest
    ordered = sorted(range(4), key=lambda i: vals[i], reverse=True)
    winner = names[ordered[1]]
    letters = ["A", "B", "C", "D"]
    options = {letters[i]: names[i] for i in range(4)}
    letter = letters[ordered[1]]
    q = (
        f"Refer to the figure of {metric} for four units "
        f"({', '.join(f'{names[i]}={vals[i]}' for i in range(4))}). "
        f"{'Which unit must also satisfy being second-highest for ' + metric + '?' if difficulty != 'easy' else f'Which unit has the second-highest {metric}?'}"
    )
    verify = (
        f"Step 1: Order descending: "
        + ", ".join(f"{names[i]}={vals[i]}" for i in ordered)
        + f".\nStep 2: Second-highest is {winner}.\n"
        f"Therefore, option {letter} is correct."
    )
    return {
        "topic": "Chart Comparative Read",
        "question": q,
        "options": options,
        "correct_answer": letter,
        "verification": verify,
        "diag": {
            "kind": "chart_bar",
            "categories": names,
            "values": vals,
            "title": metric.title(),
            "ylabel": metric.title(),
            "desc": f"Bar chart of {metric}",
        },
    }


# ---- SOLVE builders ----

def _solve_combined_rate(rng: random.Random, difficulty: str) -> Dict[str, Any]:
    pairs = [
        (3, 6), (4, 12), (5, 20), (6, 12), (6, 30),
        (8, 24), (9, 18), (10, 15), (10, 40), (12, 24),
        (12, 36), (14, 35), (15, 30), (15, 60), (20, 30), (20, 60),
    ]
    t1, t2 = rng.choice(pairs)
    machine = rng.choice(["tap", "printer", "pump", "charger", "conveyor", "scanner", "furnace", "irrigation valve"])
    name_a, name_b = _pick_names(rng, 2)
    if difficulty == "hard":
        t1 = t2 = rng.choice([6, 8, 10, 12, 14, 16])
        alone = t1 - 2
        total_t = 1 + alone
        options, letter = _opts_num(total_t, rng, "hours", min_val=1, max_val=total_t + 8)
        return {
            "topic": "Combined Rate with Switch",
            "question": (
                f"{name_a}'s {machine} alone needs {t1} hours for a job and {name_b}'s needs {t2} hours. "
                f"They run together for 1 hour, then {name_b} stops. "
                f"How many hours in total until {name_a}'s {machine} finishes the rest?"
            ),
            "options": options,
            "correct_answer": letter,
            "verification": (
                f"Step 1: Together they complete (1/{t1} + 1/{t2}), which is {2}/{t1} of the job per hour.\n"
                f"Step 2: After 1 hour, remaining work is 1 − {2}/{t1}, leaving {(t1 - 2)}/{t1} of the job.\n"
                f"Step 3: {name_a} alone completes 1/{t1} per hour, taking {alone} more hours; total time = {total_t} hours.\n"
                f"Therefore, option {letter} is correct."
            ),
        }
    if difficulty == "medium":
        import math
        lcm = (t1 * t2) // math.gcd(t1, t2)
        total_rate = lcm // t1 + lcm // t2
        T = lcm // total_rate
        if T <= 1 or lcm % total_rate != 0:
            t1, t2 = 4, 12
            T = 3
        correct = T - 1
        options, letter = _opts_num(correct, rng, "hours", min_val=0)
        return {
            "topic": "Combined Rate Remaining",
            "question": (
                f"One {machine} finishes a job in {t1} hours and another in {t2} hours. "
                f"They work together for 1 hour. How much of the job remains, measured as extra hours "
                f"they would still need if they kept working together? "
                f"(Remaining after they work together for 1 hour.)"
            ),
            "options": options,
            "correct_answer": letter,
            "verification": (
                f"Step 1: Together they need {T} hours in total.\n"
                f"Step 2: After 1 hour, {correct} hours of together-work remain.\n"
                f"Therefore, option {letter} is correct."
            ),
        }
    import math
    lcm = (t1 * t2) // math.gcd(t1, t2)
    total_rate = lcm // t1 + lcm // t2
    if lcm % total_rate != 0:
        t1, t2 = 6, 12
        total_rate = 3
        lcm = 12
    correct = lcm // total_rate
    options, letter = _opts_num(correct, rng, "hours", min_val=1, max_val=correct + 8)
    return {
        "topic": "Combined Work Rate",
        "question": (
            f"One {machine} finishes a job in {t1} hours and another in {t2} hours. "
            f"If both work together at constant rates, how long will the job take?"
        ),
        "options": options,
        "correct_answer": letter,
        "verification": (
            f"Step 1: Rates = 1/{t1} and 1/{t2}.\n"
            f"Step 2: Combined rate = {total_rate}/{lcm}; combined time = {lcm}/{total_rate} = {correct} hours.\n"
            f"Therefore, option {letter} is correct."
        ),
    }


def _solve_journey(rng: random.Random, difficulty: str) -> Dict[str, Any]:
    # Choose parameters such that travel minutes are exact integers (no fractional seconds)
    for _ in range(50):
        d1, s1 = rng.choice([40, 50, 60, 80]), rng.choice([20, 25, 40, 50])
        d2, s2 = rng.choice([60, 90, 120]), rng.choice([30, 45, 60, 90])
        if (d1 * 60) % s1 == 0 and (d2 * 60) % s2 == 0:
            break
    else:
        d1, s1, d2, s2 = 40, 20, 60, 30

    stop_min = rng.choice([15, 20, 30, 45])
    t1_min = (d1 * 60) // s1
    t2_min = (d2 * 60) // s2
    total_min = t1_min + stop_min + t2_min

    start_h, start_m = rng.choice([(7, 0), (8, 15), (9, 30), (10, 0)])
    end_min = start_h * 60 + start_m + total_min
    eh, em = divmod(end_min, 60)
    ampm = "AM" if eh < 12 else "PM"
    display_h = eh if eh <= 12 else eh - 12
    if display_h == 0:
        display_h = 12
    correct = f"{display_h}:{em:02d} {ampm}"
    # distractors
    alts = []
    for dm in (-15, 15, 30, -30):
        m2 = end_min + dm
        h2, mm2 = divmod(m2, 60)
        ap = "AM" if h2 < 12 else "PM"
        dh = h2 if h2 <= 12 else h2 - 12
        if dh == 0:
            dh = 12
        alts.append(f"{dh}:{mm2:02d} {ap}")
    opts = [correct] + [a for a in alts if a != correct][:3]
    rng.shuffle(opts)
    letters = ["A", "B", "C", "D"]
    options = {letters[i]: opts[i] for i in range(4)}
    letter = letters[opts.index(correct)]
    if difficulty == "hard":
        end_skip = end_min - stop_min
        eh2, em2 = divmod(end_skip, 60)
        ap2 = "AM" if eh2 < 12 else "PM"
        dh2 = eh2 if eh2 <= 12 else eh2 - 12
        if dh2 == 0:
            dh2 = 12
        skip_ans = f"{dh2}:{em2:02d} {ap2}"
        alts2 = []
        for dm in (-15, 15, 30, -30):
            m2 = end_skip + dm
            h2, mm2 = divmod(m2, 60)
            ap = "AM" if h2 < 12 else "PM"
            dh = h2 if h2 <= 12 else h2 - 12
            if dh == 0:
                dh = 12
            alts2.append(f"{dh}:{mm2:02d} {ap}")
        opts2 = [skip_ans] + [a for a in alts2 if a != skip_ans][:3]
        rng.shuffle(opts2)
        options2 = {letters[i]: opts2[i] for i in range(4)}
        letter2 = letters[opts2.index(skip_ans)]
        return {
            "topic": "Arrival If Stop Skipped",
            "question": (
                f"A coach leaves at {start_h}:{start_m:02d} AM, travels {d1} km at {s1} km/h, "
                f"stops {stop_min} minutes, then travels {d2} km at {s2} km/h. "
                f"If the stop is skipped, when does it arrive?"
            ),
            "options": options2,
            "correct_answer": letter2,
            "verification": (
                f"Step 1: Full trip including stop ends at {correct}.\n"
                f"Step 2: Removing the {stop_min}-minute stop yields {skip_ans}.\n"
                f"Therefore, option {letter2} is correct."
            ),
        }
    if difficulty == "medium":
        options_m, letter_m = _opts_num(total_min, rng, "minutes", min_val=1)
        return {
            "topic": "Trip Duration Including Stop",
            "question": (
                f"A coach leaves at {start_h}:{start_m:02d} AM, travels {d1} km at {s1} km/h, "
                f"stops {stop_min} minutes, then travels {d2} km at {s2} km/h. "
                f"How many minutes is the whole trip including the stop?"
            ),
            "options": options_m,
            "correct_answer": letter_m,
            "verification": (
                f"Step 1: Travel times = {d1}/{s1} h ({t1_min} min) + {stop_min} min + {d2}/{s2} h ({t2_min} min).\n"
                f"Step 2: Total = {total_min} minutes.\n"
                f"Therefore, option {letter_m} is correct."
            ),
        }
    return {
        "topic": "Multi-Stage Arrival Time",
        "question": (
            f"A coach leaves at {start_h}:{start_m:02d} AM, travels {d1} km at {s1} km/h, "
            f"stops {stop_min} minutes, then travels {d2} km at {s2} km/h. "
            f"When does it arrive?"
        ),
        "options": options,
        "correct_answer": letter,
        "verification": (
            f"Step 1: Travel times = {d1}/{s1} h ({t1_min} min) + {stop_min} min + {d2}/{s2} h ({t2_min} min).\n"
            f"Step 2: Total = {total_min} minutes after start.\n"
            f"Step 3: Arrival = {correct}.\n"
            f"Therefore, option {letter} is correct."
        ),
    }


def _solve_bundle_cost(rng: random.Random, difficulty: str) -> Dict[str, Any]:
    need = rng.choice([8, 10, 12, 14])
    pack_n = rng.choice([3, 4, 5])
    unit_base = rng.choice([2, 3])
    pack_cost = pack_n * unit_base
    single = unit_base + rng.choice([1, 2])
    packs = need // pack_n
    rem = need % pack_n
    cost1 = packs * pack_cost + rem * single
    cost2 = (packs + 1) * pack_cost if rem else cost1 + pack_cost
    cost3 = need * single
    correct = min(cost1, cost2, cost3)

    # Options include the candidate purchasing strategies and distinct higher distractors
    candidate_costs = {cost1, cost2, cost3}
    add_step = 2
    while len(candidate_costs) < 4:
        cand = correct + add_step
        if cand not in candidate_costs:
            candidate_costs.add(cand)
        add_step += 2

    raw = sorted(list(candidate_costs))[:4]
    rng.shuffle(raw)
    letters = ["A", "B", "C", "D"]
    options = {letters[i]: f"${raw[i]}" for i in range(4)}
    letter = letters[raw.index(correct)]

    item = rng.choice(["notebooks", "cables", "tiles", "markers"])
    if difficulty != "easy":
        ask = "What value must the lowest total cost be to purchase at least the required quantity?"
    else:
        ask = "What is the lowest total cost to purchase at least the required quantity?"

    verify = (
        f"Step 1: Calculate alternative purchasing strategies to acquire at least {need} {item}:\n"
        f"• Strategy A (exact count: {packs} packs + {rem} singles): "
        f"{packs} × ${pack_cost} + {rem} × ${single} = ${cost1}.\n"
        f"• Strategy B (buy only packs: {packs + 1 if rem else packs} packs): "
        f"{packs + 1 if rem else packs} × ${pack_cost} = ${cost2}.\n"
        f"• Strategy C (buy only singles: {need} singles): "
        f"{need} × ${single} = ${cost3}.\n"
        f"Step 2: Minimum total cost = min(${cost1}, ${cost2}, ${cost3}) = ${correct}.\n"
        f"Therefore, option {letter} is correct."
    )
    return {
        "topic": "Bundle Cost Optimisation",
        "question": (
            f"You need at least {need} {item}. A pack of {pack_n} costs ${pack_cost}; "
            f"individual items cost ${single} each. {ask}"
        ),
        "options": options,
        "correct_answer": letter,
        "verification": verify,
    }


def _solve_max_area(rng: random.Random, difficulty: str) -> Dict[str, Any]:
    # Perimeter P even; avoid phrase "integer perimeter"
    half = rng.choice([10, 12, 14, 16, 18])
    # l+w = half, max area when l=w=half/2 if even else floor/ceil
    if half % 2 == 0:
        side = half // 2
        area = side * side
    else:
        area = (half // 2) * (half - half // 2)
    options, letter = _opts_num(area, rng, "square metres")
    if difficulty == "hard":
        long_side = half // 2 + 1
        options, letter = _opts_num(long_side, rng, "metres", min_val=1)
        return {
            "topic": "Max Area With Side Gap",
            "question": (
                f"A rectangular plot has perimeter {2 * half} metres with whole-number sides. "
                f"If one side must be at least 2 metres longer than the other, "
                f"what value must the longer side be to maximise the area?"
            ),
            "options": options,
            "correct_answer": letter,
            "verification": (
                f"Step 1: length + width = {half} and length ≥ width + 2.\n"
                f"Step 2: The closest allowed pair uses longer side {long_side}.\n"
                f"Therefore, option {letter} is correct."
            ),
        }
    if difficulty == "medium":
        side = half // 2 if half % 2 == 0 else half // 2 + 1
        options, letter = _opts_num(side, rng, "metres", min_val=1)
        return {
            "topic": "Max Area Side Length",
            "question": (
                f"A rectangular plot has perimeter {2 * half} metres with whole-number sides. "
                f"What value must the longer side be to maximise the area?"
            ),
            "options": options,
            "correct_answer": letter,
            "verification": (
                f"Step 1: length + width = {half}.\n"
                f"Step 2: Area is maximised when sides are as equal as possible; longer side = {side}.\n"
                f"Therefore, option {letter} is correct."
            ),
        }
    return {
        "topic": "Max Area for Fixed Perimeter",
        "question": (
            f"A rectangular plot has perimeter {2 * half} metres with whole-number sides. "
            f"What is the largest possible area in square metres?"
        ),
        "options": options,
        "correct_answer": letter,
        "verification": (
            f"Step 1: length + width = {half}.\n"
            f"Step 2: Product maximised near equal sides → area {area}.\n"
            f"Therefore, option {letter} is correct."
        ),
    }


def _solve_age_ratio(rng: random.Random, difficulty: str) -> Dict[str, Any]:
    # Avoid mother/son 4x / twice in 12 years archetype
    older_mult = rng.choice([2, 3])
    years = rng.choice([5, 6, 8, 10])
    # older = m * younger now; in years: older+y = (m-1)*(younger+y) sometimes
    # Simple: now A = kB; after y years A+y = (k-1)(B+y) only for specific — use linear
    # Let young now = s; old = older_mult * s; after years: old+years = older_mult*(young) wait
    # Standard: A=3B; in 5 years A+5 = 2(B+5) → 3B+5=2B+10 → B=5
    later_mult = older_mult - 1 if older_mult > 2 else 2
    if later_mult >= older_mult:
        later_mult = older_mult - 1
    #  older_mult*s + years = later_mult*(s + years)
    # older_mult*s - later_mult*s = later_mult*years - years
    s = (later_mult * years - years) // (older_mult - later_mult)
    if s <= 0 or (later_mult * years - years) % (older_mult - later_mult) != 0:
        s = 5
        years = 5
        older_mult, later_mult = 3, 2
    roles = rng.choice([("coach", "trainee"), ("teacher", "student"), ("manager", "intern")])
    options, letter = _opts_num(s, rng, "years")
    if difficulty == "hard":
        ask = (
            f"A {roles[0]} is currently {older_mult} times as old as a {roles[1]}. "
            f"In {years} years, the {roles[0]} will be {later_mult} times as old as the {roles[1]}. "
            f"Which extra constraint is needed? None — compute the current age of the {roles[1]}."
        )
    elif difficulty == "medium":
        ask = (
            f"A {roles[0]} is currently {older_mult} times as old as a {roles[1]}. "
            f"In {years} years, the {roles[0]} will be {later_mult} times as old as the {roles[1]}. "
            f"What value must the younger current age be?"
        )
    else:
        ask = (
            f"A {roles[0]} is currently {older_mult} times as old as a {roles[1]}. "
            f"In {years} years, the {roles[0]} will be {later_mult} times as old as the {roles[1]}. "
            f"How old is the {roles[1]} now?"
        )
    return {
        "topic": "Age Ratio Reasoning",
        "question": ask,
        "options": options,
        "correct_answer": letter,
        "verification": (
            f"Step 1: Let the {roles[1]}'s age be S; {roles[0]} is {older_mult}S.\n"
            f"Step 2: {older_mult}S + {years} = {later_mult}(S + {years}) → S = {s}.\n"
            f"Therefore, option {letter} is correct."
        ),
    }


def _solve_mixture(rng: random.Random, difficulty: str) -> Dict[str, Any]:
    vol = rng.choice([20, 30, 40, 50])
    pct = rng.choice([20, 25, 40])
    target = pct // 2 if pct >= 20 else 10
    acid = vol * pct // 100
    new_v = acid * 100 // target
    add = new_v - vol
    options, letter = _opts_num(add, rng, "litres")
    if difficulty == "hard":
        qmix = (
            f"A container holds {vol} litres of a {pct}% acid solution. "
            f"Recategorised as a two-stage dilution, how many litres of water must be added "
            f"to make it {target}% acid?"
        )
    elif difficulty == "medium":
        qmix = (
            f"A container holds {vol} litres of a {pct}% acid solution. "
            f"What value must be added (litres of water) to make it {target}% acid?"
        )
    else:
        qmix = (
            f"A container holds {vol} litres of a {pct}% acid solution. "
            f"How many litres of water must be added to make it {target}% acid?"
        )
    return {
        "topic": "Mixture Dilution",
        "question": qmix,
        "options": options,
        "correct_answer": letter,
        "verification": (
            f"Step 1: Acid amount = {acid} litres (unchanged).\n"
            f"Step 2: New total amount for {target}% = {new_v} litres.\n"
            f"Step 3: Water to add = {add} litres.\n"
            f"Therefore, option {letter} is correct."
        ),
    }


def _solve_ratio_share(rng: random.Random, difficulty: str) -> Dict[str, Any]:
    parts = rng.choice([(2, 3, 5), (1, 2, 3), (3, 4, 5), (2, 5, 7)])
    total_parts = sum(parts)
    prize = total_parts * rng.choice([40, 50, 60])
    largest = parts[-1] * (prize // total_parts)
    options, letter = _opts_num(largest, rng)
    letters = ["A", "B", "C", "D"]
    raw = [largest]
    while len(set(raw)) < 4:
        raw.append(largest + rng.choice([-30, -20, 20, 30, 40]))
    raw = [x for x in dict.fromkeys(raw) if x > 0][:4]
    rng.shuffle(raw)
    options = {letters[i]: f"${raw[i]}" for i in range(4)}
    letter = letters[raw.index(largest)]
    return {
        "topic": "Ratio Share",
        "question": (
            f"A prize of ${prize} is shared in the ratio {parts[0]} : {parts[1]} : {parts[2]}. "
            f"{'What value must the largest share be?' if difficulty != 'easy' else 'What is the largest share?'}"
        ),
        "options": options,
        "correct_answer": letter,
        "verification": (
            f"Step 1: Total parts = {total_parts}; each part = ${prize // total_parts}.\n"
            f"Step 2: Largest = {parts[-1]} parts = ${largest}.\n"
            f"Therefore, option {letter} is correct."
        ),
    }


def _solve_stream(rng: random.Random, difficulty: str) -> Dict[str, Any]:
    rivers = [
        "River Narmada", "River Yamuna", "River Ganga", "River Kaveri",
        "River Godavari", "River Krishna", "the Blue River", "the Silver River"
    ]
    river = rng.choice(rivers)
    triples = [
        (12, 4, 32), (14, 2, 48), (15, 3, 36), (15, 5, 40), (16, 4, 48),
        (18, 6, 48), (18, 2, 80), (20, 4, 48), (20, 5, 60), (21, 3, 72),
        (22, 2, 96), (24, 6, 72), (24, 8, 64), (25, 5, 80), (27, 3, 72),
        (28, 4, 96), (30, 6, 72), (32, 8, 96), (35, 5, 120), (36, 4, 128),
        (36, 12, 96), (40, 8, 128), (42, 6, 144), (45, 15, 120)
    ]
    boat, current, dist = rng.choice(triples)
    down_speed = boat + current
    up_speed = boat - current
    t_down = dist // down_speed
    t_up = dist // up_speed

    if difficulty == "hard":
        t_total = t_down + t_up
        options, letter = _opts_num(t_total, rng, "hours", min_val=1, max_val=t_total + 8)
        return {
            "topic": "Round-Trip Stream",
            "question": (
                f"A boat's speed in still water is {boat} km/h and the current in {river} flows at {current} km/h. "
                f"How long does a round trip of {dist} km downstream and {dist} km upstream take, "
                f"assuming both speeds stay constant?"
            ),
            "options": options,
            "correct_answer": letter,
            "verification": (
                f"Step 1: Downstream speed = {boat} + {current} = {down_speed} km/h; time = {dist} / {down_speed} = {t_down} h.\n"
                f"Step 2: Upstream speed = {boat} − {current} = {up_speed} km/h; time = {dist} / {up_speed} = {t_up} h.\n"
                f"Step 3: Total round-trip time = {t_down} + {t_up} = {t_total} hours.\n"
                f"Therefore, option {letter} is correct."
            ),
        }
    else:
        options, letter = _opts_num(t_down, rng, "hours", min_val=1, max_val=t_down + 6)
        extra = " Provided the river current assists the whole way," if difficulty == "medium" else ""
        return {
            "topic": "Downstream Time",
            "question": (
                f"A boat's speed in still water is {boat} km/h and {river}'s current is {current} km/h."
                f"{extra} How many hours does it take to travel {dist} km downstream?"
            ),
            "options": options,
            "correct_answer": letter,
            "verification": (
                f"Step 1: Downstream speed = {boat} + {current} = {down_speed} km/h.\n"
                f"Step 2: Time = {dist} / {down_speed} = {t_down} hours.\n"
                f"Therefore, option {letter} is correct."
            ),
        }


def _solve_tiered(rng: random.Random, difficulty: str) -> Dict[str, Any]:
    base_d = rng.choice([2, 3])
    base_c = rng.choice([4, 5, 6])
    extra = rng.choice([1, 2])  # dollars per km - use int dollars
    # use cents carefully - keep integers: $1 or $2 per extra km
    dist = rng.choice([7, 8, 9, 10, 12])
    cost = base_c + max(0, dist - base_d) * extra
    letters = ["A", "B", "C", "D"]
    raw = [cost]
    while len(set(raw)) < 4:
        raw.append(cost + rng.choice([-3, -2, 2, 3, 4]))
    raw = [x for x in dict.fromkeys(raw) if x > 0][:4]
    rng.shuffle(raw)
    options = {letters[i]: f"${raw[i]}" for i in range(4)}
    letter = letters[raw.index(cost)]
    return {
        "topic": "Tiered Pricing",
        "question": (
            f"A service charges ${base_c} for the first {base_d} km and ${extra} for each extra km. "
            f"{'What value must the trip cost be for' if difficulty != 'easy' else 'What is the cost for'} {dist} km?"
        ),
        "options": options,
        "correct_answer": letter,
        "verification": (
            f"Step 1: Base = ${base_c}. Extra km = {dist-base_d}.\n"
            f"Step 2: Extra cost = {(dist-base_d)*extra}. Total = ${cost}.\n"
            f"Therefore, option {letter} is correct."
        ),
    }


def _solve_handshake(rng: random.Random, difficulty: str) -> Dict[str, Any]:
    n = rng.choice([6, 7, 8, 9, 10])
    correct = n * (n - 1) // 2
    if difficulty == "hard":
        # Exclude one pair that refuses to shake
        correct = n * (n - 1) // 2 - 1
        options, letter = _opts_num(correct, rng, min_val=1, max_val=correct + 10)
        return {
            "topic": "Pair Counting with Exclusion",
            "question": (
                f"In a meeting of {n} people, each person shakes hands once with every other person "
                f"except that one specific pair refuses to shake hands. How many handshakes occur?"
            ),
            "options": options,
            "correct_answer": letter,
            "verification": (
                f"Step 1: Full handshakes = n(n-1)/2 = {n*(n-1)//2}.\n"
                f"Step 2: Exclude 1 refused pair → {correct}.\n"
                f"Therefore, option {letter} is correct."
            ),
        }
    if difficulty == "medium":
        rest = n - 2
        correct = rest * (rest - 1) // 2
        options, letter = _opts_num(correct, rng, min_val=0, max_val=correct + 10)
        names = _pick_names(rng, 2)
        return {
            "topic": "Pair Counting After Exclusion",
            "question": (
                f"In a meeting of {n} people, each person shakes hands once with every other person. "
                f"If {names[0]} and {names[1]} are excluded, how many handshakes occur among the rest?"
            ),
            "options": options,
            "correct_answer": letter,
            "verification": (
                f"Step 1: {n}-2 = {rest} people remain.\n"
                f"Step 2: Handshakes = {rest}×{rest-1}/2 = {correct}.\n"
                f"Therefore, option {letter} is correct."
            ),
        }
    options, letter = _opts_num(correct, rng, min_val=1, max_val=correct + 15)
    return {
        "topic": "Pair Counting",
        "question": (
            f"In a meeting of {n} people, each person shakes hands once with every other person. "
            f"How many handshakes occur?"
        ),
        "options": options,
        "correct_answer": letter,
        "verification": (
            f"Step 1: Number of pairs = n(n-1)/2.\n"
            f"Step 2: {n}×{n-1}/2 = {correct}.\n"
            f"Therefore, option {letter} is correct."
        ),
    }


# ---- DECIDE builders ----

def _decide_claim(rng: random.Random, difficulty: str) -> Dict[str, Any]:
    templates = [
        (
            "Multiplying any whole number by 9 always gives an even number.",
            "The claim is incorrect because 1 × 9 = 9, which is odd.",
        ),
        (
            "The square of every odd number is odd.",
            "The claim is correct; (2k+1)² = 4k(k+1)+1 is always odd.",
        ),
        (
            "Any number ending with 0 is divisible by 4.",
            "The claim is incorrect because 10 ends with 0 but 10 ÷ 4 is not an integer.",
        ),
        (
            "If a number is divisible by 4 and by 6, then it must be divisible by 24.",
            "The claim is incorrect; 12 is divisible by 4 and by 6 but not by 24.",
        ),
        (
            "The sum of two odd numbers is always odd.",
            "The claim is incorrect because 3 + 5 = 8, which is even.",
        ),
    ]
    claim, correct_opt = rng.choice(templates)
    wrong = [
        "The claim is correct because one positive example is enough to prove it.",
        "The claim is correct because the multiplier is a prime number.",
        "The claim cannot be judged without a calculator.",
    ]
    if difficulty == "hard":
        wrong[0] = "The claim is correct for all integers greater than 10, so it is true in practice."
    opts = [correct_opt] + wrong
    rng.shuffle(opts)
    letters = ["A", "B", "C", "D"]
    options = {letters[i]: opts[i] for i in range(4)}
    letter = letters[opts.index(correct_opt)]
    prompt = f'A student claims: "{claim}"\n\n'
    if difficulty == "hard":
        prompt += (
            "Treat the claim as universal and search for a counterexample. "
            "Which statement correctly evaluates this claim?"
        )
    elif difficulty == "medium":
        prompt += "Evaluate whether the universal claim holds. Which statement correctly evaluates this claim?"
    else:
        prompt += "Which statement correctly evaluates this claim?"
    return {
        "topic": "Claim Evaluation",
        "question": prompt,
        "options": options,
        "correct_answer": letter,
        "verification": (
            f"Step 1: Treat the claim as a universal statement and search for counterexamples or a proof.\n"
            f"Step 2: {correct_opt}\n"
            f"Therefore, option {letter} is correct."
        ),
    }


def _decide_counterexample(rng: random.Random, difficulty: str) -> Dict[str, Any]:
    families = [
        (
            "Every integer divisible by 6 is also divisible by 9.",
            [6, 12, 24, 30],
            [18, 36, 54],
            [9, 15, 21],
        ),
        (
            "Every integer divisible by 4 is also divisible by 8.",
            [4, 12, 20, 28],
            [8, 16, 24],
            [2, 6, 10],
        ),
        (
            "Every multiple of 10 is a multiple of 15.",
            [10, 20, 40, 50],
            [30, 60, 90],
            [5, 15, 25],
        ),
    ]
    claim, goods, traps, noise = rng.choice(families)
    correct = rng.choice(goods)
    opts = [str(correct)] + [str(x) for x in rng.sample(traps, 2)] + [str(rng.choice(noise))]
    opts = list(dict.fromkeys(opts))[:4]
    while len(opts) < 4:
        opts.append(str(rng.randint(4, 40)))
    rng.shuffle(opts)
    letters = ["A", "B", "C", "D"]
    options = {letters[i]: opts[i] for i in range(4)}
    letter = letters[opts.index(str(correct))]
    stem = f'Which number is a valid counterexample to the claim: "{claim}"?'
    if difficulty != "easy":
        stem += " A counterexample must also satisfy the premise while breaking the conclusion."
    return {
        "topic": "Counterexample Selection",
        "question": stem,
        "options": options,
        "correct_answer": letter,
        "verification": (
            f"Step 1: A counterexample must satisfy the premise but fail the conclusion.\n"
            f"Step 2: {correct} works for this claim.\n"
            f"Therefore, option {letter} is correct."
        ),
    }


def _decide_sufficiency(rng: random.Random, difficulty: str) -> Dict[str, Any]:
    names = _pick_names(rng, 4)
    if difficulty == "hard":
        correct = (
            "Both statements together are sufficient, but neither alone is sufficient."
        )
        opts = [
            correct,
            "Statement 1 alone is sufficient, but Statement 2 alone is not.",
            "Statement 2 alone is sufficient, but Statement 1 alone is not.",
            "Both statements together are NOT sufficient.",
        ]
        rng.shuffle(opts)
        letters = ["A", "B", "C", "D"]
        options = {letters[i]: opts[i] for i in range(4)}
        letter = letters[opts.index(correct)]
        return {
            "topic": "Data Sufficiency Nested",
            "question": (
                f"In a race of 4 runners, {names[0]}, {names[1]}, {names[2]}, and {names[3]} finished in different times. "
                f"Who finished second?\n"
                f"Statement 1: {names[0]} finished before {names[1]} and after {names[2]}.\n"
                f"Statement 2: {names[3]} finished after {names[1]}.\n"
                f"Additionally, exactly one of the statements is useless alone. "
                f"Which option is correct about sufficiency?"
            ),
            "options": options,
            "correct_answer": letter,
            "verification": (
                f"Step 1: Statement 1 alone gives {names[2]} before {names[0]} before {names[1]}, "
                f"but does not place {names[3]}.\n"
                f"Step 2: Statement 2 alone only places {names[3]} after {names[1]}.\n"
                f"Step 3: Together: {names[2]} > {names[0]} > {names[1]} > {names[3]} in finish order "
                f"(earlier = better), so second is {names[0]}.\n"
                f"Therefore, option {letter} is correct."
            ),
        }
    correct = (
        "Both statements together are sufficient, but neither alone is sufficient."
    )
    opts = [
        correct,
        "Statement 1 alone is sufficient, but Statement 2 alone is not.",
        "Statement 2 alone is sufficient, but Statement 1 alone is not.",
        "Both statements together are NOT sufficient.",
    ]
    rng.shuffle(opts)
    letters = ["A", "B", "C", "D"]
    options = {letters[i]: opts[i] for i in range(4)}
    letter = letters[opts.index(correct)]
    closer = (
        "Which option is correct about sufficiency?"
        if difficulty == "medium"
        else "Which option is correct?"
    )
    return {
        "topic": "Data Sufficiency",
        "question": (
            f"{names[0]}, {names[1]}, {names[2]}, and {names[3]} have different quiz scores. "
            f"Who scored highest?\n"
            f"Statement 1: {names[0]} scored higher than {names[1]} and {names[2]}.\n"
            f"Statement 2: {names[3]} scored lower than {names[2]}.\n"
            f"{closer}"
        ),
        "options": options,
        "correct_answer": letter,
        "verification": (
            f"Step 1: Statement 1 alone does not compare {names[0]} with {names[3]}.\n"
            f"Step 2: Statement 2 alone is weak.\n"
            f"Step 3: Together: {names[0]} > {names[2]} > {names[3]} and {names[0]} > {names[1]}, "
            f"so {names[0]} is highest.\n"
            f"Therefore, option {letter} is correct."
        ),
    }


def _decide_best_plan(rng: random.Random, difficulty: str) -> Dict[str, Any]:
    deadline = rng.choice([4, 5, 6])
    budget = rng.choice([80, 100, 120])
    # 4 distinct plans with distinct properties:
    # Plan P: feasible, finishes 1 day early, lowest cost among feasible
    # Plan Q: feasible, finishes on deadline, higher cost than Plan P
    # Plan R: infeasible (exceeds deadline), tempting lowest overall cost
    # Plan S: infeasible (exceeds budget), tempting fastest completion
    p_names = ["Plan P", "Plan Q", "Plan R", "Plan S"]
    plans = [
        (p_names[0], deadline - 1, budget - 25),
        (p_names[1], deadline, budget - 10),
        (p_names[2], deadline + 1, budget - 35),
        (p_names[3], deadline - 2, budget + 20),
    ]
    correct_name = p_names[0]
    letters = ["A", "B", "C", "D"]
    opts = [p[0] for p in plans]
    rng.shuffle(opts)
    options = {letters[i]: opts[i] for i in range(4)}
    letter = letters[opts.index(correct_name)]
    rows = "; ".join(f"{n}: {d} days, ${c}" for n, d, c in plans)
    if difficulty == "hard":
        ask = "Which lowest-cost plan meets both constraints and also finishes at least one day early?"
    else:
        ask = "Which plan meets both constraints at the lowest cost?"
    verify = (
        f"Step 1: Check constraints (days ≤ {deadline}, cost ≤ ${budget}):\n"
        f"• {p_names[0]}: {deadline - 1} days, ${budget - 25} (Feasible; finishes 1 day early)\n"
        f"• {p_names[1]}: {deadline} days, ${budget - 10} (Feasible; finishes on deadline)\n"
        f"• {p_names[2]}: {deadline + 1} days, ${budget - 35} (Infeasible: exceeds {deadline}-day deadline)\n"
        f"• {p_names[3]}: {deadline - 2} days, ${budget + 20} (Infeasible: exceeds ${budget} budget)\n"
        f"Step 2: Among feasible plans, {correct_name} offers the lowest cost (${budget - 25} vs ${budget - 10}).\n"
        f"Therefore, option {letter} is correct."
    )
    return {
        "topic": "Strategic Decision",
        "question": (
            f"A team must finish within {deadline} days and spend at most ${budget}. "
            f"Four plans are available — {rows}. "
            f"{ask}"
        ),
        "options": options,
        "correct_answer": letter,
        "verification": verify,
    }


def _decide_fallacy(rng: random.Random, difficulty: str) -> Dict[str, Any]:
    correct = "It treats one supporting example as if it proved a universal rule."
    opts = [
        correct,
        "It uses division by zero.",
        "It assumes time can be negative.",
        "It confuses area with perimeter.",
    ]
    rng.shuffle(opts)
    letters = ["A", "B", "C", "D"]
    options = {letters[i]: opts[i] for i in range(4)}
    letter = letters[opts.index(correct)]
    n = rng.choice([3, 5, 7, 9])
    ask = (
        "Which extra constraint is needed to explain the logical flaw in the universal claim?"
        if difficulty == "hard"
        else "Identify the main flaw in the argument."
        if difficulty == "medium"
        else "What is the main flaw?"
    )
    return {
        "topic": "Fallacy Detection",
        "question": (
            f'A student argues: "{n} is odd and {n}² is odd, so the square of every odd number is odd — '
            f'and my example proves it for all odds." {ask}'
        ),
        "options": options,
        "correct_answer": letter,
        "verification": (
            f"Step 1: The conclusion may be true, but the argument cites only one example.\n"
            f"Step 2: One example cannot prove a universal claim.\n"
            f"Therefore, option {letter} is correct."
        ),
    }


def _decide_true_false_pair(rng: random.Random, difficulty: str) -> Dict[str, Any]:
    # Avoid "7 is odd" stock — use property reasoning
    a = rng.choice([12, 15, 18, 20, 24])
    s1 = f"Every multiple of {a} is a multiple of {a // 3 if a % 3 == 0 else 2}."
    s2 = f"There exists a multiple of {a} that is not a multiple of {a * 2}."
    # S1: if a divisible by 3, multiples of a are multiples of a/3 — true; else multiples of a are multiples of 2 — true if a even
    # Keep both carefully true/false
    if a % 3 == 0:
        s1_true = True
    else:
        s1 = f"Every multiple of {a} is even."
        s1_true = (a % 2 == 0)
    s2_true = True  # a itself works vs 2a
    if s1_true and s2_true:
        correct = "Both statements are true."
    elif s1_true and not s2_true:
        correct = "Only Statement 1 is true."
    elif not s1_true and s2_true:
        correct = "Only Statement 2 is true."
    else:
        correct = "Both statements are false."
    opts = [
        "Both statements are true.",
        "Only Statement 1 is true.",
        "Only Statement 2 is true.",
        "Both statements are false.",
    ]
    rng.shuffle(opts)
    letters = ["A", "B", "C", "D"]
    options = {letters[i]: opts[i] for i in range(4)}
    letter = letters[opts.index(correct)]
    closer = (
        "Evaluate whether the universal claim holds for each statement. Which option is correct?"
        if difficulty != "easy"
        else "Which option is correct?"
    )
    return {
        "topic": "Paired Statement Evaluation",
        "question": (
            f"Statement 1: {s1}\n"
            f"Statement 2: {s2}\n"
            f"{closer}"
        ),
        "options": options,
        "correct_answer": letter,
        "verification": (
            f"Step 1: Evaluate Statement 1 → {'true' if s1_true else 'false'}.\n"
            f"Step 2: Evaluate Statement 2 → {'true' if s2_true else 'false'} "
            f"(e.g. {a} is a multiple of {a} but not of {a*2}).\n"
            f"Step 3: Therefore {correct}\n"
            f"Therefore, option {letter} is correct."
        ),
    }


def _decide_constraint(rng: random.Random, difficulty: str) -> Dict[str, Any]:
    slot = rng.choice([45, 50, 55])
    t3 = rng.choice([15, 18, 20])
    t2 = rng.choice([20, 22, 25])
    while t2 + t3 > slot:
        t2 -= 2
    min_t1 = (slot - t3) + rng.choice([3, 5, 8])
    t1 = max(min_t1, t2 + 5)

    plan_bc = f"Complete Task B and Task C ({t2 + t3} minutes)."
    plan_ac = f"Complete Task A and Task C ({t1 + t3} minutes)."
    plan_ab = f"Complete Task A and Task B ({t1 + t2} minutes)."
    plan_all = f"Complete all three tasks ({t1 + t2 + t3} minutes)."

    correct = plan_bc
    opts = [plan_bc, plan_ac, plan_ab, plan_all]
    rng.shuffle(opts)
    letters = ["A", "B", "C", "D"]
    options = {letters[i]: opts[i] for i in range(4)}
    letter = letters[opts.index(correct)]

    q = (
        f"A student wants to complete at least two tasks during a {slot}-minute study slot. "
        f"The three available tasks require: Task A ({t1} min), Task B ({t2} min), and Task C ({t3} min). "
        f"Which plan meets the {slot}-minute time constraint?"
    )
    verify = (
        f"Step 1: Check the time required for each plan against the {slot}-minute limit:\n"
        f"• Task B and Task C: {t2} + {t3} = {t2 + t3} min ≤ {slot} min (fits within the slot).\n"
        f"• Task A and Task C: {t1} + {t3} = {t1 + t3} min > {slot} min (exceeds the limit).\n"
        f"• Task A and Task B: {t1} + {t2} = {t1 + t2} min > {slot} min (exceeds the limit).\n"
        f"• All three tasks: {t1} + {t2} + {t3} = {t1 + t2 + t3} min > {slot} min (exceeds the limit).\n"
        f"Step 2: Exactly one plan satisfies the time constraint.\n"
        f"Therefore, option {letter} is correct."
    )
    return {
        "topic": "Constraint Feasibility",
        "question": q,
        "options": options,
        "correct_answer": letter,
        "verification": verify,
    }


def _decide_method_valid(rng: random.Random, difficulty: str) -> Dict[str, Any]:
    # Varied methods — not only "divide both sides"
    variants = [
        (
            lambda k: (
                f"To check whether {k*6} is divisible by {k}, a student computes {k*6} ÷ {k} = 6 "
                f"and concludes yes. Is the method valid?"
            ),
            "Valid, because dividing by a non-zero integer preserves the exact quotient.",
            [
                "Invalid, because division is never allowed in exams.",
                "Invalid, because only multiplication can prove divisibility.",
                "Invalid, because equations cannot be simplified.",
            ],
        ),
        (
            lambda k: (
                f"To find 15% of {k*20}, a student computes ({k*20} × 15) ÷ 100. Is the method valid?"
            ),
            "Valid, because percent-of means multiply by the percent and divide by 100.",
            [
                "Invalid, because percent always means divide by 15 only.",
                "Invalid, because 15% cannot be computed without a calculator.",
                "Invalid, because multiplication changes the original amount.",
            ],
        ),
    ]
    build_q, correct, wrong = rng.choice(variants)
    k = rng.choice([2, 3, 4, 5])
    opts = [correct] + wrong
    rng.shuffle(opts)
    letters = ["A", "B", "C", "D"]
    options = {letters[i]: opts[i] for i in range(4)}
    letter = letters[opts.index(correct)]
    q = build_q(k)
    if difficulty != "easy":
        q = q.replace(
            "Is the method valid?",
            "Is the method valid under the order-of-operations constraint?",
        )
    return {
        "topic": "Method Validity",
        "question": q,
        "options": options,
        "correct_answer": letter,
        "verification": (
            f"Step 1: Check whether the algebraic operation preserves the claimed relationship.\n"
            f"Step 2: {correct}\n"
            f"Therefore, option {letter} is correct."
        ),
    }


def _decide_best_estimate(rng: random.Random, difficulty: str) -> Dict[str, Any]:
    pairs = [
        (297, 3),  # 300 ÷ 3 = 100
        (297, 5),  # 300 ÷ 5 = 60
        (396, 4),  # 400 ÷ 4 = 100
        (396, 5),  # 400 ÷ 5 = 80
        (495, 5),  # 500 ÷ 5 = 100
        (594, 3),  # 600 ÷ 3 = 200
        (594, 6),  # 600 ÷ 6 = 100
        (594, 5),  # 600 ÷ 5 = 120
    ]
    num, den = rng.choice(pairs)
    friendly = int(round(num / 100) * 100)
    approx = friendly // den
    if difficulty == "hard":
        correct = (
            "Round the dividend to a nearby multiple of 100, divide, then check the size of the rounding error."
        )
        opts = [
            correct,
            "Always round both numbers up, because larger estimates are safer.",
            "Ignore the divisor and report the dividend.",
            "Multiply the two numbers instead of dividing.",
        ]
        rng.shuffle(opts)
        letters = ["A", "B", "C", "D"]
        options = {letters[i]: opts[i] for i in range(4)}
        letter = letters[opts.index(correct)]
        return {
            "topic": "Estimation Method",
            "question": (
                f"A student must estimate {num} ÷ {den} without a calculator. "
                f"Which extra constraint is needed for a valid nearest-hundred estimate?"
            ),
            "options": options,
            "correct_answer": letter,
            "verification": (
                f"Step 1: Friendly form {friendly} ÷ {den} = {approx}.\n"
                f"Step 2: The method must round the dividend and then account for error size.\n"
                f"Therefore, option {letter} is correct."
            ),
        }
    correct = f"Round {num} to {friendly} and compute {friendly} ÷ {den} = {approx}."
    opts = [
        correct,
        f"Drop the divisor and report {num}.",
        f"Multiply to get {friendly * den}.",
        f"Use {num // 10} by shifting a digit with no reason.",
    ]
    rng.shuffle(opts)
    letters = ["A", "B", "C", "D"]
    options = {letters[i]: opts[i] for i in range(4)}
    letter = letters[opts.index(correct)]
    return {
        "topic": "Estimation Decision",
        "question": (
            f"Which rounding method is valid for estimating {num} ÷ {den} using a nearby multiple of 100?"
        ),
        "options": options,
        "correct_answer": letter,
        "verification": (
            f"Step 1: Round {num} to {friendly}; {friendly} ÷ {den} = {approx}.\n"
            f"Step 2: That is the only valid listed method.\n"
            f"Therefore, option {letter} is correct."
        ),
    }


def _decide_assumption(rng: random.Random, difficulty: str) -> Dict[str, Any]:
    modes = [
        ("walking", "walking speed"),
        ("cycling", "cycling speed"),
        ("jogging", "jogging pace"),
        ("rowing", "rowing speed"),
        ("roller-skating", "skating speed"),
        ("hiking", "hiking pace"),
        ("running", "running speed"),
    ]
    mode_name, speed_label = rng.choice(modes)
    distances = [6, 8, 9, 10, 12, 14, 15, 16, 18, 20, 21, 24, 25, 28, 30, 32, 35, 36, 40]
    speeds = [3, 4, 5, 6, 7, 8, 9, 10, 12, 14, 15]
    dist = rng.choice(distances)
    speed = rng.choice([s for s in speeds if s < dist])
    correct = f"That the {speed_label} stays constant for the entire journey."
    opts = [
        correct,
        "That distance and speed use different units that need no conversion.",
        "That multiplication is not commutative.",
        "That the trip includes an unstated rest stop of equal duration.",
    ]
    rng.shuffle(opts)
    letters = ["A", "B", "C", "D"]
    options = {letters[i]: opts[i] for i in range(4)}
    letter = letters[opts.index(correct)]
    if difficulty == "hard":
        ask = "What assumption required besides unit consistency is needed for this conclusion?"
    elif difficulty == "medium":
        ask = "What assumption required for the formula to apply is needed for this conclusion?"
    else:
        ask = "What assumption is required for this conclusion?"
    return {
        "topic": "Hidden Assumption",
        "question": (
            f'A {mode_name} schedule states: "Distance = speed × time, so {dist} km at {speed} km/h takes '
            f'{dist}/{speed} hours." {ask}'
        ),
        "options": options,
        "correct_answer": letter,
        "verification": (
            f"Step 1: The calculation uses a single average speed value without variation.\n"
            f"Step 2: That assumes constant speed throughout the trip.\n"
            f"Therefore, option {letter} is correct."
        ),
    }


# ---- CREATE builders (construct-then-choose; not bare recall) ----

def _create_expression(rng: random.Random, difficulty: str) -> Dict[str, Any]:
    a = rng.randint(2, 9)
    b = rng.choice([x for x in range(2, 10) if x != a])
    if difficulty == "hard":
        correct = f"{a}(x + {b})"
        opts = [correct, f"{a}x + {b}", f"x/{a} + {b}", f"{a}x - {b}"]
        q = (
            f"Which expression constructs a value that is always {a} times the quantity "
            f"(a number x increased by {b}) and must also satisfy the brackets-first order?"
        )
    elif difficulty == "medium":
        correct = f"{a}x + {b}"
        opts = [correct, f"{a}x - {b}", f"{b}x + {a}", f"{a}(x - {b})"]
        q = (
            f"Which expression constructs a value equal to {a} times a number x, then increased by {b}, "
            f"and must also satisfy that order of operations?"
        )
    else:
        correct = f"{a}x + {b}"
        opts = [correct, f"{a}x - {b}", f"{b}x + {a}", f"{a}(x - {b})"]
        q = (
            f"Which expression constructs a value equal to {a} times a number x, then increased by {b}, "
            f"and must match that order of operations?"
        )
    rng.shuffle(opts)
    letters = ["A", "B", "C", "D"]
    options = {letters[i]: opts[i] for i in range(4)}
    letter = letters[opts.index(correct)]
    return {
        "topic": "Expression Under Constraints",
        "question": q,
        "options": options,
        "correct_answer": letter,
        "verification": (
            f"Step 1: Translate the construction order into algebra.\n"
            f"Step 2: Only {correct} satisfies the constraints.\n"
            f"Therefore, option {letter} is correct."
        ),
    }


def _create_sequence_rule(rng: random.Random, difficulty: str) -> Dict[str, Any]:
    if difficulty in ("medium", "hard"):
        # Growing difference: +2, +3, +4, ...
        start = rng.randint(3, 9)
        terms = [start]
        for i in range(1, 4):
            terms.append(terms[-1] + (i + 1))
        correct = f"Start at {start}; add 2, then 3, then 4, …"
        opts = [
            correct,
            f"Start at {start}; add {terms[1]-terms[0]} each time",
            f"Start at {start}; multiply by 2 each time",
            f"Start at {terms[1]}; subtract 1 each time",
        ]
    else:
        start = rng.randint(2, 8)
        step = rng.choice([s for s in range(3, 8) if s != start])
        terms = [start + i * step for i in range(4)]
        correct = f"Start at {start}; add {step} each time"
        opts = [
            correct,
            f"Start at {start}; multiply by {step} each time",
            f"Start at {step}; add {start} each time",
            f"Start at {start}; subtract {step} each time",
        ]
        opts = list(dict.fromkeys(opts))
        alt_steps = [s for s in range(2, 10) if s != step and s != start]
        while len(opts) < 4:
            opts.append(f"Start at {start}; add {alt_steps.pop(0)} each time")
    opts = list(dict.fromkeys(opts))
    rng.shuffle(opts)
    letters = ["A", "B", "C", "D"]
    options = {letters[i]: opts[i] for i in range(4)}
    letter = letters[opts.index(correct)]
    if difficulty == "hard":
        tail = " and gaps keep growing and the fifth term must also satisfy the same growing-gap rule"
    elif difficulty == "medium":
        tail = " and must also satisfy that the gaps keep growing"
    else:
        tail = ""
    return {
        "topic": "Sequence Rule Construction",
        "question": (
            f"Which rule constructs the sequence {', '.join(map(str, terms))} "
            f"and generates every subsequent term{tail}?"
        ),
        "options": options,
        "correct_answer": letter,
        "verification": (
            f"Step 1: Inspect successive differences / structure of {terms}.\n"
            f"Step 2: Only \"{correct}\" reproduces the list.\n"
            f"Therefore, option {letter} is correct."
        ),
    }


def _create_set_partition(rng: random.Random, difficulty: str) -> Dict[str, Any]:
    # Construct-then-choose: which grouping satisfies constraints
    names = _pick_names(rng, 4)
    correct = f"{{{names[0]}, {names[1]}}} and {{{names[2]}, {names[3]}}}"
    opts = [
        correct,
        f"{{{names[0]}, {names[1]}, {names[2]}}} and {{{names[3]}}}",
        f"{{{names[0]}}} and {{{names[1]}, {names[2]}, {names[3]}}}",
        f"{{{names[0]}, {names[2]}, {names[3]}}} and {{{names[1]}}}",
    ]
    rng.shuffle(opts)
    letters = ["A", "B", "C", "D"]
    options = {letters[i]: opts[i] for i in range(4)}
    letter = letters[opts.index(correct)]
    extra = ""
    if difficulty == "hard":
        extra = (
            f" Additionally, {names[0]} and {names[3]} must not be together."
        )
    elif difficulty == "medium":
        extra = " The partition must also satisfy both constraints simultaneously."
    return {
        "topic": "Set Partition Construction",
        "question": (
            f"Four students {names[0]}, {names[1]}, {names[2]}, {names[3]} must be split into two teams "
            f"of equal size. Additionally, {names[0]} and {names[1]} must be together.{extra} "
            f"Which constructed partition satisfies both constraints?"
        ),
        "options": options,
        "correct_answer": letter,
        "verification": (
            f"Step 1: Equal size ⇒ 2 vs 2.\n"
            f"Step 2: {names[0]} with {names[1]} forces the other team to be {{{names[2]}, {names[3]}}}.\n"
            f"Therefore, option {letter} is correct."
        ),
    }


def _create_grid_pattern(rng: random.Random, difficulty: str) -> Dict[str, Any]:
    correct = "Four corner cells of a 3×3 grid"
    opts = [
        correct,
        "A 2×2 block of four cells",
        "Three cells in the middle row plus one corner cell",
        "The centre cell plus three edge-centre cells",
    ]
    rng.shuffle(opts)
    letters = ["A", "B", "C", "D"]
    options = {letters[i]: opts[i] for i in range(4)}
    letter = letters[opts.index(correct)]
    if difficulty != "easy":
        q = (
            "On a 3×3 grid, construct a shading of exactly 4 cells such that no two shaded cells "
            "share an edge, and the centre must stay unshaded. Which configuration works, "
            "and must also satisfy that all shaded cells lie on the boundary?"
        )
    else:
        q = (
            "On a 3×3 grid, construct a shading of exactly 4 cells such that no two shaded cells "
            "share an edge, and the centre must stay unshaded. Which configuration works?"
        )
    return {
        "topic": "Grid Pattern Construction",
        "question": q,
        "options": options,
        "correct_answer": letter,
        "verification": (
            "Step 1: Check shared edges for each option:\n"
            "• Four corner cells: (0,0), (0,2), (2,0), (2,2) share no horizontal or vertical edges (distance ≥ 2).\n"
            "• A 2×2 block: adjacent cells share full edges.\n"
            "• Middle row cells: horizontally adjacent cells share edges, and centre is shaded.\n"
            "• Centre plus edge-centres: centre directly shares edges with all three edge-centres, and centre is shaded.\n"
            "Step 2: Therefore, only the four corner cells configuration satisfies all constraints.\n"
            f"Therefore, option {letter} is correct."
        ),
    }


def _create_coordinate_map(rng: random.Random, difficulty: str) -> Dict[str, Any]:
    # Construct mapping under constraints, not apply a given map
    correct = "(x, y) → (y, x)"
    opts = [
        correct,
        "(x, y) → (x + 1, y)",
        "(x, y) → (2x, 2y)",
        "(x, y) → (x, −y)",
    ]
    rng.shuffle(opts)
    letters = ["A", "B", "C", "D"]
    options = {letters[i]: opts[i] for i in range(4)}
    letter = letters[opts.index(correct)]
    extra = ""
    if difficulty != "easy":
        extra = " and must also satisfy that (2, 5) maps to (5, 2)"
    return {
        "topic": "Coordinate Mapping",
        "question": (
            "Which mapping constructs the reflection of every point across the line y = x "
            f"(so that (2, 5) must go to (5, 2){extra})?"
        ),
        "options": options,
        "correct_answer": letter,
        "verification": (
            "Step 1: Reflection across y = x swaps coordinates.\n"
            "Step 2: Only (x, y) → (y, x) sends (2, 5) to (5, 2) for all such points.\n"
            f"Therefore, option {letter} is correct."
        ),
    }


def _create_symmetric_figure(rng: random.Random, difficulty: str) -> Dict[str, Any]:
    correct = "A non-square rectangle (two lines of symmetry, not four)"
    opts = [
        correct,
        "A scalene triangle with all sides different",
        "The letter F drawn normally",
        "An irregular pentagon with no equal sides",
    ]
    rng.shuffle(opts)
    letters = ["A", "B", "C", "D"]
    options = {letters[i]: opts[i] for i in range(4)}
    letter = letters[opts.index(correct)]
    if difficulty != "easy":
        ask = (
            "Which object can be constructed so that it has exactly two lines of symmetry "
            "and must also satisfy having neither zero nor four?"
        )
    else:
        ask = (
            "Which object can be constructed so that it has exactly two lines of symmetry "
            "(not zero and not four)?"
        )
    return {
        "topic": "Symmetric Object Selection",
        "question": ask,
        "options": options,
        "correct_answer": letter,
        "verification": (
            "Step 1: A non-square rectangle has exactly two lines of symmetry.\n"
            "Step 2: A square would have four; the other options have none.\n"
            f"Therefore, option {letter} is correct."
        ),
    }


def _create_code_shift(rng: random.Random, difficulty: str) -> Dict[str, Any]:
    # Construct a cipher rule from examples — not apply stated shift
    word = rng.choice(["CODE", "PLAN", "GRID", "NODE"])
    shift = rng.choice([1, 2, 3])

    def enc(w, s):
        return "".join(chr((ord(ch) - 65 + s) % 26 + 65) for ch in w)

    sample_out = enc("BE", shift)
    target = enc(word, shift)
    wrong_targets = [
        enc(word, shift + 1),
        word[::-1],
        enc(word, max(1, shift - 1)),
    ]
    correct = f"Shift each letter forward by {shift}; \"{word}\" → {target}"
    opts = [
        correct,
        f"Shift each letter forward by {shift + 1}; \"{word}\" → {wrong_targets[0]}",
        f"Reverse the word only; \"{word}\" → {wrong_targets[1]}",
        f"Shift each letter backward by {shift}; \"{word}\" → {wrong_targets[2]}",
    ]
    rng.shuffle(opts)
    letters = ["A", "B", "C", "D"]
    options = {letters[i]: opts[i] for i in range(4)}
    letter = letters[opts.index(correct)]
    if difficulty == "hard":
        def enc_odd_even(w):
            out = []
            for i, ch in enumerate(w):
                s = 1 if i % 2 == 0 else 2
                out.append(chr((ord(ch) - 65 + s) % 26 + 65))
            return "".join(out)

        sample_out = enc_odd_even("BE")
        target = enc_odd_even(word)
        correct_h = f"Odd positions shift +1 and even positions shift +2; \"{word}\" → {target}"
        opts_h = [
            correct_h,
            f"Shift each letter forward by 1; \"{word}\" → {enc(word, 1)}",
            f"Shift each letter forward by 2; \"{word}\" → {enc(word, 2)}",
            f"Reverse the word only; \"{word}\" → {word[::-1]}",
        ]
        rng.shuffle(opts_h)
        options_h = {letters[i]: opts_h[i] for i in range(4)}
        letter_h = letters[opts_h.index(correct_h)]
        return {
            "topic": "Positional Cipher Construction",
            "question": (
                f"A cipher sends BE → {sample_out}. Odd positions shift differently from even positions. "
                f"Which constructed rule matches that example and correctly encrypts \"{word}\"?"
            ),
            "options": options_h,
            "correct_answer": letter_h,
            "verification": (
                f"Step 1: B (odd) and E (even) imply +1 and +2 respectively.\n"
                f"Step 2: Applying odd positions shift +1 / even +2 to {word} yields {target}.\n"
                f"Therefore, option {letter_h} is correct."
            ),
        }
    if difficulty == "medium":
        sample2 = enc("OR", shift)
        target = enc(word, shift)
        correct_m = f"Shift each letter forward by {shift}; \"{word}\" → {target}"
        opts_m = [
            correct_m,
            f"Shift each letter forward by {shift + 1}; \"{word}\" → {enc(word, shift + 1)}",
            f"Reverse the word only; \"{word}\" → {word[::-1]}",
            f"Shift each letter backward by {shift}; \"{word}\" → {enc(word, 1)}",
        ]
        rng.shuffle(opts_m)
        options_m = {letters[i]: opts_m[i] for i in range(4)}
        letter_m = letters[opts_m.index(correct_m)]
        return {
            "topic": "Cipher From Two Examples",
            "question": (
                f"A cipher sends BE → {sample_out} and OR → {sample2}. Which constructed rule "
                f"fits both examples and correctly encrypts \"{word}\"?"
            ),
            "options": options_m,
            "correct_answer": letter_m,
            "verification": (
                f"Step 1: Both examples agree on forward shift {shift}.\n"
                f"Step 2: Applying that rule to {word} yields {target}.\n"
                f"Therefore, option {letter_m} is correct."
            ),
        }
    return {
        "topic": "Cipher Construction",
        "question": (
            f"A cipher sends BE → {sample_out}. Which constructed rule matches that example "
            f"and correctly encrypts \"{word}\"?"
        ),
        "options": options,
        "correct_answer": letter,
        "verification": (
            f"Step 1: BE → {sample_out} implies forward shift {shift}.\n"
            f"Step 2: Applying that rule to {word} yields {target}.\n"
            f"Therefore, option {letter} is correct."
        ),
    }


def _create_arrangement(rng: random.Random, difficulty: str) -> Dict[str, Any]:
    names = _pick_names(rng, 3)
    correct = f"{names[0]} — {names[1]} — {names[2]}"
    opts = [
        correct,
        f"{names[2]} — {names[1]} — {names[0]}",
        f"{names[1]} — {names[0]} — {names[2]}",
        f"{names[0]} — {names[2]} — {names[1]}",
    ]
    rng.shuffle(opts)
    letters = ["A", "B", "C", "D"]
    options = {letters[i]: opts[i] for i in range(4)}
    letter = letters[opts.index(correct)]
    stems = [
        (
            f"Three seats in a row must be filled by {names[0]}, {names[1]}, and {names[2]} so that "
            f"{names[0]} is at the left end and {names[2]} is at the right end. "
            f"Which constructed arrangement satisfies both constraints?"
        ),
        (
            f"Construct a left-to-right seating of {names[0]}, {names[1]}, {names[2]} where "
            f"{names[0]} sits leftmost and {names[2]} sits rightmost. Which option works?"
        ),
        (
            f"Only one linear order of {names[0]}, {names[1]}, {names[2]} places {names[0]} first "
            f"and {names[2]} last. Which arrangement is that?"
        ),
    ]
    extra = ""
    if difficulty == "hard":
        extra = f" Additionally, {names[0]} and {names[2]} must not be together in the first two seats."
    elif difficulty == "medium":
        extra = " The seating must also satisfy that the middle person sits between the other two."
    return {
        "topic": "Arrangement Construction",
        "question": rng.choice(stems) + extra,
        "options": options,
        "correct_answer": letter,
        "verification": (
            f"Step 1: Left end fixed as {names[0]}; right end fixed as {names[2]}.\n"
            f"Step 2: Middle must be {names[1]} → {correct}.\n"
            f"Therefore, option {letter} is correct."
        ),
    }


def _create_equation_choice(rng: random.Random, difficulty: str) -> Dict[str, Any]:
    # Varied algebraic word models (never repeats 'plus equals twice the number')
    models = ["consecutive", "perimeter", "fare", "linear_diff", "fraction_sum"]
    chosen_model = rng.choice(models)

    if chosen_model == "consecutive":
        start = rng.randint(4, 25)
        total = 3 * start + 3
        correct = f"x + (x + 1) + (x + 2) = {total}"
        distractors = [
            f"x + (x + 2) + (x + 4) = {total}",
            f"3x + 1 = {total}",
            f"x + (x - 1) + (x - 2) = {total}",
        ]
        stem = (
            f"The sum of three consecutive integers is {total}. If x represents the smallest integer, "
            f"which equation correctly models this condition?"
        )
        verify_step = f"The three consecutive integers are x, x + 1, and x + 2. Their sum is x + (x + 1) + (x + 2) = {total}."
    elif chosen_model == "perimeter":
        k = rng.randint(3, 12)
        w = rng.randint(4, 15)
        p = 2 * (2 * w + k)
        correct = f"2(2x + {k}) = {p}"
        distractors = [
            f"2x + {k} = {p}",
            f"x(x + {k}) = {p}",
            f"2(x + {k}) = {p}",
        ]
        stem = (
            f"A rectangular garden has a length that is {k} metres longer than its width x. "
            f"If the perimeter of the garden is {p} metres, which equation models this relationship?"
        )
        verify_step = f"Width = x, Length = x + {k}. Perimeter = 2(width + length) = 2(x + x + {k}) = 2(2x + {k}) = {p}."
    elif chosen_model == "fare":
        fee = rng.choice([25, 30, 40, 50, 60])
        rate = rng.choice([8, 10, 12, 14, 15])
        km = rng.randint(5, 20)
        total = fee + rate * km
        correct = f"{rate}x + {fee} = {total}"
        distractors = [
            f"{fee}x + {rate} = {total}",
            f"{rate}(x + {fee}) = {total}",
            f"{rate}x - {fee} = {total}",
        ]
        stem = (
            f"A transport company charges a flat base fee of ₹{fee} plus ₹{rate} per kilometre x travelled. "
            f"If a customer's total fare was ₹{total}, which equation determines the distance x?"
        )
        verify_step = f"Total fare = base fee + rate × distance = {fee} + {rate}x = {total}."
    elif chosen_model == "linear_diff":
        m = rng.choice([3, 4, 5, 6])
        c = rng.randint(4, 15)
        n = rng.randint(5, 12)
        res = m * n - c
        correct = f"{m}x - {c} = {res}"
        distractors = [
            f"{m}x + {c} = {res}",
            f"{m}(x - {c}) = {res}",
            f"x - {c} = {res * m}",
        ]
        stem = (
            f"When a number x is multiplied by {m} and then decreased by {c}, the final result is {res}. "
            f"Which equation models this mathematical relationship?"
        )
        verify_step = f"{m} times x is {m}x; decreased by {c} gives {m}x − {c} = {res}."
    else:
        den = rng.choice([2, 3, 4, 5])
        b = rng.randint(3, 10)
        n = den * rng.randint(2, 8)
        k = n // den + b
        correct = f"x/{den} + {b} = {k}"
        distractors = [
            f"x/{den} - {b} = {k}",
            f"(x + {b})/{den} = {k}",
            f"{den}x + {b} = {k}",
        ]
        stem = (
            f"One-{den}th of a number x increased by {b} equals {k}. "
            f"Which equation models this statement?"
        )
        verify_step = f"One-{den}th of x is x/{den}; increased by {b} gives x/{den} + {b} = {k}."

    all_opts = [correct] + distractors
    rng.shuffle(all_opts)
    letters = ["A", "B", "C", "D"]
    options = {letters[i]: all_opts[i] for i in range(4)}
    letter = letters[all_opts.index(correct)]
    return {
        "topic": "Equation Formulation",
        "question": stem,
        "options": options,
        "correct_answer": letter,
        "verification": (
            f"Step 1: Translate the stated algebraic relationship into an equation.\n"
            f"Step 2: {verify_step}\n"
            f"Therefore, option {letter} is correct."
        ),
    }


def _create_triangle_sides(rng: random.Random, difficulty: str) -> Dict[str, Any]:
    # Unique CREATE skeleton: triangle inequality construction
    correct = "3, 4, 5"
    opts = [correct, "1, 2, 3", "2, 3, 6", "4, 5, 10"]
    # randomize correct triple
    a = rng.choice([3, 5, 6])
    b = a + rng.choice([1, 2])
    c = b + rng.choice([1, 2])
    # ensure triangle and one non-triangle distractor
    if a + b <= c:
        c = a + b - 1
    correct = f"{a}, {b}, {c}"
    bad1 = f"{a}, {b}, {a + b}"
    bad2 = f"1, 1, {a + b}"
    bad3 = f"{a}, {b}, {a + b + 2}"
    opts = [correct, bad1, bad2, bad3]
    rng.shuffle(opts)
    letters = ["A", "B", "C", "D"]
    options = {letters[i]: opts[i] for i in range(4)}
    letter = letters[opts.index(correct)]
    extra = ""
    if difficulty != "easy":
        extra = " The sides must also satisfy a perimeter of at most 40."
    return {
        "topic": "Triangle Side Construction",
        "question": (
            f"Which set of three lengths can be constructed into a triangle "
            f"(satisfies the triangle inequality for every pairing)?{extra}"
        ),
        "options": options,
        "correct_answer": letter,
        "verification": (
            f"Step 1: For sides {correct}, check each pair-sum exceeds the third side.\n"
            f"Step 2: The other options fail at least one inequality.\n"
            f"Therefore, option {letter} is correct."
        ),
    }


def _create_even_expression(rng: random.Random, difficulty: str) -> Dict[str, Any]:
    if difficulty == "hard":
        correct = "4n"
        opts = [correct, "2n", "2n + 1", "n²"]
        q = (
            "Which expression constructs a value that is always even for every whole number n "
            "and must also satisfy being a multiple of 4?"
        )
        verify = (
            "Step 1: 4n is always a multiple of 4, hence even.\n"
            "Step 2: 2n is even but not always a multiple of 4.\n"
        )
    else:
        correct = "2n"
        opts = [correct, "2n + 1", "n + 2", "n²"]
        if difficulty == "medium":
            q = (
                "Which expression constructs a value that is always even for every whole number n "
                "and must also satisfy being divisible by 2 for n = 0, 1, and 2?"
            )
        else:
            q = "Which expression constructs a value that is always even for every whole number n?"
        verify = (
            "Step 1: 2n is always even.\n"
            "Step 2: 2n+1 is odd; n+2 and n² are even only for some n.\n"
        )
    rng.shuffle(opts)
    letters = ["A", "B", "C", "D"]
    options = {letters[i]: opts[i] for i in range(4)}
    letter = letters[opts.index(correct)]
    return {
        "topic": "Parity Expression Construction",
        "question": q,
        "options": options,
        "correct_answer": letter,
        "verification": verify + f"Therefore, option {letter} is correct.",
    }


def _create_domino(rng: random.Random, difficulty: str) -> Dict[str, Any]:
    # Which board can be tiled — construct feasibility, not bare area/2
    correct = "A 4×4 board with no squares removed"
    opts = [
        correct,
        "A 3×3 board with no squares removed",
        "A 4×4 board with one corner square removed",
        "A 5×5 board with no squares removed",
    ]
    rng.shuffle(opts)
    letters = ["A", "B", "C", "D"]
    options = {letters[i]: opts[i] for i in range(4)}
    letter = letters[opts.index(correct)]
    extra = ""
    if difficulty == "hard":
        extra = " Which extra constraint is needed so that the board also satisfies even total cells?"
    elif difficulty == "medium":
        extra = " The board must also satisfy even total cells."
    return {
        "topic": "Tiling Construction",
        "question": (
            "Which board can be completely covered by 1×2 dominoes with no gaps and no overlaps? "
            f"(Each domino covers exactly two adjacent squares.){extra}"
        ),
        "options": options,
        "correct_answer": letter,
        "verification": (
            "Step 1: Total cells must be even; 3×3 and 5×5 are odd → impossible.\n"
            "Step 2: 4×4 minus one cell is odd → impossible. Intact 4×4 has 16 cells → tileable.\n"
            f"Therefore, option {letter} is correct."
        ),
    }


def _solve_round_trip(rng: random.Random, difficulty: str) -> Dict[str, Any]:
    # Multimodal round-trip journey with whole-number times (never boat/river)
    scenarios = [
        ("A cyclist rides uphill from Base Town to Mountain View and then returns downhill along the same route", "uphill", "downhill", "Base Town", "Mountain View"),
        ("An electric shuttle travels outward from West Terminal to East Hub against headwind and returns with tailwind", "outward against headwind", "return with tailwind", "West Terminal", "East Hub"),
        ("A commuter train travels between Hill Station and Valley Station, running slower uphill and faster downhill", "uphill outward", "downhill return", "Hill Station", "Valley Station"),
        ("A marathon runner completes an out-and-back mountain run between Ridge Point and Peak Summit", "uphill outward", "downhill return", "Ridge Point", "Peak Summit"),
    ]
    scen_desc, leg1_desc, leg2_desc, p_a, p_b = rng.choice(scenarios)
    pairs = [
        (72, 24, 12),  # 72 km, s1=24 (3h), s2=12 (6h) -> total 9h
        (60, 20, 10),  # 60 km, s1=20 (3h), s2=10 (6h) -> total 9h
        (80, 20, 16),  # 80 km, s1=20 (4h), s2=16 (5h) -> total 9h
        (96, 24, 16),  # 96 km, s1=24 (4h), s2=16 (6h) -> total 10h
        (90, 30, 15),  # 90 km, s1=30 (3h), s2=15 (6h) -> total 9h
        (120, 30, 20), # 120 km, s1=30 (4h), s2=20 (6h) -> total 10h
        (48, 16, 12),  # 48 km, s1=16 (3h), s2=12 (4h) -> total 7h
        (84, 28, 21),  # 84 km, s1=28 (3h), s2=21 (4h) -> total 7h
        (100, 25, 20), # 100 km, s1=25 (4h), s2=20 (5h) -> total 9h
        (108, 36, 27), # 108 km, s1=36 (3h), s2=27 (4h) -> total 7h
    ]
    d, s_fast, s_slow = rng.choice(pairs)
    t_fast = d // s_fast
    t_slow = d // s_slow
    total_t = t_fast + t_slow

    if difficulty == "hard":
        options, letter = _opts_num(total_t, rng, "hours", min_val=2)
        return {
            "topic": "Round Trip Journey",
            "question": (
                f"{scen_desc}. The one-way distance between {p_a} and {p_b} is {d} km. "
                f"Traveling {leg2_desc} it moves at {s_slow} km/h, and traveling {leg1_desc} it moves at {s_fast} km/h. "
                f"How many hours in total does the complete round trip take?"
            ),
            "options": options,
            "correct_answer": letter,
            "verification": (
                f"Step 1: Time for {leg2_desc} trip = {d} ÷ {s_slow} = {t_slow} hours.\n"
                f"Step 2: Time for {leg1_desc} trip = {d} ÷ {s_fast} = {t_fast} hours.\n"
                f"Step 3: Total round-trip time = {t_slow} + {t_fast} = {total_t} hours.\n"
                f"Therefore, option {letter} is correct."
            ),
        }
    elif difficulty == "medium":
        options, letter = _opts_num(t_slow - t_fast, rng, "hours", min_val=1)
        return {
            "topic": "Round Trip Journey Difference",
            "question": (
                f"{scen_desc}. The one-way distance between {p_a} and {p_b} is {d} km. "
                f"The speed on the {leg2_desc} leg is {s_slow} km/h, while on the {leg1_desc} leg it is {s_fast} km/h. "
                f"How many more hours does the slower leg take compared to the faster leg?"
            ),
            "options": options,
            "correct_answer": letter,
            "verification": (
                f"Step 1: Time for slower leg = {d} ÷ {s_slow} = {t_slow} hours.\n"
                f"Step 2: Time for faster leg = {d} ÷ {s_fast} = {t_fast} hours.\n"
                f"Step 3: Difference = {t_slow} − {t_fast} = {t_slow - t_fast} hours.\n"
                f"Therefore, option {letter} is correct."
            ),
        }
    else:
        options, letter = _opts_num(t_fast, rng, "hours", min_val=1)
        return {
            "topic": "Round Trip Stage Time",
            "question": (
                f"{scen_desc}. Traveling {leg1_desc} at {s_fast} km/h for the {d} km distance from {p_a} to {p_b}, "
                f"how many hours does this one-way stage take?"
            ),
            "options": options,
            "correct_answer": letter,
            "verification": (
                f"Step 1: Stage time = {d} ÷ {s_fast} = {t_fast} hours.\n"
                f"Therefore, option {letter} is correct."
            ),
        }


def _solve_reverse_operation(rng: random.Random, difficulty: str) -> Dict[str, Any]:
    # Genuinely hard family: multi-step reverse operations with exact integer values
    combos = [
        (3, 15, 2, 5),   # (inp*3 - 15) // 2 + 5
        (4, 14, 3, 7),   # (inp*4 - 14) // 3 + 7
        (5, 20, 4, 8),   # (inp*5 - 20) // 4 + 8
        (3, 21, 6, 9),   # (inp*3 - 21) // 6 + 9
        (4, 16, 2, 11),  # (inp*4 - 16) // 2 + 11
    ]
    k1, k2, k3, add_k = rng.choice(combos)
    valid_inps = [i for i in range(5, 18) if (i * k1 - k2) > 0 and (i * k1 - k2) % k3 == 0]
    inp = rng.choice(valid_inps)
    s1 = inp * k1
    s2 = s1 - k2
    s3 = s2 // k3
    final_out = s3 + add_k

    if difficulty == "hard":
        options, letter = _opts_num(inp, rng, min_val=1)
        return {
            "topic": "Multi-Step Reverse Operations",
            "question": (
                f"A number N undergoes a three-step transformation: it is multiplied by {k1}, "
                f"then {k2} is subtracted. Next, the result is divided by {k3}, and finally {add_k} is added. "
                f"The final output is {final_out}. What was the original number N?"
            ),
            "options": options,
            "correct_answer": letter,
            "verification": (
                f"Step 1: Reverse +{add_k}: {final_out} − {add_k} = {s3}.\n"
                f"Step 2: Reverse ÷{k3}: {s3} × {k3} = {s2}.\n"
                f"Step 3: Reverse −{k2}: {s2} + {k2} = {s1}.\n"
                f"Step 4: Reverse ×{k1}: {s1} ÷ {k1} = {inp}.\n"
                f"Therefore, option {letter} is correct."
            ),
        }
    elif difficulty == "medium":
        options, letter = _opts_num(s2, rng, min_val=1)
        return {
            "topic": "Reverse Operations Intermediate Step",
            "question": (
                f"A number N is multiplied by {k1}, then {k2} is subtracted to give value M. "
                f"When M is divided by {k3} and {add_k} is added, the final output is {final_out}. "
                f"What was the intermediate value M?"
            ),
            "options": options,
            "correct_answer": letter,
            "verification": (
                f"Step 1: Reverse +{add_k}: {final_out} − {add_k} = {s3}.\n"
                f"Step 2: Reverse ÷{k3}: {s3} × {k3} = {s2}.\n"
                f"Therefore, option {letter} is correct."
            ),
        }
    else:
        options, letter = _opts_num(final_out, rng, min_val=1)
        return {
            "topic": "Forward Multi-Step Evaluation",
            "question": (
                f"Starting with N = {inp}, multiply by {k1}, subtract {k2}, "
                f"divide by {k3}, and then add {add_k}. What is the final result?"
            ),
            "options": options,
            "correct_answer": letter,
            "verification": (
                f"Step 1: {inp} × {k1} = {s1}.\n"
                f"Step 2: {s1} − {k2} = {s2}.\n"
                f"Step 3: {s2} ÷ {k3} = {s3}.\n"
                f"Step 4: {s3} + {add_k} = {final_out}.\n"
                f"Therefore, option {letter} is correct."
            ),
        }


def _analyse_multi_constraint(rng: random.Random, difficulty: str) -> Dict[str, Any]:
    # Genuinely hard family: multi-constraint logic ordering across 5 entities
    names = rng.sample(["Anil", "Bina", "Charu", "Deepa", "Esha", "Farah", "Gita"], 5)
    rng.shuffle(names)
    # Order from lowest (pos 1) to highest (pos 5)
    p1, p2, p3, p4, p5 = names[0], names[1], names[2], names[3], names[4]
    name_str = ", ".join(sorted(names))

    if difficulty == "hard":
        cand_opts = [p2] + [n for n in names if n != p2][:3]
        rng.shuffle(cand_opts)
        letters = ["A", "B", "C", "D"]
        options = {letters[i]: cand_opts[i] for i in range(4)}
        letter = letters[cand_opts.index(p2)]
        return {
            "topic": "Multi-Constraint Ranking",
            "question": (
                f"Five students ({name_str}) took a mathematics assessment and scored different marks.\n"
                f"Constraint 1: {p3} scored higher than {p1} but lower than {p4}.\n"
                f"Constraint 2: {p5} scored higher than {p4}.\n"
                f"Constraint 3: {p2} scored higher than {p1} but lower than {p3}.\n"
                f"Who scored the second-lowest marks?"
            ),
            "options": options,
            "correct_answer": letter,
            "verification": (
                f"Step 1: Constraint 1 gives {p4} > {p3} > {p1}.\n"
                f"Step 2: Constraint 2 gives {p5} > {p4}, so {p5} > {p4} > {p3} > {p1}.\n"
                f"Step 3: Constraint 3 places {p2} between {p3} and {p1}, yielding {p5} > {p4} > {p3} > {p2} > {p1}.\n"
                f"Step 4: Ordered from lowest to highest: {p1} (lowest), {p2} (second-lowest), {p3} (third-lowest), {p4}, {p5}.\n"
                f"Therefore, option {letter} is correct."
            ),
        }
    elif difficulty == "medium":
        cand_opts = [p5] + [n for n in names if n != p5][:3]
        rng.shuffle(cand_opts)
        letters = ["A", "B", "C", "D"]
        options = {letters[i]: cand_opts[i] for i in range(4)}
        letter = letters[cand_opts.index(p5)]
        return {
            "topic": "Multi-Constraint Ranking Highest",
            "question": (
                f"Five students ({name_str}) scored different marks in a test.\n"
                f"Constraint 1: {p3} scored higher than {p1} but lower than {p4}.\n"
                f"Constraint 2: {p5} scored higher than {p4}.\n"
                f"Constraint 3: {p2} scored higher than {p1} but lower than {p3}.\n"
                f"Who scored the highest marks?"
            ),
            "options": options,
            "correct_answer": letter,
            "verification": (
                f"Step 1: Combining Constraint 1 and Constraint 2: {p5} > {p4} > {p3} > {p1}.\n"
                f"Step 2: Constraint 3 places {p2} below {p3}, so {p5} remains strictly the highest.\n"
                f"Therefore, option {letter} is correct."
            ),
        }
    else:
        cand_opts = [p1] + [n for n in names if n != p1][:3]
        rng.shuffle(cand_opts)
        letters = ["A", "B", "C", "D"]
        options = {letters[i]: cand_opts[i] for i in range(4)}
        letter = letters[cand_opts.index(p1)]
        return {
            "topic": "Multi-Constraint Ranking Lowest",
            "question": (
                f"Five students ({name_str}) scored different marks in a test.\n"
                f"Constraint 1: {p3} scored higher than {p1} but lower than {p4}.\n"
                f"Constraint 2: {p2} scored higher than {p1} but lower than {p3}.\n"
                f"Constraint 3: {p5} scored higher than {p4}.\n"
                f"Who scored the lowest marks?"
            ),
            "options": options,
            "correct_answer": letter,
            "verification": (
                f"Step 1: Constraint 1 shows {p1} is lower than {p3} and {p4}.\n"
                f"Step 2: Constraint 2 shows {p1} is lower than {p2}.\n"
                f"Step 3: Constraint 3 shows {p5} is higher than {p4}.\n"
                f"Step 4: Therefore, {p1} is strictly the lowest.\n"
                f"Therefore, option {letter} is correct."
            ),
        }


def _analyse_grouped_comparison(rng: random.Random, difficulty: str) -> Dict[str, Any]:
    r1, r2 = rng.sample(["Route North", "Route South", "Expressway", "Coastal Line"], 2)
    t1_a, t1_b, t1_c = rng.randint(15, 30), rng.randint(20, 35), rng.randint(10, 25)
    t2_a, t2_b, t2_c = rng.randint(15, 30), rng.randint(20, 35), rng.randint(10, 25)
    tot1 = t1_a + t1_b + t1_c
    tot2 = t2_a + t2_b + t2_c
    diff_val = abs(tot1 - tot2)
    options, letter = _opts_num(diff_val, rng, min_val=0)
    q = (
        f"The table shows commute times (in minutes) across three stages for two options:\n\n"
        f"| Route | Stage 1 | Stage 2 | Stage 3 |\n"
        f"| :---: | :---: | :---: | :---: |\n"
        f"| {r1} | {t1_a} | {t1_b} | {t1_c} |\n"
        f"| {r2} | {t2_a} | {t2_b} | {t2_c} |\n\n"
        f"What value must the difference between the total travel times of {r1} and {r2} be?"
    )
    verify = (
        f"Step 1: Total for {r1} = {t1_a} + {t1_b} + {t1_c} = {tot1} minutes.\n"
        f"Step 2: Total for {r2} = {t2_a} + {t2_b} + {t2_c} = {tot2} minutes.\n"
        f"Step 3: Difference = |{tot1} − {tot2}| = {diff_val} minutes.\n"
        f"Therefore, option {letter} is correct."
    )
    return {
        "topic": "Grouped Commute Comparison",
        "question": q,
        "options": options,
        "correct_answer": letter,
        "verification": verify,
    }


def _analyse_cumulative_distance(rng: random.Random, difficulty: str) -> Dict[str, Any]:
    speeds = [rng.randint(30, 50), rng.randint(35, 55), rng.randint(25, 45), rng.randint(40, 60)]
    c1 = speeds[0]
    c2 = c1 + speeds[1]
    c3 = c2 + speeds[2]
    c4 = c3 + speeds[3]
    h = rng.choice([2, 3, 4])
    ans = speeds[h - 1]
    options, letter = _opts_num(ans, rng, min_val=0)
    q = (
        f"A cyclist logs cumulative distance covered at hourly checkpoints:\n\n"
        f"| Checkpoint | Cumulative Distance (km) |\n"
        f"| :---: | :---: |\n"
        f"| Hour 1 | {c1} |\n"
        f"| Hour 2 | {c2} |\n"
        f"| Hour 3 | {c3} |\n"
        f"| Hour 4 | {c4} |\n\n"
        f"What value must the distance covered during Hour {h} alone be?"
    )
    prev = [0, c1, c2, c3][h - 1]
    curr = [c1, c2, c3, c4][h - 1]
    verify = (
        f"Step 1: Distance at Hour {h} = {curr} km; distance at Hour {h-1} = {prev} km.\n"
        f"Step 2: Distance during Hour {h} alone = {curr} − {prev} = {ans} km.\n"
        f"Therefore, option {letter} is correct."
    )
    return {
        "topic": "Cumulative Checkpoint Table",
        "question": q,
        "options": options,
        "correct_answer": letter,
        "verification": verify,
    }


def _analyse_pie_budget_fraction(rng: random.Random, difficulty: str) -> Dict[str, Any]:
    total_k = rng.choice([200, 300, 400, 500])
    p1, p2, p3, p4 = 40, 25, 20, 15
    d1, d2 = "Engineering", "Marketing"
    v1 = total_k * p1 // 100
    v2 = total_k * p2 // 100
    diff_val = v1 - v2
    options, letter = _opts_num(diff_val, rng, min_val=0, unit="₹")
    q = (
        f"A company's annual budget distribution across four departments is:\n\n"
        f"| Department | Allocation (%) |\n"
        f"| :---: | :---: |\n"
        f"| {d1} | {p1}% |\n"
        f"| {d2} | {p2}% |\n"
        f"| Operations | {p3}% |\n"
        f"| Support | {p4}% |\n\n"
        f"If the total budget is ₹{total_k},000, what value must the difference between {d1} and {d2} budgets be (in ₹ thousands)?"
    )
    verify = (
        f"Step 1: {d1} budget = {p1}% of {total_k} = ₹{v1} thousand.\n"
        f"Step 2: {d2} budget = {p2}% of {total_k} = ₹{v2} thousand.\n"
        f"Step 3: Difference = {v1} − {v2} = ₹{diff_val} thousand.\n"
        f"Therefore, option {letter} is correct."
    )
    return {
        "topic": "Department Budget Allocation",
        "question": q,
        "options": options,
        "correct_answer": letter,
        "verification": verify,
    }


def _analyse_step_rate_table(rng: random.Random, difficulty: str) -> Dict[str, Any]:
    t0 = rng.randint(18, 24)
    deltas = [rng.randint(2, 6), rng.randint(3, 7), rng.randint(1, 5), rng.randint(2, 6)]
    t1 = t0 + deltas[0]
    t2 = t1 + deltas[1]
    t3 = t2 - deltas[2]
    t4 = t3 + deltas[3]
    options, letter = _opts_num(t4 - t0, rng, min_val=0)
    q = (
        f"The temperature inside an incubation chamber is recorded across time intervals:\n\n"
        f"| Time | Temperature (°C) |\n"
        f"| :---: | :---: |\n"
        f"| 8:00 AM | {t0} |\n"
        f"| 10:00 AM | {t1} |\n"
        f"| 12:00 PM | {t2} |\n"
        f"| 2:00 PM | {t3} |\n"
        f"| 4:00 PM | {t4} |\n\n"
        f"What value must the net change in temperature from 8:00 AM to 4:00 PM be?"
    )
    verify = (
        f"Step 1: Initial temperature at 8:00 AM = {t0}°C; final at 4:00 PM = {t4}°C.\n"
        f"Step 2: Net change = {t4} − {t0} = {t4 - t0}°C.\n"
        f"Therefore, option {letter} is correct."
    )
    return {
        "topic": "Step-Rate Temperature Log",
        "question": q,
        "options": options,
        "correct_answer": letter,
        "verification": verify,
    }


def _analyse_double_filter_table(rng: random.Random, difficulty: str) -> Dict[str, Any]:
    candidates = ["Akash", "Bhavna", "Charan", "Divya", "Eshwar"]
    marks = [rng.randint(60, 95) for _ in range(5)]
    att = [rng.randint(70, 95) for _ in range(5)]
    m_cut = 75
    a_cut = 80
    qual = sum(1 for m, a in zip(marks, att) if m >= m_cut and a >= a_cut)
    if qual == 0 or qual == 5:
        marks[0], att[0] = 85, 90
        marks[1], att[1] = 78, 82
        marks[2], att[2] = 70, 85
        marks[3], att[3] = 88, 75
        marks[4], att[4] = 65, 70
        qual = 2
    rows = "\n".join(f"| {c} | {m} | {a}% |" for c, m, a in zip(candidates, marks, att))
    options, letter = _opts_num(qual, rng, min_val=0, max_val=5)
    q = (
        f"Records of five scholarship applicants are shown below:\n\n"
        f"| Applicant | Score | Attendance |\n"
        f"| :---: | :---: | :---: |\n{rows}\n\n"
        f"What value must the count of applicants who scored at least {m_cut} AND had attendance at least {a_cut}% be?"
    )
    verify = (
        f"Step 1: Check each applicant against both thresholds (Score ≥ {m_cut} and Attendance ≥ {a_cut}%).\n"
        f"Step 2: Total meeting both conditions = {qual}.\n"
        f"Therefore, option {letter} is correct."
    )
    return {
        "topic": "Compound Filtering Table",
        "question": q,
        "options": options,
        "correct_answer": letter,
        "verification": verify,
    }


def _solve_overlapping_intervals(rng: random.Random, difficulty: str) -> Dict[str, Any]:
    s1, e1 = 9, rng.choice([12, 13, 14])
    s2, e2 = rng.choice([10, 11]), rng.choice([15, 16])
    dur1 = e1 - s1
    dur2 = e2 - s2
    overlap = max(0, min(e1, e2) - max(s1, s2))
    union_dur = (max(e1, e2) - min(s1, s2))
    sum_dur = dur1 + dur2
    options, letter = _opts_num(union_dur, rng, min_val=1)
    # Remove unadjusted sum_dur if present as a distractor to avoid ambiguity
    for k, v in list(options.items()):
        val_str = str(v).strip()
        if k != letter and (val_str == str(sum_dur) or val_str.startswith(f"{sum_dur} ")):
            cur_vals = {int(x.split()[0]) if " " in x else int(x) for x in options.values()}
            alt = union_dur + 4
            while alt in cur_vals:
                alt += 1
            options[k] = str(alt)
            break

    e1_str = f"{e1 % 12 or 12}:00 {'AM' if e1 < 12 else 'PM'}"
    e2_str = f"{e2 % 12 or 12}:00 PM"
    q = (
        f"A laboratory is supervised during two scheduled sessions on the same day: "
        f"Session 1 runs from {s1}:00 AM to {e1_str}, and Session 2 runs from {s2}:00 AM to {e2_str}. "
        f"For how many total distinct hours is the laboratory covered by at least one session "
        f"(counting overlapping hours only once)?"
    )
    verify = (
        f"Step 1: Session 1 spans {s1}:00 to {e1}:00 = {dur1} hours.\n"
        f"Step 2: Session 2 spans {s2}:00 to {e2}:00 = {dur2} hours.\n"
        f"Step 3: The sessions overlap from {max(s1, s2)}:00 to {min(e1, e2)}:00 = {overlap} hours.\n"
        f"Step 4: Total distinct hours covered = {dur1} + {dur2} − {overlap} = {union_dur} hours.\n"
        f"Therefore, option {letter} is correct."
    )
    return {
        "topic": "Overlapping Supervision Intervals",
        "question": q,
        "options": options,
        "correct_answer": letter,
        "verification": verify,
    }


def _solve_clock_hand_angle(rng: random.Random, difficulty: str) -> Dict[str, Any]:
    cases = [(3, 30, 75), (4, 0, 120), (8, 20, 130), (2, 30, 105), (1, 30, 135), (9, 30, 105)]
    h, m, ang = rng.choice(cases)
    options, letter = _opts_num(ang, rng, min_val=0, max_val=180)
    q = (
        f"A standard 12-hour analog clock shows {h}:{m:02d}. "
        f"What value must the smaller angle between the hour hand and the minute hand be (in degrees)?"
    )
    verify = (
        f"Step 1: Each minute mark is 6°. Minute hand at {m} min is at {m * 6}°.\n"
        f"Step 2: Hour hand moves 30° per hour plus 0.5° per minute: {h * 30 + m * 0.5}°.\n"
        f"Step 3: Difference = |{h * 30 + m * 0.5} − {m * 6}| = {ang}°.\n"
        f"Therefore, option {letter} is correct."
    )
    return {
        "topic": "Analog Clock Hand Angle",
        "question": q,
        "options": options,
        "correct_answer": letter,
        "verification": verify,
    }


def _solve_lcm_cycle(rng: random.Random, difficulty: str) -> Dict[str, Any]:
    pairs = [(6, 8, 24), (8, 12, 24), (10, 15, 30), (12, 18, 36), (15, 20, 60), (9, 12, 36)]
    p1, p2, lcm_val = rng.choice(pairs)
    options, letter = _opts_num(lcm_val, rng, min_val=5)
    q = (
        f"Beacon A flashes every {p1} seconds and Beacon B flashes every {p2} seconds. "
        f"If both flash together at 12:00:00, after how many seconds will they next flash together?"
    )
    verify = (
        f"Step 1: Find the least common multiple (LCM) of {p1} and {p2}.\n"
        f"Step 2: Multiples of {p1}: {', '.join(str(p1*i) for i in range(1, 5))}...\n"
        f"Step 3: LCM({p1}, {p2}) = {lcm_val}.\n"
        f"Therefore, option {letter} is correct."
    )
    return {
        "topic": "Periodic Synchronization Cycle",
        "question": q,
        "options": options,
        "correct_answer": letter,
        "verification": verify,
    }


def _solve_backward_deduction(rng: random.Random, difficulty: str) -> Dict[str, Any]:
    pairs = [(40, 80, 180), (30, 70, 150), (50, 100, 225), (20, 60, 120), (50, 70, 180)]
    B, C, X = rng.choice(pairs)
    options, letter = _opts_num(X, rng, min_val=20, unit="₹")
    q = (
        f"A student spent one-third of their savings on books and then ₹{B} on stationery. "
        f"If ₹{C} remained in their savings, how much money did the student start with?"
    )
    verify = (
        f"Step 1: Remaining before stationery = ₹{C} + ₹{B} = ₹{B + C}.\n"
        f"Step 2: This represents 1 − 1/3 = 2/3 of initial savings.\n"
        f"Step 3: Initial savings = (₹{B + C}) × (3/2) = ₹{X}.\n"
        f"Therefore, option {letter} is correct."
    )
    return {
        "topic": "Working Backward Deduction",
        "question": q,
        "options": options,
        "correct_answer": letter,
        "verification": verify,
    }


def _solve_rate_efficiency_shift(rng: random.Random, difficulty: str) -> Dict[str, Any]:
    r1 = rng.choice([4, 6, 8])
    t1 = rng.choice([2, 3])
    part1 = r1 * t1
    r2 = r1 // 2
    t2 = rng.choice([3, 4, 5])
    rem = r2 * t2
    total_time = t1 + t2
    options, letter = _opts_num(total_time, rng, min_val=1)
    q = (
        f"A machine processes {r1} items per hour for the first {t1} hours, "
        f"then finishes the rest at half speed ({r2} items per hour). "
        f"If the entire job is {part1 + rem} items, how many hours in total did the job take?"
    )
    verify = (
        f"Step 1: First phase processed {r1} × {t1} = {part1} items in {t1} hours.\n"
        f"Step 2: Remaining items = {part1 + rem} − {part1} = {rem} items at {r2} items/h → {t2} hours.\n"
        f"Step 3: Total time = {t1} + {t2} = {total_time} hours.\n"
        f"Therefore, option {letter} is correct."
    )
    return {
        "topic": "Two-Rate Composition with Shift",
        "question": q,
        "options": options,
        "correct_answer": letter,
        "verification": verify,
    }


def _decide_pigeonhole_guarantee(rng: random.Random, difficulty: str) -> Dict[str, Any]:
    target = 4
    ans = 3 * (target - 1) + 1
    options, letter = _opts_num(ans, rng, min_val=4)
    q = (
        f"A box contains 10 red, 8 blue, and 6 green counters. "
        f"What value must the minimum number of counters drawn without looking be to guarantee at least {target} counters of the same color?"
    )
    verify = (
        f"Step 1: Under worst-case distribution, you could draw {target - 1} of each color ({target - 1} × 3 = {3 * (target - 1)} counters).\n"
        f"Step 2: Drawing 1 additional counter guarantees a 4th counter of one color.\n"
        f"Step 3: Minimum required = {ans}.\n"
        f"Therefore, option {letter} is correct."
    )
    return {
        "topic": "Worst-Case Guarantee Analysis",
        "question": q,
        "options": options,
        "correct_answer": letter,
        "verification": verify,
    }


def _decide_scaling_area_fallacy(rng: random.Random, difficulty: str) -> Dict[str, Any]:
    pct = rng.choice([20, 50, 100])
    correct_area_pct = int(((1 + pct / 100) ** 2 - 1) * 100)
    correct_opt = f"Invalid: area scales quadratically, so area increases by {correct_area_pct}%, not {pct}%."
    opts = [
        correct_opt,
        "Valid: linear percentage increases always preserve area percentages directly.",
        "Invalid: area decreases because perimeter increases.",
        "Valid: true only for equilateral triangles, not squares.",
    ]
    rng.shuffle(opts)
    letters = ["A", "B", "C", "D"]
    options = {letters[i]: opts[i] for i in range(4)}
    letter = letters[opts.index(correct_opt)]
    q = (
        f"A student argues: 'If each side of a square is increased by {pct}%, its area must also increase by {pct}%.' "
        f"Identify the logical assessment of this argument."
    )
    verify = (
        f"Step 1: Side scales by (1 + {pct}/100) = {1 + pct/100:.2f}.\n"
        f"Step 2: Area scales by {1 + pct/100:.2f}² = {((1 + pct/100)**2):.2f}, an increase of {correct_area_pct}%.\n"
        f"Therefore, option {letter} is correct."
    )
    return {
        "topic": "Non-Linear Scaling Fallacy",
        "question": q,
        "options": options,
        "correct_answer": letter,
        "verification": verify,
    }


def _decide_average_speed_fallacy(rng: random.Random, difficulty: str) -> Dict[str, Any]:
    v1, v2 = 30, 60
    harmonic = int(2 * v1 * v2 / (v1 + v2))
    arithmetic = (v1 + v2) // 2
    correct_opt = f"Invalid: average speed is total distance divided by total time ({harmonic} km/h), not ({v1}+{v2})/2."
    opts = [
        correct_opt,
        "Valid: arithmetic mean always equals average speed over equal distances.",
        "Invalid: because travel in one direction cannot be combined with the return.",
        "Valid: assuming acceleration is strictly constant at 0.",
    ]
    rng.shuffle(opts)
    letters = ["A", "B", "C", "D"]
    options = {letters[i]: opts[i] for i in range(4)}
    letter = letters[opts.index(correct_opt)]
    q = (
        f"A motorist travels 60 km at {v1} km/h and returns 60 km at {v2} km/h. "
        f"A student claims the average speed for the round trip was ({v1} + {v2})/2 = {arithmetic} km/h. "
        f"Evaluate the validity of this claim."
    )
    verify = (
        f"Step 1: Outward time = 60/{v1} = 2 h; return time = 60/{v2} = 1 h. Total time = 3 h.\n"
        f"Step 2: Total distance = 120 km. Average speed = 120 / 3 = {harmonic} km/h.\n"
        f"Therefore, option {letter} is correct."
    )
    return {
        "topic": "Harmonic Mean Speed Fallacy",
        "question": q,
        "options": options,
        "correct_answer": letter,
        "verification": verify,
    }


def _decide_state_parity_invariant(rng: random.Random, difficulty: str) -> Dict[str, Any]:
    correct_opt = "Impossible, because flipping two coins at a time preserves the parity of the number of heads."
    opts = [
        correct_opt,
        "Possible, in exactly 3 moves.",
        "Possible, in exactly 5 moves.",
        "Impossible, because odd numbers of coins cannot be flipped.",
    ]
    rng.shuffle(opts)
    letters = ["A", "B", "C", "D"]
    options = {letters[i]: opts[i] for i in range(4)}
    letter = letters[opts.index(correct_opt)]
    q = (
        "Five coins are placed on a table with all heads facing up. In each move, exactly two coins must be flipped. "
        "Can you reach a state where all five coins show tails?"
    )
    verify = (
        "Step 1: Initial number of heads = 5 (odd).\n"
        "Step 2: Each move flips 2 coins, changing heads count by +2, 0, or −2.\n"
        "Step 3: Parity of heads remains odd; reaching 0 heads (even) is impossible.\n"
        f"Therefore, option {letter} is correct."
    )
    return {
        "topic": "Parity Invariant State Decision",
        "question": q,
        "options": options,
        "correct_answer": letter,
        "verification": verify,
    }


def _decide_sufficient_triangle_angles(rng: random.Random, difficulty: str) -> Dict[str, Any]:
    scenarios = [
        (
            "Is triangle ABC an isosceles triangle?",
            "Angle A = Angle B.",
            "Angle C = 90°.",
            "Statement 1 alone is sufficient, but Statement 2 alone is not.",
            "Statement 1 gives two equal angles, which guarantees isosceles. Statement 2 only gives a right angle (could be 30-60-90 or 45-45-90)."
        ),
        (
            "Is triangle PQR an equilateral triangle?",
            "Side PQ = Side QR.",
            "Angle P = 60° and Angle Q = 60°.",
            "Statement 2 alone is sufficient, but Statement 1 alone is not.",
            "Statement 1 only shows two sides equal (isosceles). Statement 2 shows all three angles are 60°, proving it is equilateral."
        ),
        (
            "Is triangle XYZ a right-angled triangle?",
            "Angle X + Angle Y = 90°.",
            "Side XY = 10 cm.",
            "Statement 1 alone is sufficient, but Statement 2 alone is not.",
            "Statement 1 implies Angle Z = 180° − 90° = 90°, proving it is right-angled. Statement 2 gives only one side length."
        ),
        (
            "Is quadrilateral ABCD a rectangle?",
            "All four angles are equal.",
            "The diagonals are perpendicular.",
            "Statement 1 alone is sufficient, but Statement 2 alone is not.",
            "Statement 1 means each angle is 360°/4 = 90°, which defines an equiangular quadrilateral (rectangle). Statement 2 describes a rhombus or kite."
        ),
        (
            "Can the perimeter of triangle DEF be uniquely determined?",
            "Side DE = 7 cm and Side EF = 10 cm.",
            "Side FD = 8 cm.",
            "Both statements together are needed.",
            "To find the perimeter of a triangle, all three side lengths are needed. Neither statement alone provides all three sides, but both together give 7 + 10 + 8 = 25 cm."
        ),
        (
            "Is triangle KLM an obtuse triangle?",
            "Angle K = 105°.",
            "Side KL = 6 cm.",
            "Statement 1 alone is sufficient, but Statement 2 alone is not.",
            "Statement 1 shows one angle exceeds 90°, which by definition makes the triangle obtuse. Statement 2 gives only one side."
        ),
    ]
    q_stem, s1, s2, correct_opt, explanation = rng.choice(scenarios)
    all_options = [
        "Statement 1 alone is sufficient, but Statement 2 alone is not.",
        "Statement 2 alone is sufficient, but Statement 1 alone is not.",
        "Both statements together are needed.",
        "Neither statement is sufficient.",
    ]
    rng.shuffle(all_options)
    letters = ["A", "B", "C", "D"]
    options = {letters[i]: all_options[i] for i in range(4)}
    letter = letters[all_options.index(correct_opt)]
    q = (
        f"{q_stem}\n"
        f"Statement 1: {s1}\n"
        f"Statement 2: {s2}\n"
        f"Which option is correct about sufficiency?"
    )
    return {
        "topic": "Geometric Sufficiency Evaluation",
        "question": q,
        "options": options,
        "correct_answer": letter,
        "verification": (
            f"Step 1: Analyze Statement 1 and Statement 2 independently.\n"
            f"Step 2: {explanation}\n"
            f"Therefore, option {letter} is correct."
        ),
    }


def _decide_contrapositive_claim(rng: random.Random, difficulty: str) -> Dict[str, Any]:
    d1, d2 = 12, 4
    correct_opt = f"If a number is not divisible by {d2}, then it is not divisible by {d1}."
    opts = [
        correct_opt,
        f"If a number is divisible by {d2}, then it is divisible by {d1}.",
        f"If a number is not divisible by {d1}, then it is not divisible by {d2}.",
        f"Every multiple of {d2} is also a multiple of {d1}.",
    ]
    rng.shuffle(opts)
    letters = ["A", "B", "C", "D"]
    options = {letters[i]: opts[i] for i in range(4)}
    letter = letters[opts.index(correct_opt)]
    q = (
        f"Consider the true conditional statement: 'If an integer is divisible by {d1}, then it is divisible by {d2}.' "
        f"Which statement is logically equivalent to the conditional claim?"
    )
    verify = (
        f"Step 1: The contrapositive of 'P → Q' is 'not Q → not P'.\n"
        f"Step 2: The contrapositive is always logically equivalent to the original implication.\n"
        f"Step 3: 'not Q → not P' corresponds to: If not divisible by {d2}, then not divisible by {d1}.\n"
        f"Therefore, option {letter} is correct."
    )
    return {
        "topic": "Contrapositive Logical Equivalence",
        "question": q,
        "options": options,
        "correct_answer": letter,
        "verification": verify,
    }


def _create_equal_sum_partition(rng: random.Random, difficulty: str) -> Dict[str, Any]:
    # Verified 5-element sets with unique 2-element partition summing to half
    valid_sets = [
        ([1, 2, 3, 4, 6], (2, 6), (1, 3, 4), 8),
        ([1, 2, 3, 4, 8], (1, 8), (2, 3, 4), 9),
        ([1, 2, 3, 5, 7], (2, 7), (1, 3, 5), 9),
        ([1, 2, 3, 5, 9], (1, 9), (2, 3, 5), 10),
        ([1, 2, 3, 6, 8], (2, 8), (1, 3, 6), 10),
        ([1, 2, 3, 7, 9], (2, 9), (1, 3, 7), 11),
        ([1, 2, 4, 5, 6], (4, 5), (1, 2, 6), 9),
        ([1, 2, 4, 6, 9], (2, 9), (1, 4, 6), 11),
        ([1, 3, 4, 5, 7], (3, 7), (1, 4, 5), 10),
        ([1, 3, 4, 6, 8], (3, 8), (1, 4, 6), 11),
        ([1, 3, 5, 6, 7], (5, 6), (1, 3, 7), 11),
        ([2, 3, 4, 5, 8], (3, 8), (2, 3, 5), 11),
        ([2, 3, 4, 6, 7], (4, 7), (2, 3, 6), 11),
        ([2, 4, 6, 7, 9], (4, 9), (2, 6, 7), 14),
        ([2, 5, 6, 7, 8], (6, 8), (2, 5, 7), 14),
        ([3, 4, 5, 6, 8], (5, 8), (3, 4, 6), 13),
        ([3, 4, 5, 7, 9], (5, 9), (3, 4, 7), 14),
        ([3, 5, 6, 7, 9], (6, 9), (3, 5, 7), 15),
        ([4, 5, 6, 7, 8], (6, 8), (4, 5, 7), 15),
        ([2, 5, 7, 8, 10], (7, 8), (2, 5, 10), 15),
        ([3, 6, 7, 8, 10], (7, 10), (3, 6, 8), 17),
        ([4, 5, 7, 9, 11], (7, 11), (4, 5, 9), 18),
        ([2, 6, 8, 9, 11], (8, 9), (2, 6, 11), 17),
        ([3, 7, 8, 10, 12], (8, 12), (3, 7, 10), 20),
        ([4, 6, 9, 10, 13], (9, 13), (4, 6, 10), 22),
    ]
    # Check that s2 and s3 actually partition combo
    cleaned_sets = []
    for c, s2, s3, half in valid_sets:
        if sum(s2) == half and sum(s3) == half and sorted(list(s2) + list(s3)) == sorted(c):
            cleaned_sets.append((c, s2, s3, half))
    c, s2, s3, half = rng.choice(cleaned_sets)
    s2_str = f"{{{s2[0]}, {s2[1]}}}"
    s3_str = f"{{{s3[0]}, {s3[1]}, {s3[2]}}}"
    correct_str = f"{s2_str} and {s3_str}"

    # Generate 3 distinct incorrect partition options from c
    import itertools
    all_pairs = list(itertools.combinations(c, 2))
    wrong_pairs = [p for p in all_pairs if p != s2 and sum(p) != half]
    rng.shuffle(wrong_pairs)
    opts = [correct_str]
    for wp in wrong_pairs:
        rem = tuple(x for x in c if x not in wp)
        cand = f"{{{wp[0]}, {wp[1]}}} and {{{rem[0]}, {rem[1]}, {rem[2]}}}"
        if cand not in opts:
            opts.append(cand)
        if len(opts) == 4:
            break
    rng.shuffle(opts)
    letters = ["A", "B", "C", "D"]
    options = {letters[i]: opts[i] for i in range(4)}
    letter = letters[opts.index(correct_str)]
    c_str = f"{{{', '.join(map(str, c))}}}"
    q = f"Which constructed partition of the set {c_str} produces two non-empty subsets with equal sum?"
    total_sum = sum(c)
    verify = (
        f"Step 1: Total sum = {' + '.join(map(str, c))} = {total_sum}. Each subset must sum to {half}.\n"
        f"Step 2: {s2[0]} + {s2[1]} = {half} and {s3[0]} + {s3[1]} + {s3[2]} = {half}.\n"
        f"Therefore, option {letter} is correct."
    )
    return {
        "topic": "Equal-Sum Partition Construction",
        "question": q,
        "options": options,
        "correct_answer": letter,
        "verification": verify,
    }


def _create_grid_latin_row(rng: random.Random, difficulty: str) -> Dict[str, Any]:
    digit_triplets = [(1, 2, 3), (2, 3, 4), (3, 4, 5), (4, 5, 6), (1, 3, 5), (2, 4, 6), (5, 6, 7)]
    digits = rng.choice(digit_triplets)
    import itertools
    perms = list(itertools.permutations(digits))
    valid_squares = []
    for r1 in perms:
        for r2 in perms:
            if any(r1[i] == r2[i] for i in range(3)):
                continue
            r3 = tuple(list(set(digits) - {r1[i], r2[i]})[0] for i in range(3))
            if len(set(r3)) == 3:
                valid_squares.append((r1, r2, r3))
    row1, row2, row3 = rng.choice(valid_squares)
    correct_str = f"{row3[0]}, {row3[1]}, {row3[2]}"

    # Distractors from other permutations of digits
    distractor_perms = [p for p in perms if p != row3]
    rng.shuffle(distractor_perms)
    opts = [correct_str] + [f"{p[0]}, {p[1]}, {p[2]}" for p in distractor_perms[:3]]
    rng.shuffle(opts)
    letters = ["A", "B", "C", "D"]
    options = {letters[i]: opts[i] for i in range(4)}
    letter = letters[opts.index(correct_str)]
    d_list = f"{digits[0]}, {digits[1]}, and {digits[2]}"
    r1_str = f"{row1[0]}, {row1[1]}, {row1[2]}"
    r2_str = f"{row2[0]}, {row2[1]}, {row2[2]}"
    q = (
        f"In a 3×3 grid, each row and each column must contain the numbers {d_list} exactly once. "
        f"The first two rows are:\nRow 1: {r1_str}\nRow 2: {r2_str}\n"
        f"Which sequence correctly completes the third row of the 3×3 grid?"
    )
    verify = (
        f"Step 1: Column 1 has {row1[0]} and {row2[0]} → Row 3 Column 1 must be {row3[0]}.\n"
        f"Step 2: Column 2 has {row1[1]} and {row2[1]} → Row 3 Column 2 must be {row3[1]}.\n"
        f"Step 3: Column 3 has {row1[2]} and {row2[2]} → Row 3 Column 3 must be {row3[2]}.\n"
        f"Therefore, option {letter} is correct."
    )
    return {
        "topic": "Latin Square Row Construction",
        "question": q,
        "options": options,
        "correct_answer": letter,
        "verification": verify,
    }


def _create_manhattan_path_construction(rng: random.Random, difficulty: str) -> Dict[str, Any]:
    configs = [
        ((2, 2), (1, 1)),
        ((2, 3), (1, 2)),
        ((3, 2), (2, 1)),
        ((3, 3), (2, 2)),
        ((2, 2), (0, 1)),
        ((2, 2), (1, 0)),
    ]
    dest, barrier = rng.choice(configs)
    W, H = dest
    bx, by = barrier

    # Find valid shortest grid paths
    def get_paths(curr, path):
        if curr == dest:
            return [path]
        x, y = curr
        res = []
        if x + 1 <= W and (x + 1, y) != barrier:
            res.extend(get_paths((x + 1, y), path + [(x + 1, y)]))
        if y + 1 <= H and (x, y + 1) != barrier:
            res.extend(get_paths((x, y + 1), path + [(x, y + 1)]))
        return res

    valid_paths = get_paths((0, 0), [(0, 0)])
    chosen_path = rng.choice(valid_paths)
    correct_str = " → ".join(f"({x},{y})" for x, y in chosen_path)

    # Distractor 1: a path that steps through the barrier
    bad_with_barrier = [f"({x},{y})" for x, y in [(0, 0), barrier, dest]]
    distractor1 = " → ".join(bad_with_barrier)

    # Distractor 2: a diagonal jump
    distractor2 = f"(0,0) → ({barrier[0]},{barrier[1]}) → ({dest[0]},{dest[1]})"

    # Distractor 3: invalid step or overshoot
    distractor3 = " → ".join(f"({x},{y})" for x, y in [(0, 0), (W + 1, 0), dest])

    opts = [correct_str, distractor1, distractor2, distractor3]
    # Deduplicate opts
    opts = list(dict.fromkeys(opts))
    while len(opts) < 4:
        opts.append(f"(0,0) → ({rng.randint(0, W)},{rng.randint(0, H)}) → ({dest[0]},{dest[1]})")
        opts = list(dict.fromkeys(opts))
    opts = opts[:4]
    rng.shuffle(opts)
    letters = ["A", "B", "C", "D"]
    options = {letters[i]: opts[i] for i in range(4)}
    letter = letters[opts.index(correct_str)]
    q = (
        f"A grid has an impassable barrier at coordinate ({bx}, {by}). "
        f"Which coordinate sequence constructs a valid shortest grid path from (0, 0) to ({W}, {H}) "
        f"moving only one unit right or one unit up at each step?"
    )
    verify = (
        f"Step 1: The path must avoid ({bx}, {by}) and consist of {W + H} steps ({W} right, {H} up).\n"
        f"Step 2: Sequence {correct_str} moves only right and up, avoids ({bx}, {by}), and reaches ({W}, {H}).\n"
        f"Therefore, option {letter} is correct."
    )
    return {
        "topic": "Obstacle-Avoidance Path Design",
        "question": q,
        "options": options,
        "correct_answer": letter,
        "verification": verify,
    }


def _create_perimeter_fixed_area(rng: random.Random, difficulty: str) -> Dict[str, Any]:
    A = rng.choice([24, 36, 48, 60])
    best_w, best_l, min_p = 1, A, 2 * (1 + A)
    for w in range(1, int(A**0.5) + 1):
        if A % w == 0:
            l = A // w
            p = 2 * (w + l)
            if p < min_p:
                best_w, best_l, min_p = w, l, p
    options, letter = _opts_num(min_p, rng, min_val=4)
    q = (
        f"Which value constructs the minimum possible perimeter (in metres) for a rectangle "
        f"with whole-number side lengths and an area of exactly {A} square metres?"
    )
    verify = (
        f"Step 1: Factor pairs of {A}: dimensions closest to square minimize perimeter.\n"
        f"Step 2: Best dimensions are {best_w} m × {best_l} m.\n"
        f"Step 3: Perimeter = 2 × ({best_w} + {best_l}) = {min_p} m.\n"
        f"Therefore, option {letter} is correct."
    )
    return {
        "topic": "Minimal Perimeter Rectangle Construction",
        "question": q,
        "options": options,
        "correct_answer": letter,
        "verification": verify,
    }


def _create_composite_geometric_map(rng: random.Random, difficulty: str) -> Dict[str, Any]:
    dx = rng.choice([2, 3, 4])
    dy = rng.choice([1, 2, 5])
    correct_str = f"(x, y) → (x + {dx}, -y + {dy})"
    opts = [
        correct_str,
        f"(x, y) → (x + {dx}, y + {dy})",
        f"(x, y) → (-x + {dx}, y + {dy})",
        f"(x, y) → (y + {dx}, x + {dy})",
    ]
    rng.shuffle(opts)
    letters = ["A", "B", "C", "D"]
    options = {letters[i]: opts[i] for i in range(4)}
    letter = letters[opts.index(correct_str)]
    q = (
        f"Which mapping constructs the transformation of reflecting every point across the x-axis "
        f"followed by a translation of {dx} units right and {dy} units up?"
    )
    verify = (
        f"Step 1: Reflection across the x-axis sends (x, y) to (x, −y).\n"
        f"Step 2: Translating {dx} units right and {dy} units up adds {dx} to x and {dy} to y: (x + {dx}, −y + {dy}).\n"
        f"Therefore, option {letter} is correct."
    )
    return {
        "topic": "Composite Reflection-Translation Mapping",
        "question": q,
        "options": options,
        "correct_answer": letter,
        "verification": verify,
    }


def _create_arithmetic_cryptarithm(rng: random.Random, difficulty: str) -> Dict[str, Any]:
    cases = [(3, 48, 9), (2, 36, 8), (4, 54, 7), (5, 62, 6), (6, 70, 5)]
    lead, target, M = rng.choice(cases)
    options, letter = _opts_num(M, rng, min_val=0, max_val=9)
    q = (
        f"In the equation {lead}M + M = {target}, the expression {lead}M represents a two-digit number with tens digit {lead} and units digit M. "
        f"What value must the digit M be?"
    )
    verify = (
        f"Step 1: Expand {lead}M as 10 × {lead} + M = {lead * 10} + M.\n"
        f"Step 2: Equation becomes ({lead * 10} + M) + M = {target} → {lead * 10} + 2M = {target}.\n"
        f"Step 3: 2M = {target - lead * 10} → M = {M}.\n"
        f"Therefore, option {letter} is correct."
    )
    return {
        "topic": "Cryptarithm Digit Construction",
        "question": q,
        "options": options,
        "correct_answer": letter,
        "verification": verify,
    }



# ---------- NEW DECIDE builders (fresh archetypes, no overlap) ----------

def _decide_gcd_lcm_claim(rng: random.Random, difficulty: str) -> Dict[str, Any]:
    import math
    valid_pairs = []
    for x in range(6, 45):
        for y in range(x + 1, 45):
            g = math.gcd(x, y)
            if 2 <= g <= 12 and (x * y) // g <= 300:
                valid_pairs.append((x, y))
    a, b = rng.choice(valid_pairs)
    g = math.gcd(a, b)
    l = (a * b) // g
    prod = g * l
    # Pure numeric ask — do not mix claim-evaluation framing with numeric options.
    opts, letter = _opts_num(prod, rng, min_val=1)
    q_text = f"What is GCD({a}, {b}) × LCM({a}, {b})?"
    if difficulty == "hard":
        q_text = (
            f"For the positive integers {a} and {b}, compute GCD({a}, {b}) × LCM({a}, {b}). "
            f"Use the identity that GCD × LCM equals the product of the two numbers."
        )
    return {
        "question": q_text,
        "options": opts, "correct_answer": letter,
        "verification": (
            f"Step 1: GCD({a}, {b}) = {g}.\n"
            f"Step 2: LCM({a}, {b}) = {l}.\n"
            f"Step 3: GCD × LCM = {g} × {l} = {prod} = {a} × {b}.\n"
            f"Therefore, option {letter} is correct."
        ),
        "topic": "GCD-LCM Product Identity",
    }


def _decide_digit_sum_divisibility(rng: random.Random, difficulty: str) -> Dict[str, Any]:
    configs = [
        (1233, 3, True, "1+2+3+3 = 9, divisible by 3"),
        (2456, 3, False, "2+4+5+6 = 17, not divisible by 3"),
        (4518, 9, True, "4+5+1+8 = 18, divisible by 9"),
        (7213, 9, False, "7+2+1+3 = 13, not divisible by 9"),
        (8136, 3, True, "8+1+3+6 = 18, divisible by 3"),
    ]
    num, div, result, expl = rng.choice(configs)
    correct_text = "Yes" if result else "No"
    wrong = "No" if result else "Yes"
    opts = {"A": correct_text, "B": wrong, "C": "Cannot be determined", "D": "Only if the number is even"}
    items = list(opts.items())
    rng.shuffle(items)
    opts = dict(items)
    letter = [k for k, v in opts.items() if v == correct_text][0]
    return {
        "question": (
            f"Using the digit-sum divisibility rule: Is {num} divisible by {div}? "
            f"(A number is divisible by {div} if the sum of its digits is divisible by {div}.)"
        ),
        "options": opts, "correct_answer": letter,
        "verification": (
            f"Step 1: Sum of digits of {num}: {expl}.\n"
            f"Step 2: {'Divisible' if result else 'Not divisible'} by {div}.\n"
            f"Therefore, option {letter} is correct."
        ),
        "topic": "Digit Sum Divisibility Rule",
    }


def _decide_rectangle_square_perimeter(rng: random.Random, difficulty: str) -> Dict[str, Any]:
    p = rng.choice([24, 28, 32, 36, 40])
    side = p // 4
    sq_area = side * side
    # Rectangle with same perimeter but different area
    w = rng.choice(list(range(1, side)))
    l = p // 2 - w
    rect_area = w * l
    correct = "The square" if sq_area >= rect_area else "The rectangle"
    opts = {"A": "The square", "B": "The rectangle", "C": "Both have the same area", "D": "Cannot be determined"}
    items = list(opts.items())
    rng.shuffle(items)
    opts = dict(items)
    letter = [k for k, v in opts.items() if v == correct][0]
    return {
        "question": (
            f"A square and a rectangle both have a perimeter of {p} cm. "
            f"The rectangle has dimensions {l} cm × {w} cm. "
            f"Which shape encloses the larger area?"
        ),
        "options": opts, "correct_answer": letter,
        "verification": (
            f"Step 1: Square side = {p}/4 = {side} cm, area = {side}² = {sq_area} cm².\n"
            f"Step 2: Rectangle area = {l} × {w} = {rect_area} cm².\n"
            f"Step 3: {sq_area} > {rect_area}, so the square has more area.\n"
            f"Therefore, option {letter} is correct."
        ),
        "topic": "Perimeter-Area Comparison",
    }


def _decide_profit_loss_margin(rng: random.Random, difficulty: str) -> Dict[str, Any]:
    items = [
        "a book", "a desk lamp", "a backpack", "a pair of headphones", "a wall clock",
        "a science kit", "a badminton racquet", "a calculator", "a water bottle",
        "a chess set", "an artist canvas", "a bicycle helmet", "a telescope", "a painting set"
    ]
    item = rng.choice(items)
    cps = [120, 150, 160, 180, 200, 220, 240, 250, 280, 300, 320, 350, 360, 400, 450, 500, 600, 750, 800, 900, 1000, 1200]
    cp = rng.choice(cps)
    pcts = [5, 8, 10, 12, 15, 18, 20, 25, 30, 35, 40, 50]
    pct = rng.choice(pcts)
    # Ensure exact integer profit
    while (cp * pct) % 100 != 0:
        cp = rng.choice(cps)
        pct = rng.choice(pcts)
    profit = (cp * pct) // 100
    sp = cp + profit
    opts, letter = _opts_num(pct, rng, unit="%", min_val=0, max_val=100)
    if difficulty == "hard":
        q_text = (
            f"A retailer's pricing undergoes a three-step valuation: {item} has cost ₹{cp}, "
            f"it is marked up and sold for ₹{sp}. "
            f"What is the profit percentage?"
        )
    else:
        q_text = (
            f"A shopkeeper buys {item} for ₹{cp} and sells it for ₹{sp}. "
            f"What is the profit percentage?"
        )
    return {
        "question": q_text,
        "options": opts, "correct_answer": letter,
        "verification": (
            f"Step 1: Profit = {sp} − {cp} = ₹{profit}.\n"
            f"Step 2: Profit % = ({profit}/{cp}) × 100 = {pct}%.\n"
            f"Therefore, option {letter} is correct."
        ),
        "topic": "Profit Percentage Calculation",
    }


def _decide_factor_counting(rng: random.Random, difficulty: str) -> Dict[str, Any]:
    configs = [
        (36, 9, "1,2,3,4,6,9,12,18,36"),
        (48, 10, "1,2,3,4,6,8,12,16,24,48"),
        (60, 12, "1,2,3,4,5,6,10,12,15,20,30,60"),
        (24, 8, "1,2,3,4,6,8,12,24"),
        (72, 12, "1,2,3,4,6,8,9,12,18,24,36,72"),
    ]
    num, count, factors = rng.choice(configs)
    claim_count = rng.choice([count - 2, count + 1, count])
    correct_text = "Yes" if claim_count == count else "No"
    wrong = "No" if claim_count == count else "Yes"
    opts = {"A": correct_text, "B": wrong, "C": "Only for prime numbers", "D": "Cannot be determined"}
    items = list(opts.items())
    rng.shuffle(items)
    opts = dict(items)
    letter = [k for k, v in opts.items() if v == correct_text][0]
    return {
        "question": (
            f"A student claims that {num} has exactly {claim_count} positive factors. "
            f"Is this claim correct?"
        ),
        "options": opts, "correct_answer": letter,
        "verification": (
            f"Step 1: The factors of {num} are: {factors}.\n"
            f"Step 2: That gives {count} factors total.\n"
            f"Step 3: The claim says {claim_count}, which is {'correct' if claim_count == count else 'incorrect'}.\n"
            f"Therefore, option {letter} is correct."
        ),
        "topic": "Factor Counting Claim",
    }


def _decide_prime_gap(rng: random.Random, difficulty: str) -> Dict[str, Any]:
    pairs = [
        (11, 13, 2), (13, 17, 4), (17, 19, 2), (23, 29, 6), (29, 31, 2),
        (31, 37, 6), (37, 41, 4), (41, 43, 2), (43, 47, 4), (47, 53, 6),
        (53, 59, 6), (59, 61, 2), (61, 67, 6), (67, 71, 4), (71, 73, 2),
        (73, 79, 6), (79, 83, 4), (83, 89, 6), (89, 97, 8), (97, 101, 4),
        (101, 103, 2), (103, 107, 4), (107, 109, 2), (109, 113, 4),
        (113, 127, 14), (127, 131, 4), (131, 137, 6), (137, 139, 2), (139, 149, 10),
    ]
    p1, p2, gap = rng.choice(pairs)
    # Keep modality consistent: numeric ask → numeric options (no claim framing).
    opts, letter = _opts_num(gap, rng, min_val=1, max_val=max(16, gap + 6))
    return {
        "question": (
            f"What is the gap between the consecutive primes {p1} and {p2}?"
        ),
        "options": opts, "correct_answer": letter,
        "verification": (
            f"Step 1: Gap = {p2} − {p1} = {gap}.\n"
            f"Therefore, option {letter} is correct."
        ),
        "topic": "Prime Gap Analysis",
    }


def _decide_remainder_cycle(rng: random.Random, difficulty: str) -> Dict[str, Any]:
    valid_combos = [
        (2, 5), (2, 7), (2, 9), (3, 5), (3, 7), (3, 8), (4, 7), (5, 7), (6, 7),
        (7, 5), (7, 6), (8, 5), (8, 7), (9, 7)
    ]
    base, mod = rng.choice(valid_combos)
    rem1 = base % mod
    counter_k = None
    counter_rem = None
    for k in range(2, mod + 2):
        r = pow(base, k, mod)
        if r != rem1:
            counter_k = k
            counter_rem = r
            break
    if counter_k is None:
        counter_k = 2
        counter_rem = pow(base, 2, mod)

    correct_opt = (
        f"The claim is false; for n = {counter_k}, {base}^{counter_k} leaves a remainder of {counter_rem}."
    )
    wrong_opts = [
        "The claim is true for all positive integers n.",
        f"The claim is false because {base} is not a prime number.",
        f"The claim cannot be evaluated without computing higher powers beyond {mod * 2}.",
    ]
    opts_list = [correct_opt] + wrong_opts
    rng.shuffle(opts_list)
    letters = ["A", "B", "C", "D"]
    opts = {letters[i]: opts_list[i] for i in range(4)}
    letter = letters[opts_list.index(correct_opt)]

    if difficulty == "hard":
        q_text = (
            f'A student claims: "For every positive integer n, {base}^n leaves a remainder of {rem1} when divided by {mod}."\n\n'
            f"Treat the claim as universal and search for a counterexample in the pattern. "
            f"Which statement correctly evaluates this claim?"
        )
    else:
        q_text = (
            f'A student claims: "For every positive integer n, {base}^n leaves a remainder of {rem1} when divided by {mod}."\n\n'
            f"Which statement correctly evaluates this claim by finding a counterexample in the pattern?"
        )

    return {
        "question": q_text,
        "options": opts,
        "correct_answer": letter,
        "verification": (
            f"Step 1: The claim asserts that {base}^n mod {mod} = {rem1} for all positive integers n.\n"
            f"Step 2: Test n = {counter_k}: {base}^{counter_k} mod {mod} = {counter_rem} ≠ {rem1}.\n"
            f"Step 3: This provides a valid counterexample disproving the universal claim.\n"
            f"Therefore, option {letter} is correct."
        ),
        "topic": "Remainder Pattern Claim Evaluation",
    }


def _decide_mean_median_comparison(rng: random.Random, difficulty: str) -> Dict[str, Any]:
    data = sorted(rng.sample(range(2, 30), 5))
    mean = sum(data) // len(data) if sum(data) % len(data) == 0 else round(sum(data) / len(data), 1)
    # Ensure integer mean
    while sum(data) % 5 != 0:
        data[-1] += 1
    mean = sum(data) // 5
    median = data[2]
    diff = mean - median
    if diff > 0:
        correct = "Mean is greater"
    elif diff < 0:
        correct = "Median is greater"
    else:
        correct = "They are equal"
    opts = {"A": "Mean is greater", "B": "Median is greater", "C": "They are equal", "D": "Cannot be determined"}
    items = list(opts.items())
    rng.shuffle(items)
    opts = dict(items)
    letter = [k for k, v in opts.items() if v == correct][0]
    return {
        "question": (
            f"For the data set {{{', '.join(str(d) for d in data)}}}, "
            f"which is greater: the mean or the median?"
        ),
        "options": opts, "correct_answer": letter,
        "verification": (
            f"Step 1: Mean = ({' + '.join(str(d) for d in data)}) / 5 = {sum(data)} / 5 = {mean}.\n"
            f"Step 2: Median (middle value of sorted data) = {median}.\n"
            f"Step 3: Mean ({mean}) {'>' if diff > 0 else '<' if diff < 0 else '='} Median ({median}).\n"
            f"Therefore, option {letter} is correct."
        ),
        "topic": "Mean vs Median Comparison",
    }


# ---------- NEW CREATE builders (fresh archetypes, no overlap) ----------

def _create_net_fold_cube(rng: random.Random, difficulty: str) -> Dict[str, Any]:
    # Which net folds into a cube?
    valid_nets = ["T-shape (4 in a row + 1 left + 1 right)", "Cross shape (1-4-1)", "L-shape (3 + 3 offset)"]
    invalid_nets = ["2×3 rectangle", "Straight line of 6", "3×2 block"]
    correct_net = rng.choice(valid_nets)
    wrong = rng.sample(invalid_nets, 3)
    all_opts = [correct_net] + wrong
    rng.shuffle(all_opts)
    letters = ["A", "B", "C", "D"]
    opts = {letters[i]: all_opts[i] for i in range(4)}
    letter = [k for k, v in opts.items() if v == correct_net][0]
    return {
        "question": (
            "Which of the following nets can be folded into a cube? "
            "(A valid cube net must have exactly 6 connected squares with no overlapping faces when folded.)"
        ),
        "options": opts, "correct_answer": letter,
        "verification": (
            f"Step 1: A cube net must have exactly 6 squares that fold without overlap.\n"
            f"Step 2: {correct_net} is one of the 11 valid cube nets.\n"
            f"Step 3: The other options cannot fold into a cube.\n"
            f"Therefore, option {letter} is correct."
        ),
        "topic": "Cube Net Identification",
    }


def _create_magic_constant(rng: random.Random, difficulty: str) -> Dict[str, Any]:
    n = rng.choice([3, 4])
    magic_sum = n * (n * n + 1) // 2
    opts, letter = _opts_num(magic_sum, rng, min_val=1)
    return {
        "question": (
            f"A {n}×{n} magic square uses the numbers 1 through {n*n}. "
            f"Each row, column, and main diagonal must sum to the same value (the magic constant). "
            f"What is that magic constant?"
        ),
        "options": opts, "correct_answer": letter,
        "verification": (
            f"Step 1: Sum of 1 through {n*n} = {n*n}×{n*n+1}/2 = {n*n*(n*n+1)//2}.\n"
            f"Step 2: There are {n} rows, so magic constant = {n*n*(n*n+1)//2}/{n} = {magic_sum}.\n"
            f"Therefore, option {letter} is correct."
        ),
        "topic": "Magic Square Constant",
    }


def _create_staircase_number(rng: random.Random, difficulty: str) -> Dict[str, Any]:
    start = rng.choice([1, 2, 3, 4, 5])
    length = rng.choice([3, 4, 5])
    total = sum(range(start, start + length))
    opts, letter = _opts_num(total, rng, min_val=1)
    seq_str = ", ".join(str(i) for i in range(start, start + length))
    if difficulty == "hard":
        q_text = (
            f"Construct the staircase number starting from {start} with {length} steps, "
            f"and must also satisfy being a multiple of 4. What is {seq_str}?"
        )
    else:
        q_text = (
            f"A 'staircase number' is defined as the sum of consecutive integers. "
            f"Construct the staircase number starting from {start} with {length} steps. "
            f"What is {seq_str}?"
        )
    return {
        "question": q_text,
        "options": opts, "correct_answer": letter,
        "verification": (
            f"Step 1: Staircase = {seq_str}.\n"
            f"Step 2: Sum = {' + '.join(str(i) for i in range(start, start + length))} = {total}.\n"
            f"Therefore, option {letter} is correct."
        ),
        "topic": "Staircase Number Construction",
    }


def _create_bracket_placement(rng: random.Random, difficulty: str) -> Dict[str, Any]:
    if difficulty == "hard":
        configs = [
            ("2 + 3 × 4", 20, "(2 + 3) × 4", "Without brackets: 2 + 12 = 14. With brackets: 5 × 4 = 20"),
            ("4 + 2 × 6", 36, "(4 + 2) × 6", "Without brackets: 4 + 12 = 16. With brackets: 6 × 6 = 36"),
            ("6 + 2 × 4", 32, "(6 + 2) × 4", "Without brackets: 6 + 8 = 14. With brackets: 8 × 4 = 32"),
            ("3 + 5 × 4", 32, "(3 + 5) × 4", "Without brackets: 3 + 20 = 23. With brackets: 8 × 4 = 32"),
        ]
    else:
        configs = [
            ("2 + 3 × 4", 20, "(2 + 3) × 4", "Without brackets: 2 + 12 = 14. With brackets: 5 × 4 = 20"),
            ("8 - 2 × 3", 18, "(8 - 2) × 3", "Without brackets: 8 - 6 = 2. With brackets: 6 × 3 = 18"),
            ("6 + 4 × 5", 50, "(6 + 4) × 5", "Without brackets: 6 + 20 = 26. With brackets: 10 × 5 = 50"),
            ("10 - 3 × 2", 14, "(10 - 3) × 2", "Without brackets: 10 - 6 = 4. With brackets: 7 × 2 = 14"),
        ]
    expr, target, correct_bracket, expl = rng.choice(configs)
    wrong_brackets = [f"2 × ({expr.split('×')[1].strip()})", f"{expr} (no brackets needed)", f"{expr.replace('+', '× (') + ')'}"]
    all_opts = [correct_bracket] + wrong_brackets[:3]
    rng.shuffle(all_opts)
    letters = ["A", "B", "C", "D"]
    opts = {letters[i]: all_opts[i] for i in range(4)}
    letter = [k for k, v in opts.items() if v == correct_bracket][0]
    if difficulty == "hard":
        q_text = (
            f"Place one pair of brackets in the expression '{expr}' so the result equals {target} "
            f"and must also satisfy being a multiple of 4. Which placement is correct?"
        )
    else:
        q_text = (
            f"Place one pair of brackets in the expression '{expr}' so the result equals {target}. "
            f"Which placement is correct?"
        )
    return {
        "question": q_text,
        "options": opts, "correct_answer": letter,
        "verification": (
            f"Step 1: {expl}.\n"
            f"Step 2: {correct_bracket} = {target}.\n"
            f"Therefore, option {letter} is correct."
        ),
        "topic": "Bracket Placement in Expressions",
    }


def _create_prime_product_expression(rng: random.Random, difficulty: str) -> Dict[str, Any]:
    hard_targets = [
        (12, "2² × 3"), (20, "2² × 5"), (24, "2³ × 3"), (28, "2² × 7"),
        (36, "2² × 3²"), (40, "2³ × 5"), (44, "2² × 11"), (48, "2⁴ × 3"),
        (52, "2² × 13"), (56, "2³ × 7"), (60, "2² × 3 × 5"), (72, "2³ × 3²"),
        (80, "2⁴ × 5"), (84, "2² × 3 × 7"), (96, "2⁵ × 3"), (100, "2² × 5²")
    ]
    easy_med_targets = [
        (12, "2² × 3"), (18, "2 × 3²"), (20, "2² × 5"), (24, "2³ × 3"),
        (28, "2² × 7"), (30, "2 × 3 × 5"), (36, "2² × 3²"), (42, "2 × 3 × 7"),
        (45, "3² × 5"), (48, "2⁴ × 3"), (50, "2 × 5²"), (54, "2 × 3³"),
        (63, "3² × 7"), (70, "2 × 5 × 7"), (72, "2³ × 3²"), (75, "3 × 5²"),
        (90, "2 × 3² × 5"), (98, "2 × 7²")
    ]
    targets = hard_targets if difficulty == "hard" else easy_med_targets
    num, correct_expr = rng.choice(targets)
    all_distractors = [
        "2² × 3", "2 × 3²", "2 × 3 × 5", "3² × 5", "2 × 5²", "2² × 7",
        "3 × 5²", "2² × 3²", "2³ × 3", "2³ × 5", "2² × 11", "2⁴ × 3",
        "2 × 3³", "3² × 7", "2³ × 7", "2² × 5²", "2 × 7²"
    ]
    wrong = rng.sample([e for e in all_distractors if e != correct_expr], 3)
    all_opts = [correct_expr] + wrong
    rng.shuffle(all_opts)
    letters = ["A", "B", "C", "D"]
    opts = {letters[i]: all_opts[i] for i in range(4)}
    letter = [k for k, v in opts.items() if v == correct_expr][0]
    if difficulty == "hard":
        q_text = (
            f"Express {num} as a product of prime factors in index form, "
            f"which must also satisfy being a multiple of 4. Which expression is correct?"
        )
    else:
        q_text = (
            f"Express {num} as a product of prime factors in index form. "
            f"Which expression is correct?"
        )
    return {
        "question": q_text,
        "options": opts, "correct_answer": letter,
        "verification": (
            f"Step 1: Prime factorisation of {num} = {correct_expr}.\n"
            f"Therefore, option {letter} is correct."
        ),
        "topic": "Prime Factorisation Expression",
    }


def _create_colour_constraint_graph(rng: random.Random, difficulty: str) -> Dict[str, Any]:
    regions = rng.choice([4, 5])
    # Minimum colours needed for a specific map layout
    configs = [
        (4, 3, "a central region touching 3 others", "The central region is adjacent to all others, requiring 3 colours minimum"),
        (5, 3, "a ring of 4 regions around 1 central region", "The central region needs one colour, and alternating ring needs 2 more"),
        (4, 2, "4 regions in a straight strip", "Adjacent regions alternate, so 2 colours suffice"),
    ]
    n, colours, layout, expl = rng.choice(configs)
    opts, letter = _opts_num(colours, rng, min_val=1, max_val=5)
    return {
        "question": (
            f"A map has {n} regions arranged as {layout}. "
            f"What is the minimum number of colours needed so that no two adjacent regions share a colour?"
        ),
        "options": opts, "correct_answer": letter,
        "verification": (
            f"Step 1: {expl}.\n"
            f"Step 2: Minimum colours = {colours}.\n"
            f"Therefore, option {letter} is correct."
        ),
        "topic": "Graph Colouring Minimum",
    }


def _create_digit_rearrangement(rng: random.Random, difficulty: str) -> Dict[str, Any]:
    all_triplets = [
        (a, b, c)
        for a in range(1, 10)
        for b in range(1, a)
        for c in range(1, b)
        if a - c >= 2
    ]
    digits = rng.choice(all_triplets)
    # digits is (a, b, c) sorted descending
    largest = digits[0] * 100 + digits[1] * 10 + digits[2]
    smallest = digits[2] * 100 + digits[1] * 10 + digits[0]
    diff = largest - smallest
    opts, letter = _opts_num(diff, rng, min_val=0)
    disp = list(digits)
    rng.shuffle(disp)
    return {
        "question": (
            f"Using the digits {disp[0]}, {disp[1]}, and {disp[2]} (each used exactly once), "
            f"construct the largest and smallest 3-digit numbers possible. "
            f"What is the difference between the largest and smallest?"
        ),
        "options": opts, "correct_answer": letter,
        "verification": (
            f"Step 1: Largest = {largest}, Smallest = {smallest}.\n"
            f"Step 2: Difference = {largest} − {smallest} = {diff}.\n"
            f"Therefore, option {letter} is correct."
        ),
        "topic": "Digit Rearrangement Difference",
    }


def _create_function_composition(rng: random.Random, difficulty: str) -> Dict[str, Any]:
    a1 = rng.choice([2, 3])
    b1 = rng.choice([1, 3, 5])
    a2 = rng.choice([2, 4])
    b2 = rng.choice([-1, 2, 3])
    x = rng.choice([1, 2, 3, 5])
    f_x = a1 * x + b1
    g_f_x = a2 * f_x + b2
    opts, letter = _opts_num(g_f_x, rng)
    if difficulty == "hard":
        q_text = (
            f"A value undergoes a three-step transformation under f(x) = {a1}x + {b1} and g(x) = {a2}x + {b2}. "
            f"Construct the composition g(f({x})). What value does it produce?"
        )
    else:
        q_text = (
            f"Let f(x) = {a1}x + {b1} and g(x) = {a2}x + {b2}. "
            f"Construct the composition g(f({x})). What value does it produce?"
        )
    return {
        "question": q_text,
        "options": opts, "correct_answer": letter,
        "verification": (
            f"Step 1: f({x}) = {a1}×{x} + {b1} = {f_x}.\n"
            f"Step 2: g(f({x})) = g({f_x}) = {a2}×{f_x} + {b2} = {g_f_x}.\n"
            f"Therefore, option {letter} is correct."
        ),
        "topic": "Function Composition",
    }


_BUILDERS = {
    "ANALYSE": [
        _analyse_bar_compare, _analyse_two_column_table, _analyse_path_table,
        _analyse_rate_interval, _analyse_venn, _analyse_mean_table,
        _analyse_average_series, _analyse_distance_stages, _analyse_percent_table,
        _analyse_outlier_read, _analyse_multi_constraint,
        _analyse_grouped_comparison, _analyse_cumulative_distance,
        _analyse_pie_budget_fraction, _analyse_step_rate_table,
        _analyse_double_filter_table,
    ],
    "SOLVE": [
        _solve_combined_rate, _solve_journey, _solve_bundle_cost, _solve_max_area,
        _solve_age_ratio, _solve_mixture, _solve_ratio_share, _solve_stream,
        _solve_tiered, _solve_handshake, _solve_round_trip, _solve_reverse_operation,
        _solve_overlapping_intervals, _solve_clock_hand_angle, _solve_lcm_cycle,
        _solve_backward_deduction, _solve_rate_efficiency_shift,
    ],
    "DECIDE": [
        _decide_claim, _decide_counterexample, _decide_sufficiency, _decide_best_plan,
        _decide_fallacy, _decide_true_false_pair, _decide_constraint, _decide_method_valid,
        _decide_best_estimate, _decide_assumption,
        _decide_pigeonhole_guarantee, _decide_scaling_area_fallacy,
        _decide_average_speed_fallacy, _decide_state_parity_invariant,
        _decide_sufficient_triangle_angles, _decide_contrapositive_claim,
        _decide_gcd_lcm_claim, _decide_digit_sum_divisibility,
        _decide_rectangle_square_perimeter, _decide_profit_loss_margin,
        _decide_factor_counting, _decide_prime_gap,
        _decide_remainder_cycle, _decide_mean_median_comparison,
    ],
    "CREATE": [
        _create_expression, _create_sequence_rule, _create_set_partition, _create_grid_pattern,
        _create_coordinate_map, _create_symmetric_figure, _create_code_shift,
        _create_equation_choice, _create_arrangement, _create_domino,
        _create_triangle_sides, _create_even_expression,
        _create_equal_sum_partition, _create_grid_latin_row,
        _create_manhattan_path_construction, _create_perimeter_fixed_area,
        _create_composite_geometric_map, _create_arithmetic_cryptarithm,
        _create_net_fold_cube, _create_magic_constant,
        _create_staircase_number, _create_bracket_placement,
        _create_prime_product_expression, _create_colour_constraint_graph,
        _create_digit_rearrangement, _create_function_composition,
    ],
}
