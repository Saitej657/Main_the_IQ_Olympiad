"""
In-paper uniqueness: one reasoning template, one number-set.

A paper fails if two stems share a family, an identical skeleton, a high token Jaccard,
or the same multiset of numbers.
"""

from __future__ import annotations

import re
from typing import List, Optional, Set, Tuple

from src.schemas.question import CanonicalQuestion

# Named families — parameter swaps still collide.
TEMPLATE_FAMILIES: List[Tuple[str, re.Pattern]] = [
    ("square_diagonals_triangles", re.compile(r"square with both diagonals", re.I)),
    ("matchstick_equal_squares", re.compile(r"matchsticks are needed to make", re.I)),
    ("shape_number_hidden_centre", re.compile(r"hidden rule relating the outer", re.I)),
    ("coordinate_move_table", re.compile(r"follows these moves", re.I)),
    ("weekly_average", re.compile(r"average weekly amount", re.I)),
    ("fiction_nonfiction_pct", re.compile(r"percentage of all items are non-fiction", re.I)),
    ("coach_timetable", re.compile(r"stops \d+ minutes, then travels", re.I)),
    ("combined_work_together", re.compile(r"if both work together", re.I)),
    ("sufficiency_who_highest", re.compile(r"who scored highest", re.I)),
    ("paired_multiples_statements", re.compile(r"every multiple of \d+ is", re.I)),
    ("four_student_equal_teams", re.compile(r"split into two teams of equal size", re.I)),
    ("equation_plus_equals_twice", re.compile(r"plus .+ equals twice the number", re.I)),
    ("cipher_from_example", re.compile(r"a cipher sends [a-z]{2}", re.I)),
    ("clock_add_hours", re.compile(r"12-hour clock shows", re.I)),
    ("number_machine", re.compile(r"number machine multiplies", re.I)),
    ("next_term_pattern", re.compile(r"next term in the number pattern", re.I)),
    ("club_k_member_teams", re.compile(r"how many \d+-member teams", re.I)),
    ("boat_still_water", re.compile(r"boat speed in still water", re.I)),
    ("acid_add_water", re.compile(r"litres of water must be added", re.I)),
    ("prize_ratio_share", re.compile(r"shared in the ratio", re.I)),
    ("times_as_old", re.compile(r"times as old as", re.I)),
    ("fixed_perimeter_max_area", re.compile(r"largest possible area", re.I)),
    ("odd_square_fallacy", re.compile(r"and my example proves it for all odds", re.I)),
    ("distance_speed_assumption", re.compile(r"distance = speed", re.I)),
    ("study_slot_three_tasks", re.compile(r"-minute study slot", re.I)),
    ("plan_deadline_budget", re.compile(r"must finish within \d+ days and spend at most", re.I)),
    ("seating_left_right_ends", re.compile(r"left end and .+ right end|sits leftmost", re.I)),
    ("grid_no_shared_edge", re.compile(r"no two shaded cells share an edge", re.I)),
    ("triangle_inequality_sides", re.compile(r"constructed into a triangle", re.I)),
    ("venn_both_or_exactly_one", re.compile(r"do neither", re.I)),
    ("two_stage_then_rest", re.compile(r"then rests \d+ h", re.I)),
    ("bar_combined_difference", re.compile(r"achieve combined than", re.I)),
    ("greatest_lead_two_column", re.compile(r"greatest lead of", re.I)),
    ("interval_greatest_increase", re.compile(r"increase the greatest", re.I)),
    ("handshake_count", re.compile(r"how many handshakes", re.I)),
    ("tiered_pricing", re.compile(r"for the first \d+ km and", re.I)),
    ("always_even_expression", re.compile(r"always even for every whole number", re.I)),
    ("mapping_y_equals_x", re.compile(r"reflection of every point across the line y", re.I)),
    ("exactly_two_symmetry_lines", re.compile(r"exactly two lines of symmetry", re.I)),
    ("domino_which_board", re.compile(r"completely covered by 1×2 dominoes", re.I)),
    ("function_machine_inverse", re.compile(r"what value must the original input have been", re.I)),
    ("number_machine_inverse_start", re.compile(r"what value must the start have been", re.I)),
    ("nested_remainder_transform", re.compile(r"first add .+ then double the result", re.I)),
    ("missing_week_average", re.compile(r"week 4 is missing", re.I)),
    ("stop_skipped_arrival", re.compile(r"if the stop is skipped", re.I)),
    ("score_frequency_mean", re.compile(r"score distribution of|distribution of \d+ students", re.I)),
    ("outlier_read_metric", re.compile(r"refer to the figure of .+ for four units", re.I)),
    ("workshop_fair_tasks", re.compile(r"tasks completed in a school fair|points scored in a weekend workshop", re.I)),
    ("pigeonhole_minimum", re.compile(r"minimum number of .+ to guarantee", re.I)),
    ("scaling_area_fallacy", re.compile(r"each side of a .+ is increased by", re.I)),
    ("average_speed_fallacy", re.compile(r"average speed of \(.*\) / 2|harmonic mean", re.I)),
    ("parity_state_flip", re.compile(r"coins are placed on a table|flipping .* coins", re.I)),
    ("sufficient_triangle_angles", re.compile(r"sufficient to prove the triangle is isosceles", re.I)),
    ("contrapositive_claim", re.compile(r"logically equivalent to the conditional claim", re.I)),
    ("equal_sum_partition", re.compile(r"partitioned into two non-empty subsets with equal sum", re.I)),
    ("latin_grid_completion", re.compile(r"completes the .* row of a 3×3 grid", re.I)),
    ("manhattan_obstacle_path", re.compile(r"shortest grid path from \(0, 0\) to", re.I)),
    ("composite_geometric_map", re.compile(r"reflection across the x-axis followed by a translation", re.I)),
    ("arithmetic_cryptarithm", re.compile(r"digit assigned to letter|each letter is a distinct digit|distinct digit from 0 to 9", re.I)),
    ("overlapping_intervals", re.compile(r"total busy time of both shifts|overlapping time intervals", re.I)),
    ("clock_hand_angle", re.compile(r"smaller angle between the hour hand and the minute hand", re.I)),
    ("lcm_cycle_sync", re.compile(r"flash together next|complete a lap simultaneously", re.I)),
    ("work_backward_account", re.compile(r"how much money did .+ start with", re.I)),
    ("rate_efficiency_shift", re.compile(r"then finishes the rest at half speed", re.I)),
    ("cumulative_distance_table", re.compile(r"cumulative distance covered", re.I)),
    ("grouped_metric_comparison", re.compile(r"comparing two routes|comparing two schools", re.I)),
    ("budget_pie_fraction", re.compile(r"budget distribution across four departments", re.I)),
    ("double_filter_table", re.compile(r"how many candidates satisfy both criteria", re.I)),
    ("balance_scale_equivalence", re.compile(r"balance scale shows that|how many circles balance", re.I)),
    ("grid_row_sum_logic", re.compile(r"numbers in each row sum to|3×3 logic grid", re.I)),
    # New DECIDE archetypes
    ("gcd_lcm_product_claim", re.compile(r"GCD.*LCM.*product of the two numbers", re.I)),
    (
        "product12_implies_multiple_of_6",
        re.compile(
            r"product of two positive integers.{0,100}divisible by 12.{0,160}"
            r"(?:multiple of 6|divisible by 6)",
            re.I | re.S,
        ),
    ),
    (
        "generic_claim_evaluation",
        re.compile(r"which statement correctly evaluates this claim", re.I),
    ),
    (
        "generic_counterexample_search",
        re.compile(r"valid counterexample (?:to|that disproves) .{0,40}claim", re.I),
    ),
    ("digit_sum_divisibility", re.compile(r"digit-sum divisibility rule", re.I)),
    ("rect_square_perimeter_area", re.compile(r"square and a rectangle both have a perimeter", re.I)),
    ("profit_loss_margin", re.compile(r"profit percentage is calculated as", re.I)),
    ("factor_counting_claim", re.compile(r"has exactly \d+ positive factors", re.I)),
    ("prime_gap_analysis", re.compile(r"gap between the consecutive primes", re.I)),
    ("remainder_cycle_pattern", re.compile(r"remainder when \d+\^\d+ is divided by", re.I)),
    ("mean_median_comparison", re.compile(r"which is greater.*mean or the median", re.I)),
    # New CREATE archetypes
    ("net_fold_cube", re.compile(r"nets can be folded into a cube", re.I)),
    ("magic_constant_square", re.compile(r"magic square uses the numbers 1 through", re.I)),
    ("staircase_number_sum", re.compile(r"staircase number.*sum of consecutive", re.I)),
    ("bracket_placement_order", re.compile(r"place one pair of brackets.*expression", re.I)),
    ("prime_product_index_form", re.compile(r"product of prime factors in index form", re.I)),
    ("colour_constraint_map", re.compile(r"minimum number of colours.*adjacent regions", re.I)),
    ("digit_rearrange_diff", re.compile(r"largest and smallest 3-digit numbers", re.I)),
    ("function_composition_eval", re.compile(r"construct the composition g\(f\(", re.I)),
]


def extract_table(text: str) -> Optional[str]:
    tbls = re.findall(r"\|[^\n]+\|\n\|[\s:\-|]+\|\n(?:\|[^\n]+\|\n?)+", text or "")
    if tbls:
        return re.sub(r"\s+", " ", tbls[0].strip().lower())
    return None


def structure_skeleton(text: str) -> str:
    t = (text or "").lower()
    t = re.sub(r"\b\d+(?:\.\d+)?\b", "N", t)
    t = re.sub(
        r"\b(?:asha|bala|chetan|diya|eshan|farah|gita|hari|isha|jatin|kiran|"
        r"leela|milan|neha|omar|pia|riya|arun|neel|sara|orion|nova|pulse|"
        r"summit|vertex|atlas|nimbus|beacon)\b",
        "NAME",
        t,
    )
    t = re.sub(r"[^a-z\s]", " ", t)
    t = re.sub(r"\s+", " ", t).strip()
    return t


def number_signature(text: str) -> Tuple[int, ...]:
    nums = [int(n) for n in re.findall(r"\b\d+\b", text or "")]
    return tuple(sorted(nums))


def family_id(text: str) -> Optional[str]:
    for fid, pat in TEMPLATE_FAMILIES:
        if pat.search(text or ""):
            return fid
    return None


def token_jaccard(a: str, b: str) -> float:
    sa, sb = set(a.split()), set(b.split())
    if not sa or not sb:
        return 0.0
    return len(sa & sb) / len(sa | sb)


class PaperTemplateTracker:
    """Session tracker: at most one family, one skeleton, one number-set, one table."""

    def __init__(self) -> None:
        self.skeletons: List[str] = []
        self.families: Set[str] = set()
        self.number_sets: Set[Tuple[int, ...]] = set()
        self.tables: Set[str] = set()

    def reset(self) -> None:
        self.skeletons.clear()
        self.families.clear()
        self.number_sets.clear()
        self.tables.clear()

    def check(self, question: CanonicalQuestion) -> Tuple[bool, List[str]]:
        errors: List[str] = []
        text = question.question or ""
        skel = structure_skeleton(text)
        fam = family_id(text)
        nums = number_signature(text)
        tbl = extract_table(text)

        if tbl and tbl in self.tables:
            errors.append(
                "Template uniqueness: identical data table already used in this paper. "
                "Never reuse tables within a paper."
            )

        if skel and skel in self.skeletons:
            errors.append(
                "Template uniqueness: identical reasoning structure already used in this paper. "
                "One template per paper."
            )
        for prev in self.skeletons:
            if skel and prev and token_jaccard(skel, prev) >= 0.62:
                errors.append(
                    "Template uniqueness: stem is a paraphrase of an earlier item "
                    f"(Jaccard {token_jaccard(skel, prev):.2f} ≥ 0.62) — same reasoning structure. "
                    "One template per paper."
                )
                break

        if fam and fam in self.families:
            errors.append(
                f"Template uniqueness: family '{fam}' already used in this paper. "
                "One template per paper."
            )
        # Claim-eval and counterexample search are mutually exclusive reasoning modes.
        claim_pair = {"generic_claim_evaluation", "generic_counterexample_search"}
        if fam in claim_pair and (self.families & claim_pair):
            if fam not in self.families:  # other half already used
                errors.append(
                    "Template uniqueness: claim-evaluation and counterexample-search "
                    "cannot both appear in the same paper."
                )

        if len(nums) >= 3 and nums in self.number_sets:
            errors.append(
                f"Template uniqueness: the same number set {nums} already appears in this paper. "
                "Never reuse the same numbers."
            )

        return len(errors) == 0, errors

    def record(self, question: CanonicalQuestion) -> None:
        text = question.question or ""
        skel = structure_skeleton(text)
        fam = family_id(text)
        nums = number_signature(text)
        tbl = extract_table(text)
        if tbl:
            self.tables.add(tbl)
        if skel:
            self.skeletons.append(skel)
        if fam:
            self.families.add(fam)
        if len(nums) >= 3:
            self.number_sets.add(nums)
