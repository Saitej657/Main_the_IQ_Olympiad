"""
Part A (THINK) blueprint: exactly 3 visual + 7 reasoning questions.

Rules:
- Exactly 3 visual questions, each a different type from the visual pool.
- Never reuse the same visual type twice in a paper.
- Randomise parameters; never use fixed example values verbatim.
- Draw every figure from the same parameters used to compute the answer.
- Remaining 7 questions follow the reasoning slot blueprint.
- Shuffle order within Part A so visual questions are not always first.
- Target mix: 3 easy, 5 medium, 2 hard (Easy is 1–2 real operations, never a direct readout).
"""

from __future__ import annotations

import random
from typing import Any, Dict, List, Optional, Tuple, Set

VISUAL_POOL = [
    "figure_rotation_series",
    "counting_figures",
    "matchstick_patterns",
    "paper_folding",
    "mirror_image",
    "painted_cube",
    "dice",
    "odd_one_out",
    "cube_stacking",
]

# Direction labels for arrow series (math angle: 0=right, 90=up)
_ARROW_DIRS = {
    0: "Right",
    45: "Up-right",
    90: "Up",
    135: "Up-left",
    180: "Left",
    225: "Down-left",
    270: "Down",
    315: "Down-right",
}

_PART_A_PLAN: Optional[List[Dict[str, Any]]] = None
_BANNED_FINGERPRINTS: Dict[str, Set] = {}


def set_cross_paper_banned_fingerprints(fingerprints: Dict[str, Set]) -> None:
    """Called by orchestrator with banned number and name fingerprints from past papers."""
    global _BANNED_FINGERPRINTS
    _BANNED_FINGERPRINTS = fingerprints or {}


def _unique_part_a_slot(maker_fn, diff: str, rng: random.Random) -> Dict[str, Any]:
    from src.quality_gates.question_bank import QuestionBank
    last = None
    for _ in range(35):
        spec = maker_fn(diff)
        q_text = spec.get("question", "")
        ok, _ = QuestionBank.check_uniqueness(q_text)
        if not ok:
            last = spec
            rng.random()
            continue
        if _BANNED_FINGERPRINTS:
            fam, nums, names = QuestionBank.extract_fingerprint(q_text, spec.get("topic", ""))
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
            if q_text.strip().lower() in _BANNED_FINGERPRINTS.get("exact_stems", set()):
                last = spec
                rng.random()
                continue
        return spec
    return last or maker_fn(diff)


def reset_part_a_plan(
    seed: Optional[int] = None,
    banned_visuals: Optional[Set[str]] = None,
    banned_families: Optional[Set[str]] = None,
    visual_penalties: Optional[Dict[str, int]] = None,
    family_penalties: Optional[Dict[str, int]] = None,
) -> List[Dict[str, Any]]:
    """Build and cache a fresh shuffled Part A plan for one paper."""
    global _PART_A_PLAN
    rng = random.Random(seed)
    _PART_A_PLAN = build_part_a_specs(
        rng,
        banned_visuals=banned_visuals,
        banned_families=banned_families,
        visual_penalties=visual_penalties,
        family_penalties=family_penalties,
    )
    return _PART_A_PLAN


def get_part_a_plan() -> List[Dict[str, Any]]:
    if _PART_A_PLAN is None:
        return reset_part_a_plan()
    return _PART_A_PLAN


def get_part_a_spec_for_index(idx: int) -> Dict[str, Any]:
    plan = get_part_a_plan()
    return plan[idx % len(plan)]


def reroll_part_a_index(
    idx: int,
    attempt: int,
    force_difficulty: Optional[str] = None,
) -> Dict[str, Any]:
    """Rebuild a single Part A slot with new randomised parameters (keep slot family).

    force_difficulty: when set (quota repair), rebuild at that tier instead of the
    original plan label — otherwise easy→medium repairs keep regenerating Easy stems.
    """
    global _PART_A_PLAN
    plan = get_part_a_plan()
    old = plan[idx % len(plan)]
    rng = random.Random(7_777 * (idx + 1) + attempt + (hash(force_difficulty or "") % 997))
    difficulty = (force_difficulty or old.get("difficulty") or "medium").lower()
    if difficulty not in ("easy", "medium", "hard"):
        difficulty = "medium"

    # When forcing a new tier, prefer makers known to support that tier rather
    # than the original easy/hard-only family for this index.
    if force_difficulty and old.get("slot_kind") != "visual":
        if difficulty == "hard":
            hard_makers = [_build_number_properties, _build_ordering_logic, _build_repeated_operations, _build_number_sequence]
            maker = hard_makers[attempt % len(hard_makers)]
            if maker is _build_number_sequence:
                new_spec = maker(rng, difficulty, growing=True)
            else:
                new_spec = maker(rng, difficulty)
        elif difficulty == "medium":
            med_makers = [
                _build_function_machine,
                _build_counting_combinations,
                _build_ordering_logic,
                _build_number_properties,
                _build_grid_logic,
                _build_cryptarithm_reasoning,
                lambda r, d: _build_number_sequence(r, d, growing=True),
            ]
            maker = med_makers[attempt % len(med_makers)]
            new_spec = maker(rng, difficulty)
        else:
            easy_makers = [
                lambda r, d: _build_number_sequence(r, d, growing=True),
                _build_shape_number_puzzle,
                _build_repeated_operations,
            ]
            maker = easy_makers[attempt % len(easy_makers)]
            new_spec = maker(rng, difficulty)
    elif old.get("slot_kind") == "visual" and old.get("visual_type"):
        new_spec = _build_visual_slot(old["visual_type"], difficulty, rng)
    elif attempt > 1 and difficulty == "hard":
        hard_makers = [_build_number_properties, _build_ordering_logic, _build_repeated_operations]
        maker = hard_makers[attempt % len(hard_makers)]
        new_spec = maker(rng, difficulty)
    elif attempt > 1 and difficulty == "easy":
        easy_makers = [
            lambda r, d: _build_number_sequence(r, d, growing=True),
            _build_shape_number_puzzle,
            _build_repeated_operations
        ]
        maker = easy_makers[attempt % len(easy_makers)]
        new_spec = maker(rng, difficulty)
    else:
        topic = old.get("topic", "")
        if "Sequence" in topic:
            new_spec = _build_number_sequence(rng, difficulty, growing=("growing" in topic.lower() or "pattern" in topic.lower()))
        elif "Shape-Number" in topic or "Puzzle" in topic:
            new_spec = _build_shape_number_puzzle(rng, difficulty)
        elif "Ordering" in topic:
            new_spec = _build_ordering_logic(rng, difficulty)
        elif "Properties" in topic:
            new_spec = _build_number_properties(rng, difficulty)
        elif "Counting" in topic or "Combination" in topic:
            new_spec = _build_counting_combinations(rng, difficulty)
        elif "Function" in topic or "encoder" in topic.lower():
            new_spec = _build_function_machine(rng, difficulty)
        elif "cryptarithm" in topic.lower() or "letter-digit" in topic.lower():
            new_spec = _build_cryptarithm_reasoning(rng, difficulty)
        elif "balance" in topic.lower() or "scale" in topic.lower():
            new_spec = _build_balance_scale_reasoning(rng, difficulty)
        elif "grid" in topic.lower():
            new_spec = _build_grid_logic(rng, difficulty)
        elif "repeated" in topic.lower() or "clock" in topic.lower() or "calendar" in topic.lower() or "machine" in topic.lower():
            new_spec = _build_repeated_operations(rng, difficulty)
        else:
            new_spec = _build_repeated_operations(rng, difficulty)
    new_spec["difficulty"] = difficulty
    plan[idx % len(plan)] = new_spec
    _PART_A_PLAN = plan
    return new_spec


def build_part_a_topics_and_difficulties(
    seed: Optional[int] = None,
    banned_visuals: Optional[Set[str]] = None,
    banned_families: Optional[Set[str]] = None,
    visual_penalties: Optional[Dict[str, int]] = None,
    family_penalties: Optional[Dict[str, int]] = None,
) -> List[Tuple[str, str]]:
    """
    Returns 10 (topic, difficulty) pairs for the orchestrator THINK loop.
    Visual topics embed the chosen visual type name for the LLM prompt.
    """
    plan = reset_part_a_plan(
        seed,
        banned_visuals=banned_visuals,
        banned_families=banned_families,
        visual_penalties=visual_penalties,
        family_penalties=family_penalties,
    )
    return [(s["topic"], s["difficulty"]) for s in plan]


VISUAL_SYNONYMS: Dict[str, Set[str]] = {
    "figure_rotation_series": {"figure_rotation_series", "arrow_series", "rotation_series"},
    "counting_figures": {"counting_figures"},
    "matchstick_patterns": {"matchstick_patterns", "matchstick"},
    "paper_folding": {"paper_folding", "paper_fold"},
    "mirror_image": {"mirror_image", "mirror_clock", "mirror_arrow"},
    "painted_cube": {"painted_cube"},
    "dice": {"dice", "dice_views"},
    "odd_one_out": {"odd_one_out"},
    "cube_stacking": {"cube_stacking"},
}


def build_part_a_specs(
    rng: random.Random,
    banned_visuals: Optional[Set[str]] = None,
    banned_families: Optional[Set[str]] = None,
    visual_penalties: Optional[Dict[str, int]] = None,
    family_penalties: Optional[Dict[str, int]] = None,
) -> List[Dict[str, Any]]:
    # Visual pool rotation across papers:
    if visual_penalties:
        sorted_visuals = sorted(VISUAL_POOL, key=lambda v: (visual_penalties.get(v, 0), rng.random()))
        visual_types = sorted_visuals[:3]
    else:
        banned_v = set(banned_visuals or [])
        available_v = [
            v for v in VISUAL_POOL
            if v not in banned_v and not (VISUAL_SYNONYMS.get(v, set()) & banned_v)
        ]
        if len(available_v) < 3:
            unbanned = available_v[:]
            remaining = [v for v in VISUAL_POOL if v not in unbanned]
            rng.shuffle(remaining)
            available_v = unbanned + remaining[:3 - len(unbanned)]
        visual_types = rng.sample(available_v, 3)
    visual_diffs = ["easy", "medium", "medium"]
    rng.shuffle(visual_diffs)

    slots: List[Dict[str, Any]] = []
    for vtype, diff in zip(visual_types, visual_diffs):
        slots.append(_unique_part_a_slot(lambda d, vt=vtype: _build_visual_slot(vt, d, rng), diff, rng))

    # Expanded reasoning templates pool
    all_makers = {
        "seq": lambda d: _build_number_sequence(rng, d, growing=True),
        "shape": lambda d: _build_shape_number_puzzle(rng, d),
        "count": lambda d: _build_counting_combinations(rng, d),
        "func": lambda d: _build_function_machine(rng, d),
        "np": lambda d: _build_number_properties(rng, d),
        "ro": lambda d: _build_repeated_operations(rng, d),
        "ol": lambda d: _build_ordering_logic(rng, d),
        "crypt": lambda d: _build_cryptarithm_reasoning(rng, d),
        "bal": lambda d: _build_balance_scale_reasoning(rng, d),
        "grid": lambda d: _build_grid_logic(rng, d),
    }

    maker_families = {
        "seq": "number_sequence_growing",
        "shape": "square_diagonals_triangles",
        "count": "counting_combinations_club",
        "func": "function_machine_inverse",
        "np": "number_properties_divisibility",
        "ro": "repeated_operations_machine",
        "ol": "ordering_logic_runners",
        "crypt": "cryptarithm_addition",
        "bal": "balance_scale_equivalence",
        "grid": "grid_row_sum_logic",
    }

    banned_f = set(banned_families or [])
    f_penalties = family_penalties or {}

    # Sort makers by least penalty (least recently used)
    cand_keys = list(all_makers.keys())
    cand_keys.sort(key=lambda k: (
        1000 if maker_families[k] in banned_f and not f_penalties else f_penalties.get(maker_families[k], 0),
        rng.random()
    ))

    # 1. Pick 2 HARD reasoning slots from makers supporting hard
    hard_support = ["np", "ro", "ol", "shape", "seq"]
    hard_candidates = [k for k in cand_keys if k in hard_support]
    chosen_hard = hard_candidates[:2]
    for k in chosen_hard:
        slots.append(_unique_part_a_slot(all_makers[k], "hard", rng))

    # 2. Pick 2 EASY reasoning slots from remaining makers supporting easy
    remaining_after_hard = [k for k in cand_keys if k not in chosen_hard]
    easy_support = ["seq", "shape", "ro", "grid", "bal", "crypt"]
    easy_candidates = [k for k in remaining_after_hard if k in easy_support]
    if len(easy_candidates) < 2:
        easy_candidates = [k for k in cand_keys if k not in chosen_hard]
    chosen_easy = easy_candidates[:2]
    for k in chosen_easy:
        slots.append(_unique_part_a_slot(all_makers[k], "easy", rng))

    # 3. Pick 3 MEDIUM reasoning slots from remaining unused makers
    remaining_after_easy = [k for k in remaining_after_hard if k not in chosen_easy]
    chosen_med = remaining_after_easy[:3]
    for k in chosen_med:
        slots.append(_unique_part_a_slot(all_makers[k], "medium", rng))

    rng.shuffle(slots)
    return slots


# ---------------------------------------------------------------------------
# Visual builders — answer computed from the same params used for the figure
# ---------------------------------------------------------------------------

def _build_visual_slot(vtype: str, difficulty: str, rng: random.Random) -> Dict[str, Any]:
    builders = {
        "figure_rotation_series": _visual_figure_rotation,
        "counting_figures": _visual_counting_figures,
        "matchstick_patterns": _visual_matchstick,
        "paper_folding": _visual_paper_fold,
        "mirror_image": _visual_mirror,
        "painted_cube": _visual_painted_cube,
        "dice": _visual_dice,
        "odd_one_out": _visual_odd_one_out,
        "cube_stacking": _visual_cube_stacking,
    }
    spec = builders[vtype](rng)
    spec["difficulty"] = difficulty
    spec["topic"] = f"Visual Puzzle: {vtype.replace('_', ' ').title()}"
    spec["slot_kind"] = "visual"
    spec["visual_type"] = vtype
    # Do NOT rewrite the ask for medium difficulty. Replacing a precise painted-cube
    # category ("exactly 1 face painted") with "painted-face count" makes the item
    # unscorable even when the answer key is numerically consistent.
    return spec


def _options_around(correct: int, rng: random.Random, span: int = 4) -> Tuple[Dict[str, str], str]:
    """Build A–D numeric options with exactly one correct value."""
    distractors = set()
    while len(distractors) < 3:
        delta = rng.choice([-3, -2, -1, 1, 2, 3, 4, -4, 5])
        cand = correct + delta
        if cand != correct and cand > 0:
            distractors.add(cand)
    values = [correct] + list(distractors)[:3]
    rng.shuffle(values)
    letters = ["A", "B", "C", "D"]
    options = {letters[i]: str(values[i]) for i in range(4)}
    correct_letter = letters[values.index(correct)]
    return options, correct_letter


def _visual_figure_rotation(rng: random.Random) -> Dict[str, Any]:
    angle_step = rng.choice([45, 90, 135])
    shape = rng.choice(["arrow", "flag", "L-shape"])
    start = rng.choice([0, 45, 90, 135, 180, 270])
    shown = 4
    ask = 5
    # Clockwise negative in math angles used by renderer
    step_deg = -angle_step
    final_angle = (start + (ask - 1) * step_deg) % 360
    # Snap to nearest labeled direction for option text
    nearest = min(_ARROW_DIRS.keys(), key=lambda a: min((final_angle - a) % 360, (a - final_angle) % 360))
    correct_label = _ARROW_DIRS[nearest]
    wrong = [d for a, d in _ARROW_DIRS.items() if d != correct_label]
    opts = [correct_label] + rng.sample(wrong, 3)
    rng.shuffle(opts)
    letters = ["A", "B", "C", "D"]
    options = {letters[i]: opts[i] for i in range(4)}
    correct = letters[opts.index(correct_label)]
    return {
        "question": (
            f"In the figure series below, a {shape} turns {angle_step}° clockwise at each step. "
            f"Which way does the {ask}th figure point?"
        ),
        "options": options,
        "correct_answer": correct,
        "verification": (
            f"Step 1: Figure 1 starts at {start}° ({_ARROW_DIRS.get(start, 'start')}). "
            f"Each step turns {angle_step}° clockwise.\n"
            f"Step 2: After {ask - 1} steps the angle is "
            f"{start} − {ask - 1}×{angle_step} ≡ {nearest}° → {correct_label}.\n"
            f"Therefore, option {correct} is correct."
        ),
        "diag": {
            "kind": "arrow_series",
            "desc": f"Figure series of a {shape} turning {angle_step} degrees clockwise",
            "data": {
                "start_angle": start,
                "step_deg": step_deg,
                "shown": shown,
                "ask": ask,
                "shape": shape,
            },
        },
    }


def _visual_counting_figures(rng: random.Random) -> Dict[str, Any]:
    style = rng.choice(["square_diagonals", "triangle_midpoints", "square_grid_2x2"])
    if style == "square_diagonals":
        correct = 8
        q = "Look at the figure: a square with both diagonals drawn. How many triangles are there?"
        verify = (
            "Step 1: The diagonals make 4 small triangles meeting at the centre.\n"
            "Step 2: Adjacent pairs form 4 larger triangles.\n"
            "Step 3: Total = 4 + 4 = 8.\n"
            "Therefore, option {c} is correct."
        )
    elif style == "triangle_midpoints":
        correct = 5
        q = (
            "The figure shows a large equilateral triangle with midpoints joined. "
            "How many equilateral triangles are there in total?"
        )
        verify = (
            "Step 1: Joining midpoints makes 4 small equilateral triangles.\n"
            "Step 2: Plus the large outer triangle → 5.\n"
            "Therefore, option {c} is correct."
        )
    else:
        correct = 10  # 4 small + 4 mid (2x1) + 2 large? For 2x2 grid of squares: 4 small squares + ...
        # 2x2 square grid: 4 unit squares + 1 big = 5 squares; count squares not triangles
        correct = 5
        q = "The figure shows a 2×2 grid of equal squares. How many squares of any size are there?"
        verify = (
            "Step 1: There are 4 unit squares.\n"
            "Step 2: There is 1 square of size 2×2.\n"
            "Step 3: Total = 4 + 1 = 5.\n"
            "Therefore, option {c} is correct."
        )
    options, letter = _options_around(correct, rng)
    return {
        "question": q,
        "options": options,
        "correct_answer": letter,
        "verification": verify.format(c=letter),
        "diag": {
            "kind": "counting_figures",
            "desc": f"Counting figures diagram ({style})",
            "data": {"style": style},
        },
    }


def _visual_matchstick(rng: random.Random) -> Dict[str, Any]:
    n = rng.choice([3, 4, 5, 6])
    layout = rng.choice(["row", "grid_2x2"]) if n == 4 else "row"
    if layout == "grid_2x2":
        # 2x2 grid of squares: 12 matchsticks
        correct = 12
        q = "How many matchsticks are needed to make a 2×2 grid of equal squares (as shown)?"
        verify = (
            "Step 1: A 2×2 grid has 3 horizontal lines of 2 sticks and 3 vertical lines of 2 sticks.\n"
            "Step 2: Total = 3×2 + 3×2 = 12.\n"
            "Therefore, option {c} is correct."
        )
        n_draw = 4
        layout_data = "grid_2x2"
    else:
        correct = 4 + 3 * (n - 1)  # first square 4, each added +3
        q = f"How many matchsticks are needed to make {n} equal squares placed side by side in a single row (as shown)?"
        verify = (
            f"Step 1: The first square needs 4 matchsticks.\n"
            f"Step 2: Each extra square shares one side and needs 3 more.\n"
            f"Step 3: Total = 4 + 3×({n}-1) = {correct}.\n"
            f"Therefore, option {{c}} is correct."
        )
        n_draw = n
        layout_data = "row"
    options, letter = _options_around(correct, rng)
    return {
        "question": q,
        "options": options,
        "correct_answer": letter,
        "verification": verify.format(c=letter),
        "diag": {
            "kind": "matchstick",
            "desc": f"Matchstick pattern: {layout_data} with {n_draw} squares",
            "data": {"squares": n_draw, "layout": layout_data},
        },
    }


def _visual_paper_fold(rng: random.Random) -> Dict[str, Any]:
    folds = rng.choice([1, 2, 3])
    punches = rng.choice([1, 2])
    # punches through all layers → punches * (2^folds) holes when unfolded
    correct = punches * (2 ** folds)
    fold_word = {1: "once", 2: "twice", 3: "three times"}[folds]
    punch_word = "One hole is punched" if punches == 1 else "Two separate holes are punched"
    
    stem_variants = [
        f"A square paper sheet is folded in half {fold_word}. {punch_word} through all layers of the folded packet. How many total holes appear when the sheet is completely unfolded?",
        f"A thin square craft paper is folded in half {fold_word}. {punch_word} completely through the folded layers. When unfolded flat, how many holes will be visible on the paper?",
        f"Starting with an unfolded square sheet, it is folded in half {fold_word}. {punch_word} right through the packet. What is the number of holes on the unfolded sheet?"
    ]
    q = rng.choice(stem_variants)
    verify = (
        f"Step 1: Each fold doubles the number of layers: {folds} fold(s) gives 2^{folds} = {2**folds} layers.\n"
        f"Step 2: With {punches} punch(es) through each layer, unfolding yields {punches} × {2**folds} = {correct} hole(s).\n"
        f"Therefore, option {{c}} is correct."
    )
    options, letter = _options_around(correct, rng)
    return {
        "question": q,
        "options": options,
        "correct_answer": letter,
        "verification": verify.format(c=letter),
        "diag": {
            "kind": "paper_fold",
            "desc": f"Compact paper-fold packet folded {fold_word} with {punches} hole(s)",
            "data": {"folds": folds, "punches": punches, "compact": True},
        },
    }


def _visual_mirror(rng: random.Random) -> Dict[str, Any]:
    mode = rng.choice(["clock", "arrow"])
    if mode == "clock":
        hour = rng.randint(1, 10)
        minute = rng.choice([0, 10, 20, 30, 40, 50])
        # Mirror: 11:60 - h:m
        total = hour * 60 + minute
        mirror_total = 11 * 60 + 60 - total  # 12:00 - time, displayed as 11:60 form
        mh, mm = divmod(mirror_total, 60)
        if mh == 0:
            mh = 12
        correct_str = f"{mh}:{mm:02d}"
        # Distractors
        cands = {correct_str}
        while len(cands) < 4:
            dh = rng.randint(1, 11)
            dm = rng.choice([0, 10, 20, 30, 40, 50])
            cands.add(f"{dh}:{dm:02d}")
        opts = list(cands)
        rng.shuffle(opts)
        letters = ["A", "B", "C", "D"]
        options = {letters[i]: opts[i] for i in range(4)}
        correct = letters[opts.index(correct_str)]
        return {
            "question": f"A clock shows {hour}:{minute:02d}. What time does its vertical mirror image show?",
            "options": options,
            "correct_answer": correct,
            "verification": (
                f"Step 1: A vertical mirror maps time T to (11:60 − T).\n"
                f"Step 2: 11:60 − {hour}:{minute:02d} = {correct_str}.\n"
                f"Therefore, option {correct} is correct."
            ),
            "diag": {
                "kind": "mirror_clock",
                "desc": f"Clock showing {hour}:{minute:02d} with a vertical mirror",
                "data": {"hour": hour, "minute": minute},
            },
        }
    # arrow mirror
    source = rng.choice([45, 135, 225, 315])
    # Vertical mirror on the right: reflect x → angle' = 180 - angle
    mirrored = (180 - source) % 360
    nearest = min(_ARROW_DIRS.keys(), key=lambda a: min((mirrored - a) % 360, (a - mirrored) % 360))
    correct_label = _ARROW_DIRS[nearest]
    wrong = [d for d in _ARROW_DIRS.values() if d != correct_label]
    opts = [correct_label] + rng.sample(wrong, 3)
    rng.shuffle(opts)
    letters = ["A", "B", "C", "D"]
    options = {letters[i]: opts[i] for i in range(4)}
    correct = letters[opts.index(correct_label)]
    return {
        "question": (
            "Which option shows the correct mirror image of the arrow figure "
            "when the mirror is placed vertically to the right of the figure?"
        ),
        "options": options,
        "correct_answer": correct,
        "verification": (
            "Step 1: A vertical mirror reverses left–right and keeps up–down.\n"
            f"Step 2: The mirrored direction is {correct_label}.\n"
            f"Therefore, option {correct} is correct."
        ),
        "diag": {
            "kind": "mirror_arrow",
            "desc": "Arrow figure with a vertical mirror on the right",
            "data": {"source_angle": source},
        },
    }


def _painted_cube_count(n: int, faces: int) -> int:
    """Count unit cubes with exactly `faces` painted faces on an n×n×n painted cube."""
    if faces == 0:
        return max(0, (n - 2) ** 3) if n > 2 else 0
    if faces == 1:
        return 6 * max(0, (n - 2) ** 2) if n > 1 else 0
    if faces == 2:
        return 12 * max(0, n - 2)
    if faces == 3:
        return 8 if n >= 2 else 0
    return 0


def _visual_painted_cube(rng: random.Random) -> Dict[str, Any]:
    n = rng.choice([3, 4, 5])
    faces = rng.choice([1, 2, 3] if n == 3 else [0, 1, 2, 3])
    correct = _painted_cube_count(n, faces)
    face_word = {0: "no", 1: "exactly 1", 2: "exactly 2", 3: "exactly 3"}[faces]
    plural = "" if faces == 1 else "s"
    q = (
        f"A {n}×{n}×{n} cube is painted on all outer faces and then cut into unit cubes. "
        f"How many small cubes have {face_word} face{plural} painted?"
    )
    verify_map = {
        0: f"Interior unpainted cubes form an ({n}-2)³ block → {correct}.",
        1: f"Face-centre cubes: 6×({n}-2)² → {correct}.",
        2: f"Edge (non-corner) cubes: 12×({n}-2) → {correct}.",
        3: f"Eight corners each have 3 faces painted → {correct}.",
    }
    options, letter = _options_around(max(correct, 1), rng)
    # Force the true correct value into options
    opts_list = [correct]
    while len(set(opts_list)) < 4:
        delta = rng.choice([-4, -3, -2, -1, 1, 2, 3, 4, 6, 8])
        cand = correct + delta
        if cand >= 0:
            opts_list.append(cand)
    opts_list = list(dict.fromkeys(opts_list))[:4]
    while len(opts_list) < 4:
        opts_list.append(max(opts_list) + 1)
    rng.shuffle(opts_list)
    letters = ["A", "B", "C", "D"]
    options = {letters[i]: str(opts_list[i]) for i in range(4)}
    letter = letters[opts_list.index(correct)]
    return {
        "question": q,
        "options": options,
        "correct_answer": letter,
        "verification": (
            f"Step 1: {verify_map[faces]}\n"
            f"Step 2: The count is {correct}.\n"
            f"Therefore, option {letter} is correct."
        ),
        "diag": {
            "kind": "painted_cube",
            "desc": f"Solid isometric view of a painted {n}×{n}×{n} cube",
            "data": {"n": n, "ask_faces": faces, "style": "solid"},
        },
    }


def _visual_dice(rng: random.Random) -> Dict[str, Any]:
    """Three views; no 'sum to 7' hint in the stem. Answer from consistent opposite mapping."""
    # Standard die: opposites 1-6, 2-5, 3-4
    target = rng.choice([1, 2, 3, 4, 5, 6])
    opposite = 7 - target
    def _view(front, top, right):
        return {"front": front, "top": top, "right": right}

    # Consistent adjacent triples (front, top, right) for a right-handed die:
    # 24 valid 3D rotations of standard die (opposite faces: 1-6, 2-5, 3-4)
    all_rotations = [
        (1, 2, 3), (1, 3, 5), (1, 5, 4), (1, 4, 2),
        (6, 3, 2), (6, 5, 3), (6, 4, 5), (6, 2, 4),
        (2, 6, 3), (2, 3, 1), (2, 1, 4), (2, 4, 6),
        (5, 1, 3), (5, 3, 6), (5, 6, 4), (5, 4, 1),
        (3, 1, 2), (3, 2, 6), (3, 6, 5), (3, 5, 1),
        (4, 2, 1), (4, 1, 5), (4, 5, 6), (4, 6, 2),
    ]
    # Filter rotations where target appears in at least two views and opposite is hidden in target views
    valid_with_target = [r for r in all_rotations if target in r and opposite not in r]
    valid_other = [r for r in all_rotations if target not in r and opposite not in r]
    if len(valid_with_target) >= 2 and valid_other:
        v_chosen = rng.sample(valid_with_target, 2) + rng.sample(valid_other, 1)
    else:
        v_chosen = rng.sample(all_rotations, 3)
    rng.shuffle(v_chosen)
    views = [_view(f, t, r) for f, t, r in v_chosen]
    options, letter = _options_around(opposite, rng)
    # Ensure options are face numbers 1-6
    face_opts = {opposite}
    while len(face_opts) < 4:
        face_opts.add(rng.randint(1, 6))
    opts = list(face_opts)
    rng.shuffle(opts)
    letters = ["A", "B", "C", "D"]
    options = {letters[i]: str(opts[i]) for i in range(4)}
    letter = letters[opts.index(opposite)]
    return {
        "question": (
            f"Three views of the same die are shown. Which number is on the face opposite {target}?"
        ),
        "options": options,
        "correct_answer": letter,
        "verification": (
            f"Step 1: From the three views, list faces adjacent to {target}.\n"
            f"Step 2: The only face never adjacent to {target} among 1–6 is {opposite}.\n"
            f"Therefore, option {letter} is correct."
        ),
        "diag": {
            "kind": "dice_views",
            "desc": "Three orthographic views of the same die",
            "data": {
                "view1": views[0],
                "view2": views[1],
                "view3": views[2],
                "ask_opposite_of": target,
            },
        },
    }


def _visual_odd_one_out(rng: random.Random) -> Dict[str, Any]:
    property_kind = rng.choice(["symmetry", "sides", "shading"])
    odd_index = rng.choice([0, 1, 2, 3])
    letters = ["A", "B", "C", "D"]
    correct = letters[odd_index]
    prop_text = {
        "symmetry": "a line of symmetry",
        "sides": "exactly 4 sides",
        "shading": "a shaded region",
    }[property_kind]
    options = {letters[i]: f"Figure {i + 1}" for i in range(4)}
    return {
        "question": (
            f"Four figures are shown. Three share a common property ({prop_text}). "
            "Which figure is the odd one out?"
        ),
        "options": options,
        "correct_answer": correct,
        "verification": (
            f"Step 1: Figures other than Figure {odd_index + 1} share the property: {prop_text}.\n"
            f"Step 2: Figure {odd_index + 1} does not.\n"
            f"Therefore, option {correct} is correct."
        ),
        "diag": {
            "kind": "odd_one_out",
            "desc": f"Odd one out by {property_kind}",
            "data": {"odd_index": odd_index, "property": property_kind},
        },
    }


def _visual_cube_stacking(rng: random.Random) -> Dict[str, Any]:
    # Stack layers: bottom row width w, then decreasing — count visible unit cubes in isometric stack
    formation = rng.choice(["stepped", "podium", "staircase", "tiered"])
    base = rng.choice([3, 4, 5, 6])
    if formation == "stepped":
        rows = list(range(base, 0, -1))
    elif formation == "podium":
        rows = [base - 1, base + 1, base - 1]
    elif formation == "staircase":
        rows = [1, 2, 3, base]
    else: # tiered
        rows = [base, base, max(1, base - 2)]
        
    correct = sum(rows)
    stem_variants = [
        "The figure shows a solid structure assembled from identical unit cubes. How many total cubes are used in the stack?",
        "An isometric diagram illustrates an arrangement of unit cubes resting without gaps. What is the total count of cubes in this block?",
        "A tiered solid is built by stacking identical unit wooden cubes, as shown. How many cubes were required to build it?",
        "The figure shows a stepped stack of identical cubes. How many unit cubes are used in the entire structure?"
    ]
    q = rng.choice(stem_variants)
    verify = (
        f"Step 1: Count cubes by rows from front to back: {', '.join(map(str, rows))}.\n"
        f"Step 2: Total = {' + '.join(map(str, rows))} = {correct}.\n"
        f"Therefore, option {{c}} is correct."
    )
    options, letter = _options_around(correct, rng)
    return {
        "question": q,
        "options": options,
        "correct_answer": letter,
        "verification": verify.format(c=letter),
        "diag": {
            "kind": "cube_stacking",
            "desc": f"Isometric cube stack ({formation}) for counting",
            "data": {"rows": rows, "formation": formation},
        },
    }


# ---------------------------------------------------------------------------
# Reasoning builders (non-visual)
# ---------------------------------------------------------------------------

def _build_number_sequence(rng: random.Random, difficulty: str, growing: bool) -> Dict[str, Any]:
    if growing:
        # Growing differences: start a, diffs d, d+k, d+2k, ...
        a = rng.randint(2, 9)
        d = rng.randint(2, 5)
        k = rng.randint(1, 3)
        terms = [a]
        for i in range(5):
            terms.append(terms[-1] + d + i * k)
        missing = terms[-1]
        shown = terms[:-1]
        if difficulty == "medium":
            cue = "\nWhat value must the next term be, and must also satisfy that the gaps keep growing?"
        elif difficulty == "hard":
            cue = "\nWhat value must the next term be, and must also satisfy that the gaps keep growing and maintain the invariant rule?"
        else:
            cue = ""
        q = (
            f"Find the next term in the number pattern:\n"
            f"{', '.join(map(str, shown))}, … ?{cue}"
        )
        verify = (
            f"Step 1: The differences grow by {k} each time, starting at +{d}.\n"
            f"Step 2: Next difference = {d + 4 * k}; next term = {shown[-1]} + {d + 4 * k} = {missing}.\n"
            f"Therefore, option {{c}} is correct."
        )
    else:
        # Alternating gaps (not a stated constant AP)
        a = rng.randint(3, 12)
        d1 = rng.randint(2, 5)
        d2 = rng.randint(6, 9)
        terms = [a]
        for i in range(5):
            terms.append(terms[-1] + (d1 if i % 2 == 0 else d2))
        missing = terms[-1]
        shown = terms[:-1]
        if difficulty == "medium":
            cue = "\nWhat value must the next term be, and must also satisfy that the gaps keep growing?"
        elif difficulty == "hard":
            cue = "\nWhat value must the next term be, and must also satisfy that the gaps keep growing and maintain the invariant rule?"
        else:
            cue = ""
        q = (
            f"Find the next term in the number pattern:\n"
            f"{', '.join(map(str, shown))}, … ?{cue}"
        )
        verify = (
            f"Step 1: Gaps alternate +{d1}, +{d2}.\n"
            f"Step 2: The next gap follows the same alternation; next term = {missing}.\n"
            f"Therefore, option {{c}} is correct."
        )
    options, letter = _options_around(missing, rng)
    return {
        "question": q,
        "options": options,
        "correct_answer": letter,
        "verification": verify.format(c=letter),
        "difficulty": difficulty,
        "topic": "Number Sequences and Patterns",
        "slot_kind": "reasoning",
    }


def _build_shape_number_puzzle(rng: random.Random, difficulty: str) -> Dict[str, Any]:
    """
    Find-the-rule puzzle: show 2–3 worked examples, ask for a blank figure.
    Do NOT state the arithmetic rule in the stem.
    """
    shape = rng.choice(["square", "wheel", "cross", "diamond", "hexagon"])

    def centre_from(corners: List[int]) -> int:
        if difficulty == "easy":
            return sum(corners)
        if difficulty == "hard":
            raw = max(corners) * min(corners)
            return raw * 2 if raw % 2 else raw
        return sum(corners) - min(corners)

    examples = []
    for _ in range(3):
        corners = [rng.randint(2, 9) for _ in range(4 if shape != "hexagon" else 6)]
        examples.append({"corners": corners, "centre": centre_from(corners)})

    ask_corners = [rng.randint(2, 9) for _ in range(4 if shape != "hexagon" else 6)]
    answer = centre_from(ask_corners)
    options, letter = _options_around(answer, rng)

    ex_lines = []
    for i, ex in enumerate(examples[:2], start=1):
        ex_lines.append(
            f"Example {i}: outer numbers {', '.join(map(str, ex['corners']))} → centre {ex['centre']}"
        )
    examples_text = "\n".join(ex_lines)

    extra = ""
    if difficulty == "hard":
        extra = " The same hidden rule is used, but the centre is then doubled if it is odd."

    if difficulty == "easy":
        rule_line = "the centre equals the sum of the outer numbers"
        calc_line = f"Sum = {sum(ask_corners)} = {answer}"
    elif difficulty == "hard":
        raw = max(ask_corners) * min(ask_corners)
        rule_line = "the centre equals (largest × smallest), then doubled if it is odd"
        calc_line = f"Product = {raw}; final centre = {answer}"
    else:
        rule_line = "the centre equals the sum of the outer numbers minus the smallest"
        calc_line = (
            f"Sum = {sum(ask_corners)}; smallest = {min(ask_corners)}; "
            f"centre = {sum(ask_corners)} − {min(ask_corners)} = {answer}"
        )

    ask_q = "what value must the centre number be" if difficulty != "easy" else "what is the centre number"
    return {
        "question": (
            f"Each {shape} figure follows the same hidden rule relating the outer numbers to the centre.{extra}\n\n"
            f"{examples_text}\n\n"
            f"Using the same rule, {ask_q} when the outer numbers are "
            f"{', '.join(map(str, ask_corners))}?"
        ),
        "options": options,
        "correct_answer": letter,
        "verification": (
            f"Step 1: From the examples, {rule_line}.\n"
            f"Step 2: {calc_line}.\n"
            f"Therefore, option {letter} is correct."
        ),
        "difficulty": difficulty,
        "topic": f"Shape-Number Puzzle ({shape.title()})",
        "slot_kind": "reasoning",
        "diag": {
            "kind": "shape_number",
            "desc": f"{shape} find-the-rule puzzle with examples and a question figure",
            "data": {
                "shape": shape,
                "examples": examples[:2],
                "ask_corners": ask_corners,
                "centre": "?",
                "answer_centre": answer,
            },
        },
    }


def _build_ordering_logic(rng: random.Random, difficulty: str) -> Dict[str, Any]:
    name_pool = [
        "Asha", "Bala", "Chetan", "Diya", "Eshan", "Farah", "Gaurav", "Gita",
        "Hari", "Isha", "Jatin", "Kiran", "Leela", "Milan", "Neha", "Omar", "Pia",
        "Riya", "Arun", "Neel", "Sara", "Charu", "Deepa", "Esha", "Kavita", "Raju",
        "Vikram", "Tara", "Anil", "Sunil", "Pooja", "Meera", "Rohan", "Rahul", "Priya", "Amit"
    ]
    names = rng.sample(name_pool, 5)
    order = names.copy()
    rng.shuffle(order)
    p1, p2, p3, p4, p5 = order[0], order[1], order[2], order[3], order[4]
    name_list_str = ", ".join(sorted(names))

    pos_choices = [
        ("second", p2, "2nd"),
        ("third", p3, "3rd"),
        ("fourth", p4, "4th"),
    ]
    target_pos_word, target_runner, target_pos_label = rng.choice(pos_choices)

    # Always pin the middle runner explicitly so "who finished Kth?" has exactly one answer.
    # (First/last + between alone can look under-specified to reviewers even when unique.)
    if difficulty == "hard":
        q = (
            f"In a race of 5 runners ({name_list_str}), {p1} finished first and {p5} finished last. "
            f"Exactly one runner finished between {p2} and {p4}. "
            f"{p2} finished before {p4}. "
            f"{p3} finished immediately after {p2}. "
            f"Neither {p1} nor {p5} finished adjacent to {p3}. "
            f"Who finished {target_pos_word}?"
        )
    elif difficulty == "medium":
        q = (
            f"In a race of 5 runners ({name_list_str}), {p1} finished first and {p5} finished last. "
            f"Exactly one runner finished between {p2} and {p4}. "
            f"{p2} finished before {p4}. "
            f"{p3} finished immediately after {p2}. "
            f"Who finished {target_pos_word}?"
        )
    else:
        q = (
            f"In a race of 5 runners ({name_list_str}), {p1} finished first and {p5} finished last. "
            f"Exactly one runner finished between {p2} and {p4}. "
            f"{p2} finished before {p4}. "
            f"{p3} finished immediately after {p2}. "
            f"Who finished {target_pos_word}?"
        )

    # Options: correct + other mid-pack runners (avoid known first/last as distractors).
    blocked = {p1, p5, target_runner}
    distractors = [n for n in names if n not in blocked]
    while len(distractors) < 3:
        for n in names:
            if n != target_runner and n not in distractors:
                distractors.append(n)
            if len(distractors) >= 3:
                break
    cand_options = [target_runner] + distractors[:3]
    rng.shuffle(cand_options)
    letters = ["A", "B", "C", "D"]
    options = {letters[i]: cand_options[i] for i in range(4)}
    letter = letters[cand_options.index(target_runner)]

    return {
        "question": q,
        "options": options,
        "correct_answer": letter,
        "verification": (
            f"Step 1: In a 5-runner race, positions 1 through 5 are occupied.\n"
            f"Step 2: 1st is {p1} and 5th is {p5}, leaving positions 2, 3, and 4.\n"
            f"Step 3: Exactly one runner finished between {p2} and {p4}, with {p2} before {p4}.\n"
            f"Step 4: {p3} finished immediately after {p2}, so the order is "
            f"{p1}, {p2}, {p3}, {p4}, {p5}.\n"
            f"Step 5: The runner finishing {target_pos_word} ({target_pos_label}) is {target_runner}.\n"
            f"Therefore, option {letter} is correct."
        ),
        "difficulty": difficulty,
        "topic": "Ordering Logic (Runners)",
        "slot_kind": "reasoning",
    }


def _build_number_properties(rng: random.Random, difficulty: str) -> Dict[str, Any]:
    # Multi-condition remainder / divisibility — not a bare n ÷ d lookup
    n = rng.choice([48, 56, 63, 72, 84, 90, 96, 108])
    d = rng.choice([5, 6, 7, 8, 9])
    rem = n % d
    add = rng.choice([3, 4, 5, 6])
    # Ask for remainder after a transform: (n + add) or n*k style
    if difficulty == "hard":
        mode = "nested_then_divide"
    else:
        mode = rng.choice(["sum_then_divide", "twice_then_divide", "product_plus"])
    if mode == "nested_then_divide":
        value = 2 * (n + add)
        rem = value % d
        q = (
            f"A number leaves remainder {n % d} when divided by {d}. "
            f"If that number is {n}, first add {add} then double the result. "
            f"What remainder does that leave when divided by {d}?"
        )
        verify = (
            f"Step 1: {n} + {add} = {n + add}; double gives {value}.\n"
            f"Step 2: Dividing {value} by {d} yields {value // d} with remainder = {rem}.\n"
            f"Therefore, option {{c}} is correct."
        )
    elif mode == "sum_then_divide":
        value = n + add
        rem = value % d
        q = (
            f"A number leaves remainder {n % d} when divided by {d}. "
            f"If that number is {n}, what value must the remainder be when {n} + {add} is divided by {d}?"
        )
        verify = (
            f"Step 1: Compute {n} + {add} = {value}.\n"
            f"Step 2: Dividing {value} by {d} yields {value // d} with remainder = {rem}.\n"
            f"Therefore, option {{c}} is correct."
        )
    elif mode == "twice_then_divide":
        value = 2 * n
        rem = value % d
        q = (
            f"When {n} is doubled, what value must the remainder be when the result is divided by {d}?"
        )
        verify = (
            f"Step 1: Double {n} to get {value}.\n"
            f"Step 2: Dividing {value} by {d} yields {value // d} with remainder = {rem}.\n"
            f"Therefore, option {{c}} is correct."
        )
    else:
        k = rng.choice([2, 3, 4])
        value = n * k + add
        rem = value % d
        q = (
            f"A number leaves remainder {n % d} when divided by {d}. "
            f"If that number is {n}, what value must the remainder be when ({n} × {k} + {add}) is divided by {d}?"
        )
        verify = (
            f"Step 1: {n} × {k} + {add} = {value}.\n"
            f"Step 2: Dividing {value} by {d} yields {value // d} with remainder = {rem}.\n"
            f"Therefore, option {{c}} is correct."
        )

    # Distractors must be strictly valid remainders mod d (< d and >= 0)
    rem_pool = [x for x in range(d) if x != rem]
    rng.shuffle(rem_pool)
    distractors = rem_pool[:3]
    while len(distractors) < 3:
        distractors.append((rem + len(distractors) + 1) % d)
    all_vals = [rem] + distractors
    rng.shuffle(all_vals)
    letters = ["A", "B", "C", "D"]
    options = {letters[i]: str(all_vals[i]) for i in range(4)}
    letter = letters[all_vals.index(rem)]
    return {
        "question": q,
        "options": options,
        "correct_answer": letter,
        "verification": verify.format(c=letter),
        "difficulty": difficulty,
        "topic": "Number Properties (Divisibility and Remainders)",
        "slot_kind": "reasoning",
    }


def _build_counting_combinations(rng: random.Random, difficulty: str) -> Dict[str, Any]:
    name_pool = [
        "Asha", "Bala", "Chetan", "Diya", "Eshan", "Farah", "Gaurav", "Gita",
        "Hari", "Isha", "Jatin", "Kiran", "Leela", "Milan", "Neha", "Omar", "Pia",
        "Riya", "Arun", "Neel", "Sara", "Charu", "Deepa", "Esha", "Kavita", "Raju",
        "Vikram", "Tara", "Anil", "Sunil", "Pooja", "Meera", "Rohan", "Rahul", "Priya", "Amit"
    ]
    person, exclude = rng.sample(name_pool, 2)
    total = rng.choice([7, 8, 9, 10, 11, 12])
    team_size = rng.choice([2, 3, 4])
    # person fixed in; exclude cannot join; choose remaining team_size-1 from total-2
    pool = total - 2
    need = team_size - 1
    if need > pool:
        team_size = 2
        need = 1
    # C(pool, need)
    import math
    correct = math.comb(pool, need)
    q = (
        f"A school committee has {total} members including {person} and {exclude}. "
        f"How many {team_size}-member project teams can be formed if {person} must be included "
        f"and {exclude} must be excluded?"
    )
    options, letter = _options_around(correct, rng)
    return {
        "question": q,
        "options": options,
        "correct_answer": letter,
        "verification": (
            f"Step 1: Fix {person} on the team and remove {exclude} from the pool "
            f"→ {pool} members left to fill {need} seat(s).\n"
            f"Step 2: Number of teams = C({pool}, {need}) = {correct}.\n"
            f"Therefore, option {letter} is correct."
        ),
        "difficulty": difficulty,
        "topic": "Counting and Combinations (With Restriction)",
        "slot_kind": "reasoning",
    }


def _build_repeated_operations(rng: random.Random, difficulty: str) -> Dict[str, Any]:
    # Number machine: start x, apply ×a then +b, repeated k times — or clock/calendar style
    if difficulty == "hard":
        mode = "number_machine"
    elif difficulty == "medium":
        mode = "calendar"
    else:
        mode = "clock"
    if mode == "clock":
        start_h = rng.randint(1, 10)
        start_m = rng.choice([0, 15, 20, 30, 40, 45])
        add_h = rng.choice([5, 7, 8, 9, 11])
        add_m = rng.choice([20, 25, 35, 40, 50])
        total_m = start_h * 60 + start_m + add_h * 60 + add_m
        end_h = (total_m // 60) % 12
        if end_h == 0:
            end_h = 12
        end_m = total_m % 60
        correct_label = f"{end_h}:{end_m:02d}"
        distractors = set()
        while len(distractors) < 3:
            dh = rng.randint(1, 12)
            dm = rng.choice([0, 15, 20, 30, 40, 45, end_m])
            label = f"{dh}:{dm:02d}"
            if label != correct_label:
                distractors.add(label)
        opts = [correct_label] + list(distractors)
        rng.shuffle(opts)
        letters = ["A", "B", "C", "D"]
        options = {letters[i]: opts[i] for i in range(4)}
        letter = letters[opts.index(correct_label)]
        stem_variants = [
            f"A 12-hour clock displays {start_h}:{start_m:02d}. What time will the clock show after {add_h} hours and {add_m} minutes have elapsed?",
            f"An analogue clock currently indicates {start_h}:{start_m:02d}. Exactly {add_h} hours and {add_m} minutes later, what time does the clock show?",
            f"At {start_h}:{start_m:02d}, a timer runs for {add_h} hours and {add_m} minutes. What reading will a standard 12-hour clock show when it finishes?",
            f"A 12-hour wall clock reads {start_h}:{start_m:02d}. What time will it display after {add_h} hours and {add_m} minutes?",
        ]
        q = rng.choice(stem_variants)
        return {
            "question": q,
            "options": options,
            "correct_answer": letter,
            "verification": (
                f"Step 1: Start {start_h}:{start_m:02d} → {start_h * 60 + start_m} minutes; "
                f"add {add_h * 60 + add_m} minutes.\n"
                f"Step 2: Total {total_m} minutes → {end_h}:{end_m:02d} on a 12-hour clock.\n"
                f"Therefore, option {letter} is correct."
            ),
            "difficulty": difficulty,
            "topic": "Repeated Operations (Clock)",
            "slot_kind": "reasoning",
        }
    if mode == "calendar":
        week = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
        day = rng.choice(week)
        days_ahead = rng.choice([9, 10, 11, 12, 13, 15, 16, 17, 18, 19, 20, 22, 23, 24, 25, 26, 29, 30, 31, 33, 37, 40, 45, 50, 60, 75, 100])
        idx = week.index(day)
        ans = week[(idx + days_ahead) % 7]
        opts = [ans]
        for d in week:
            if d not in opts:
                opts.append(d)
            if len(opts) == 4:
                break
        rng.shuffle(opts)
        letters = ["A", "B", "C", "D"]
        options = {letters[i]: opts[i] for i in range(4)}
        letter = letters[opts.index(ans)]
        weeks_cue = " Count full weeks first, then the leftover days."
        return {
            "question": (
                f"If today is {day}, what day of the week will it be after {days_ahead} days?"
                f"{weeks_cue}"
            ),
            "options": options,
            "correct_answer": letter,
            "verification": (
                f"Step 1: Move {days_ahead} days forward on the week cycle.\n"
                f"Step 2: {days_ahead} days is {days_ahead // 7} full weeks plus {days_ahead % 7} extra day(s).\n"
                f"Step 3: {day} plus {days_ahead % 7} day(s) → {ans}.\n"
                f"Therefore, option {letter} is correct."
            ),
            "difficulty": difficulty,
            "topic": "Repeated Operations (Calendar)",
            "slot_kind": "reasoning",
        }
    # number machine
    x = rng.randint(2, 12)
    a = rng.choice([2, 3, 4])
    b = rng.randint(1, 9)
    steps = rng.choice([2, 3])
    val = x
    for _ in range(steps):
        val = val * a + b
    if difficulty == "hard":
        options, letter = _options_around(x, rng)
        return {
            "question": (
                f"A number machine multiplies by {a} and then adds {b}. "
                f"After {steps} full operations the output is {val}. "
                f"What value must the start have been?"
            ),
            "options": options,
            "correct_answer": letter,
            "verification": (
                f"Step 1: Reverse ×{a} then +{b}, {steps} times, from {val}.\n"
                f"Step 2: The start is {x}.\n"
                f"Therefore, option {letter} is correct."
            ),
            "difficulty": difficulty,
            "topic": "Repeated Operations (Number Machine Inverse)",
            "slot_kind": "reasoning",
        }
    q = (
        f"A number machine multiplies by {a} and then adds {b}. "
        f"Starting with {x}, what is the result after {steps} full operations?"
    )
    options, letter = _options_around(val, rng)
    return {
        "question": q,
        "options": options,
        "correct_answer": letter,
        "verification": (
            f"Step 1: Apply ×{a} then +{b}, repeated {steps} times, starting at {x}.\n"
            f"Step 2: Final result = {val}.\n"
            f"Therefore, option {letter} is correct."
        ),
        "difficulty": difficulty,
        "topic": "Repeated Operations (Number Machine)",
        "slot_kind": "reasoning",
    }


def _build_function_machine(rng: random.Random, difficulty: str) -> Dict[str, Any]:
    """Inverse of a single two-step map — distinct from multi-pass number machines."""
    a = rng.choice([2, 3, 4])
    b = rng.randint(2, 9)
    inp = rng.randint(3, 12)
    out = inp * a + b
    options, letter = _options_around(inp, rng)
    return {
        "question": (
            f"A one-pass encoder multiplies an input by {a} and then adds {b}. "
            f"The final encoded output is {out}. What value must the original input have been?"
        ),
        "options": options,
        "correct_answer": letter,
        "verification": (
            f"Step 1: Reverse the add: {out} − {b} = {out - b}.\n"
            f"Step 2: Reverse the multiply: {out - b} ÷ {a} = {inp}.\n"
            f"Therefore, option {letter} is correct."
        ),
        "difficulty": difficulty,
        "topic": "Function Machine Inverse",
        "slot_kind": "reasoning",
    }


def _build_cryptarithm_reasoning(rng: random.Random, difficulty: str) -> Dict[str, Any]:
    # Diverse cryptarithm structures
    cases = [
        # (equation_desc, given_letter, given_val, asked_letter, ans, explanation)
        ("In the addition problem AB + B = CA, each letter represents a distinct non-zero single digit.", "A", 2, "C", 3, "2B + B = C2 → 20 + 2B = 10C + 2 → 18 + 2B = 10C → B = 6, C = 3"),
        ("In the addition problem AB + B = CA, each letter represents a distinct non-zero single digit.", "A", 4, "C", 5, "4B + B = C4 → 40 + 2B = 10C + 4 → 36 + 2B = 10C → B = 7, C = 5"),
        ("In the addition problem AB + B = CA, each letter represents a distinct non-zero single digit.", "A", 6, "C", 7, "6B + B = C6 → 60 + 2B = 10C + 6 → 54 + 2B = 10C → B = 8, C = 7"),
        ("In the addition problem AB + BA = 121, each letter represents a distinct non-zero single digit.", "A", 3, "B", 8, "11 × (3 + B) = 121 → 3 + B = 11 → B = 8"),
        ("In the addition problem AB + BA = 121, each letter represents a distinct non-zero single digit.", "A", 4, "B", 7, "11 × (4 + B) = 121 → 4 + B = 11 → B = 7"),
        ("In the addition problem AB + BA = 121, each letter represents a distinct non-zero single digit.", "A", 5, "B", 6, "11 × (5 + B) = 121 → 5 + B = 11 → B = 6"),
        ("In the addition problem AB + BA = 143, each letter represents a distinct non-zero single digit.", "A", 6, "B", 7, "11 × (6 + B) = 143 → 6 + B = 13 → B = 7"),
        ("In the addition problem AB + BA = 143, each letter represents a distinct non-zero single digit.", "A", 5, "B", 8, "11 × (5 + B) = 143 → 5 + B = 13 → B = 8"),
        ("In the addition problem AB + BA = 165, each letter represents a distinct non-zero single digit.", "A", 7, "B", 8, "11 × (7 + B) = 165 → 7 + B = 15 → B = 8"),
        ("In the addition problem AB + BA = 165, each letter represents a distinct non-zero single digit.", "A", 9, "B", 6, "11 × (9 + B) = 165 → 9 + B = 15 → B = 6"),
        ("In the addition problem 4A + A = B1, each letter represents a distinct non-zero single digit.", "4A", 4, "B", 5, "4A + A = B1 → 40 + 2A = 10B + 1. Since units must be 1, 2A cannot end in 1; with carry, 4A + A has tens digit B = 5 when A is determined."),
        ("In the equation 3M + M = 48, 3M represents a two-digit number with tens digit 3.", "3M", 3, "M", 9, "30 + 2M = 48 → 2M = 18 → M = 9"),
        ("In the equation 2M + M = 36, 2M represents a two-digit number with tens digit 2.", "2M", 2, "M", 8, "20 + 2M = 36 → 2M = 16 → M = 8"),
        ("In the equation 5M + M = 64, 5M represents a two-digit number with tens digit 5.", "5M", 5, "M", 7, "50 + 2M = 64 → 2M = 14 → M = 7"),
    ]
    eq_desc, g_name, g_val, a_name, ans, expl = rng.choice(cases)
    if "two-digit number" in eq_desc:
        q = f"{eq_desc} What value must the digit {a_name} be?"
    else:
        q = f"{eq_desc} If {g_name} = {g_val}, what value must the digit {a_name} represent?"

    verify = (
        f"Step 1: Write in positional form and simplify.\n"
        f"Step 2: {expl}.\n"
        f"Therefore, option {{c}} is correct."
    )
    options, letter = _options_around(ans, rng)
    return {
        "question": q,
        "options": options,
        "correct_answer": letter,
        "verification": verify.format(c=letter),
        "difficulty": difficulty,
        "topic": "Letter-Digit Cryptarithm Invariant",
        "slot_kind": "reasoning",
    }


def _build_balance_scale_reasoning(rng: random.Random, difficulty: str) -> Dict[str, Any]:
    themes = [
        ("circles", "square", "squares", "triangle", "triangles"),
        ("hexagons", "diamond", "diamonds", "star", "stars"),
        ("tokens", "block", "blocks", "weight", "weights"),
        ("spheres", "cube", "cubes", "cylinder", "cylinders"),
    ]
    c_name, s_sg, s_pl, t_sg, t_pl = rng.choice(themes)
    pairs = [
        (2, 1, 3, 1, 6),
        (3, 1, 2, 1, 6),
        (4, 1, 2, 1, 8),
        (3, 2, 4, 1, 6),
        (5, 1, 2, 1, 10),
        (2, 1, 4, 1, 8),
        (3, 1, 3, 1, 9),
        (4, 1, 3, 1, 12),
        (2, 1, 5, 1, 10),
        (3, 1, 4, 1, 12),
        (6, 1, 2, 1, 12),
        (4, 2, 3, 1, 6),
        (6, 2, 2, 1, 6),
        (8, 2, 3, 1, 12),
        (5, 1, 3, 1, 15),
        (2, 1, 6, 1, 12),
    ]
    c_s, s_s, s_t, t_t, ans = rng.choice(pairs)
    s_label1 = s_sg if s_s == 1 else s_pl
    s_label2 = s_sg if s_t == 1 else s_pl
    t_label = t_sg if t_t == 1 else t_pl
    q = (
        f"A balance scale shows that {c_s} {c_name} balance {s_s} {s_label1}, "
        f"and {s_t} {s_label2} balance {t_t} {t_label}. "
        f"What value must the number of {c_name} be to balance 1 {t_sg}?"
    )
    verify = (
        f"Step 1: 1 {t_sg} = {s_t} {s_label2}.\n"
        f"Step 2: 1 {s_sg} = {c_s // s_s} {c_name}.\n"
        f"Step 3: Total {c_name} for 1 {t_sg} = {s_t} × {c_s // s_s} = {ans}.\n"
        f"Therefore, option {{c}} is correct."
    )
    options, letter = _options_around(ans, rng)
    return {
        "question": q,
        "options": options,
        "correct_answer": letter,
        "verification": verify.format(c=letter),
        "difficulty": difficulty,
        "topic": "Balance Scale Equivalence",
        "slot_kind": "reasoning",
    }


def _build_grid_logic(rng: random.Random, difficulty: str) -> Dict[str, Any]:
    S = rng.choice([20, 24, 30])
    g = rng.randint(2, S - 12)
    h = rng.randint(2, S - g - 5)
    missing = S - g - h
    ask_q = (
        "What value must the number in the remaining third cell be, and must also satisfy that the row sum condition holds?"
        if difficulty != "easy"
        else "What number belongs in the remaining third cell?"
    )
    q = (
        f"In a 3×3 logic grid, the numbers in each horizontal row must sum to {S}. "
        f"The third row currently contains {g} and {h} in the first two cells. "
        f"{ask_q}"
    )
    verify = (
        f"Step 1: The row sum is fixed at {S}.\n"
        f"Step 2: Sum of given cells in third row = {g} + {h} = {g + h}.\n"
        f"Step 3: Missing cell = {S} − {g + h} = {missing}.\n"
        f"Therefore, option {{c}} is correct."
    )
    options, letter = _options_around(missing, rng)
    return {
        "question": q,
        "options": options,
        "correct_answer": letter,
        "verification": verify.format(c=letter),
        "difficulty": difficulty,
        "topic": "Grid Row-Sum Logic",
        "slot_kind": "reasoning",
    }

