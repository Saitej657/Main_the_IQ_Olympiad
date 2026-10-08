"""
Paper slot planner: section × difficulty × topic family × skill × construction.

Production 50Q mix: 13 Easy / 25 Medium / 12 Hard (26% / 50% / 24%).
Slots are chosen BEFORE retrieval so RAG is steered, not reverse-engineered from
a generic "THINK questions" query. Paper validation enforces PREDICTED difficulty
(independent classifier), not author labels alone.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Set, Tuple

# Paper-level quotas (≈25% / 50% / 25%)
PAPER_DIFFICULTY_50 = {"easy": 13, "medium": 25, "hard": 12}

# Per-section (easy, medium, hard) summing to 10 each and 13/25/12 overall
SECTION_DIFFICULTY_50: Dict[str, Tuple[int, int, int]] = {
    "THINK": (3, 5, 2),
    "ANALYSE": (3, 5, 2),
    "SOLVE": (3, 5, 2),
    "DECIDE": (2, 5, 3),
    "CREATE": (2, 5, 3),
}

PAPER_DIFFICULTY_15 = {"easy": 4, "medium": 7, "hard": 4}
SECTION_DIFFICULTY_15: Dict[str, Tuple[int, int, int]] = {
    "THINK": (1, 1, 1),
    "ANALYSE": (1, 2, 0),
    "SOLVE": (1, 1, 1),
    "DECIDE": (1, 1, 1),
    "CREATE": (0, 2, 1),
}

COGNITIVE_SKILLS: Dict[str, List[str]] = {
    "THINK": [
        "Pattern Deduction",
        "Visual Series Transform",
        "Spatial Rotation",
        "Incomplete Ranking",
        "Hidden Number Rule",
        "Two-Constraint Counting",
        "Figure Invariance",
    ],
    "ANALYSE": [
        "Derived Quantity",
        "Multi-row Filter",
        "Rate from Intervals",
        "Set Intersection",
        "Path Aggregation",
        "Conditional Comparison",
    ],
    "SOLVE": [
        "Composed Modelling",
        "Ratio then Remainder",
        "Journey with Break",
        "Mixture Transform",
        "Constraint Optimisation",
    ],
    "DECIDE": [
        "Claim Evaluation",
        "Counterexample Search",
        "Sufficiency Judgement",
        "Method Validity",
        "Best Plan under Constraints",
    ],
    "CREATE": [
        "Construct-then-Choose",
        "Rule Invention",
        "Configuration Design",
        "Mapping under Constraints",
        "Object Satisfying Invariants",
    ],
}

CONSTRUCTION_TYPES: Dict[str, List[str]] = {
    "THINK": [
        "Hidden growing-difference sequence (rule not stated)",
        "Interleaved two-rule sequence",
        "Incomplete ranking with one missing relation",
        "Shape-number with undisclosed operator",
        "Visual series with two simultaneous transforms",
        "Counting with inclusion AND exclusion",
        "Number machine applied twice",
    ],
    "ANALYSE": [
        "Table → derived metric (not a raw cell lookup)",
        "Compare two aggregates, not two cells",
        "Filter rows by a compound condition",
        "Read a chart then compute a gap or mean",
        "Path table: net displacement, not last cell",
    ],
    "SOLVE": [
        "Two-rate composition then a remainder/time leftover",
        "Journey with a stop, then average speed",
        "Mixture then a second transform",
        "Share in a ratio, then a constraint on one share",
        "Perimeter/area under a whole-number side constraint",
    ],
    "DECIDE": [
        "Evaluate a claim; student must find the flaw",
        "Choose a plan that meets TWO constraints",
        "Identify a valid counterexample, not a true/false of a single fact",
        "Judge whether given information is sufficient",
        "Detect an invalid algebraic move",
    ],
    "CREATE": [
        "Choose the object that satisfies two constraints",
        "Select the rule that generates the whole sequence",
        "Construct a mapping image then invert",
        "Count configurations that remain after a constraint (not n!)",
        "Pick an expression matching a stated process, with a distractor process",
    ],
}

TOPIC_FAMILIES: Dict[str, List[str]] = {
    "THINK": [
        "Number sequences and hidden rules",
        "Visual / figure series",
        "Ordering with incomplete clues",
        "Number properties after a transform",
        "Restricted counting",
        "Clock / calendar / number machine",
        "Shape-number puzzles",
    ],
    "ANALYSE": [
        "Bar/table derived comparison",
        "Two-column conditional scan",
        "Path / move aggregation",
        "Venn / set counts",
        "Rate over intervals",
        "Mean / distribution tables",
    ],
    "SOLVE": [
        "Combined work / rates",
        "Journeys with breaks",
        "Money / bundle optimisation",
        "Age / ratio with a future state",
        "Mixtures",
        "Current / still-water",
    ],
    "DECIDE": [
        "Mathematical claims",
        "Strategy comparison",
        "Sufficiency of data",
        "Fallacious generalisation",
        "Best estimate vs exact",
    ],
    "CREATE": [
        "Expressions matching a process",
        "Sequence-rule selection",
        "Set partitions under a constraint",
        "Grid / symmetry constructions",
        "Coordinate maps",
        "Arrangements with a restriction",
    ],
}


@dataclass
class QuestionSlot:
    section: str
    difficulty: str
    topic_family: str
    cognitive_skill: str
    construction_type: str
    topic: str  # prompt-facing topic string


@dataclass
class GenerationMemory:
    """Session exclusions so retrieval and generation cannot keep repeating templates."""

    used_chunk_ids: Set[str] = field(default_factory=set)
    used_concepts: Set[str] = field(default_factory=set)
    used_constructions: Set[str] = field(default_factory=set)
    used_skills: List[str] = field(default_factory=list)
    used_source_pdfs: Set[str] = field(default_factory=set)
    used_skeletons: List[str] = field(default_factory=list)

    def record_from_knowledge(self, knowledge: Dict[str, Any]) -> None:
        for cid in knowledge.get("source_chunk_ids") or []:
            if cid:
                self.used_chunk_ids.add(str(cid))
        for c in knowledge.get("concepts") or []:
            if c:
                self.used_concepts.add(str(c).strip().lower())
        for pdf in knowledge.get("source_pdfs") or []:
            if pdf:
                self.used_source_pdfs.add(str(pdf))

    def record_question(self, skill: str, construction: str, skeleton: str = "") -> None:
        if skill:
            self.used_skills.append(skill)
        if construction:
            self.used_constructions.add(construction)
        if skeleton:
            self.used_skeletons.append(skeleton)


def _quota_list(e: int, m: int, h: int) -> List[str]:
    return ["easy"] * e + ["medium"] * m + ["hard"] * h


def build_paper_slots(total_questions: int = 50, seed: Optional[int] = None) -> List[QuestionSlot]:
    rng = random.Random(seed)
    if total_questions == 15:
        table = SECTION_DIFFICULTY_15
    else:
        table = SECTION_DIFFICULTY_50

    slots: List[QuestionSlot] = []
    for section, (e, m, h) in table.items():
        diffs = _quota_list(e, m, h)
        rng.shuffle(diffs)
        skills = COGNITIVE_SKILLS[section][:]
        constructions = CONSTRUCTION_TYPES[section][:]
        families = TOPIC_FAMILIES[section][:]
        rng.shuffle(skills)
        rng.shuffle(constructions)
        rng.shuffle(families)
        for i, diff in enumerate(diffs):
            skill = skills[i % len(skills)]
            construction = constructions[i % len(constructions)]
            family = families[i % len(families)]
            topic = f"{family} | skill={skill} | construction={construction}"
            slots.append(
                QuestionSlot(
                    section=section,
                    difficulty=diff,
                    topic_family=family,
                    cognitive_skill=skill,
                    construction_type=construction,
                    topic=topic,
                )
            )
    return slots


def slots_by_section(slots: List[QuestionSlot]) -> Dict[str, List[QuestionSlot]]:
    out: Dict[str, List[QuestionSlot]] = {}
    for s in slots:
        out.setdefault(s.section, []).append(s)
    return out
