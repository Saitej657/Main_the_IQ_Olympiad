"""
Production classifiers used by quality gates and paper-level validation.

- IndependentDifficultyClassifier: predicts easy/medium/hard from content (not labels)
- SectionBehaviorClassifier: checks the stem's cognitive behavior matches the slot
- DistractorSanity: rejects impossible / absurd options
"""

from __future__ import annotations

import re
from typing import Dict, List, Tuple

from src.schemas.question import CanonicalQuestion


class IndependentDifficultyClassifier:
    """
    Predicts easy/medium/hard from the stem — not from author labels or padded Step lines.

    Easy   — 1–2 arithmetic operations, a known one-rule template, or a direct derived total
    Medium — must combine unstated information, invert a value, or apply two constraints
    Hard   — extra switch/exclusion/case, or a strategy that is not the obvious formula
    """

    # Stock templates that remain Easy even if verification is padded with Step 1/2/3.
    ALWAYS_EASY = [
        re.compile(r"square with both diagonals drawn", re.I),
        re.compile(r"how many matchsticks are needed to make", re.I),
        re.compile(r"hidden rule relating the outer numbers to the centre", re.I),
        re.compile(r"what are its final coordinates\?", re.I),
        re.compile(r"average weekly amount", re.I),
        re.compile(r"percentage of all items are non-fiction", re.I),
        re.compile(r"if both work together at constant rates", re.I),
        re.compile(r"who scored highest", re.I),
        re.compile(r"every multiple of \d+ is", re.I),
        re.compile(r"split into two teams of equal size", re.I),
        re.compile(r"plus .+ equals twice the number", re.I),
        re.compile(r"a cipher sends [a-z]{2}", re.I),
        re.compile(r"12-hour clock shows", re.I),
        re.compile(r"next term in the number pattern", re.I),
        re.compile(r"boat speed in still water", re.I),
        re.compile(r"how many handshakes", re.I),
        re.compile(r"always even for every whole number", re.I),
        re.compile(r"exactly two lines of symmetry", re.I),
        re.compile(r"largest possible area", re.I),
        re.compile(r"when does it arrive\?", re.I),
        re.compile(r"what total distance is travelled", re.I),
        re.compile(r"how many more did .+ and .+ achieve combined than", re.I),
        re.compile(r"greatest lead of", re.I),
    ]

    TRIVIAL_READOUT = [
        re.compile(r"closest estimate of\s+\d+\s*[÷/]\s*\d+", re.I),
        re.compile(r"statement 1:\s*\d+\s+is an odd number", re.I | re.S),
        re.compile(r"in how many different orders can \d+ distinct", re.I),
        re.compile(r"how many 1×2 domino tiles are needed to cover an \d+×\d+ board completely", re.I),
        re.compile(r"which object can be constructed to have at least one line of symmetry\?", re.I),
        re.compile(r"a mapping sends \(x,\s*y\) to \(x\+\d+,\s*y.+\. what is the image", re.I),
        re.compile(r"which expression represents \d+ times a number", re.I),
        re.compile(r"silver.*>.*gold|more silver than gold", re.I),
        re.compile(r"divides both sides by \d+ and gets", re.I),
        re.compile(r"every multiple of 5 is even", re.I),
        re.compile(r"60 minutes and must complete tasks needing 90", re.I),
        re.compile(r"finish a project by friday and stay within budget", re.I),
        re.compile(r"earth is flat", re.I),
        re.compile(r"how many cells remain unshaded if one valid complete", re.I),
        re.compile(r"using a letter-shift cipher of \+\d+", re.I),
        re.compile(r"^when \d+ is divided by \d+, what is the remainder", re.I | re.S),
        re.compile(r"recorded a value of exactly \d+", re.I),
    ]

    HARD_STEM = [
        re.compile(r"together for \d+ hours?, then .+ stops", re.I),
        re.compile(r"what single extra move returns", re.I),
        re.compile(r"two (?:weeks|days) are missing", re.I),
        re.compile(r"exactly one of the statements is useless", re.I),
        re.compile(r"if the (?:lowest|smallest) (?:value|score) is excluded", re.I),
        re.compile(r"if the stop is skipped", re.I),
        re.compile(r"then doubled if it is odd", re.I),
        re.compile(r"recategorised as", re.I),
        re.compile(r"A works for .+ then .+ joins", re.I),
        re.compile(r"which extra constraint is needed", re.I),
        re.compile(r"cannot return in one axis-aligned move", re.I),
        re.compile(r"odd positions shift", re.I),
        re.compile(r"and .+ must not be together", re.I),
        re.compile(r"exactly one of the two", re.I),
        re.compile(r"if the rest is skipped", re.I),
        re.compile(r"if the lowest value is excluded", re.I),
        re.compile(r"first add .+ then double", re.I),
        re.compile(r"what value must the start have been", re.I),
        re.compile(r"must also satisfy being a multiple of 4", re.I),
        re.compile(r"refuses to shake", re.I),
        re.compile(r"round trip", re.I),
        re.compile(r"complete round trip take", re.I),
        re.compile(r"undergoes a (?:three|two|four)-step transformation", re.I),
        re.compile(r"what was the original number", re.I),
        re.compile(r"who scored the second-lowest", re.I),
        re.compile(r"constraint 1:.*constraint 2:.*constraint 3:", re.I | re.S),
        re.compile(r"neither .* nor .* finished adjacent", re.I),
        re.compile(r"in a race of 5 runners.*neither", re.I),
        re.compile(r"at least 2 metres longer", re.I),
        re.compile(r"treat the claim as universal and search for a counterexample", re.I),
        re.compile(r"no two shaded cells share an edge, and the centre must stay unshaded", re.I),
        re.compile(r"gaps keep growing and the fifth term must also satisfy", re.I),
        re.compile(r"assumption required besides constant speed", re.I),
        re.compile(r"lowest-cost plan that also finishes at least one day early", re.I),
        re.compile(r"and must also be a multiple of 4", re.I),
        re.compile(r"which extra constraint is needed to explain the logical flaw", re.I),
        re.compile(r"which extra constraint is needed so that the board also satisfies", re.I),
        re.compile(r"under these simultaneous constraints", re.I),
        re.compile(r"satisfies both constraints simultaneously", re.I),
        re.compile(r"satisfies both conditions simultaneously", re.I),
        re.compile(r"invariant for all", re.I),
        re.compile(r"multi-step transformation", re.I),
        re.compile(r"worst-case guarantee", re.I),
    ]

    MEDIUM_STEM = [
        re.compile(r"how many more hours does the upstream trip take", re.I),
        re.compile(r"what is the mean score of the", re.I),
        re.compile(r"what value must", re.I),
        re.compile(r"under this constraint", re.I),
        re.compile(r"which configuration satisfies", re.I),
        re.compile(r"evaluate the validity of", re.I),
        re.compile(r"is the reasoning valid", re.I),
        re.compile(r"can you reach a state", re.I),
        re.compile(r"how much of the job remains", re.I),
        re.compile(r"manhattan distance", re.I),
        re.compile(r"if .+ is excluded", re.I),
        re.compile(r"how many minutes earlier", re.I),
        re.compile(r"how many more fiction than non-fiction", re.I),
        re.compile(r"which of the listed moves, if omitted", re.I),
        re.compile(r"fits both examples", re.I),
        re.compile(r"week \d+ is missing", re.I),
        re.compile(r"remaining after they work together", re.I),
        re.compile(r"undo the last move", re.I),
        re.compile(r"must also satisfy", re.I),
        re.compile(r"weighted mean", re.I),
        re.compile(r"exactly one runner finished between", re.I),
        re.compile(r"leaves remainder .+ when divided", re.I),
        re.compile(r"how many minutes is the whole trip", re.I),
        re.compile(r"must be included and .+ must be excluded", re.I),
        re.compile(r"doubling the previous term and then subtracting", re.I),
        re.compile(r"provided that some students do both", re.I),
        re.compile(r"average speed for the whole time including", re.I),
        re.compile(r"which rounding method is valid", re.I),
        re.compile(r"count full weeks first", re.I),
        re.compile(r"provided that the current assists", re.I),
        re.compile(r"valid counterexample to the claim", re.I),
        re.compile(r"meets both constraints at the lowest cost", re.I),
        re.compile(r"is the method valid under the order-of-operations constraint", re.I),
        re.compile(r"which option is correct about sufficiency", re.I),
        re.compile(r"skip .+ and do the other two", re.I),
        re.compile(r"evaluate whether the universal claim holds", re.I),
        re.compile(r"identify the main flaw in the argument", re.I),
        re.compile(r"assumption required for the formula to apply", re.I),
        re.compile(r"and must also satisfy that the gaps keep growing", re.I),
        re.compile(r"must also satisfy that \(2, 5\) maps to", re.I),
        re.compile(r"must also satisfy that corners are preferred", re.I),
        re.compile(r"must also satisfy even total cells", re.I),
        re.compile(r"must also satisfy being divisible by 2", re.I),
        re.compile(r"a counterexample must also satisfy the premise", re.I),
        re.compile(r"skip .+ and do the other two within", re.I),
        re.compile(r"must also satisfy both constraints simultaneously", re.I),
        re.compile(r"must also satisfy the brackets-first order", re.I),
        re.compile(r"what value must the greatest lead", re.I),
        re.compile(r"what value must the mean score be", re.I),
        re.compile(r"what value must the difference between the highest", re.I),
        re.compile(r"what value must the count be for how many", re.I),
        re.compile(r"what value must the greatest 2-hour increase be", re.I),
        re.compile(r"how many more fiction than non-fiction", re.I),
        re.compile(r"what value must the lowest total cost be", re.I),
        re.compile(r"must also satisfy having neither zero nor four", re.I),
    ]

    @classmethod
    def classify(cls, question: CanonicalQuestion) -> Tuple[str, Dict]:
        from src.quality_gates.gate4_depth import Gate4DepthValidator

        features = Gate4DepthValidator.inspect_features(question)
        q = question.question or ""
        steps = features["step_count"]
        conds = features["condition_count"]
        nested = features["has_nested"]
        words = features["word_count"]

        trivial = any(p.search(q) for p in cls.TRIVIAL_READOUT)
        always_easy = any(p.search(q) for p in cls.ALWAYS_EASY)
        hard_cues = any(p.search(q) for p in cls.HARD_STEM)
        medium_cues = any(p.search(q) for p in cls.MEDIUM_STEM)

        if trivial and not hard_cues:
            predicted = "easy"
        elif hard_cues:
            predicted = "hard"
        elif always_easy and not medium_cues:
            predicted = "easy"
        elif medium_cues:
            predicted = "medium"
        elif nested and steps >= 3 and conds >= 2 and words >= 55:
            predicted = "hard"
        elif steps >= 3 and conds >= 2 and words >= 50:
            predicted = "medium"
        else:
            predicted = "easy"

        return predicted, {
            **features,
            "trivial_readout": trivial,
            "always_easy_family": always_easy,
            "transform": medium_cues or hard_cues,
            "multi_data": q.count("|") >= 6 or bool(question.diagram_required),
            "hard_cues": hard_cues,
            "predicted": predicted,
        }


class SectionBehaviorClassifier:
    """
    Classify cognitive behavior of the stem; reject CREATE that is mere recall / n! / mapping apply.
    """

    CREATE_WEAK = [
        re.compile(r"in how many different orders can \d+ distinct", re.I),
        re.compile(r"how many 1×2 domino tiles are needed to cover an \d+×\d+ board completely with no gaps\?", re.I),
        re.compile(r"a mapping sends \(x,\s*y\) to .+\. what is the image", re.I),
        re.compile(r"which expression represents \d+ times a number", re.I),
        re.compile(r"how many cells remain unshaded if one valid complete", re.I),
        re.compile(r"using a letter-shift cipher of \+\d+ \(A→", re.I),
        re.compile(r"split into two unlabeled teams of equal size.{0,80}?team-size choices", re.I | re.S),
    ]

    DECIDE_WEAK = [
        re.compile(r"statement 1:.*statement 2:.*is an odd number", re.I | re.S),
        re.compile(r"closest estimate of\s+\d+", re.I),
        re.compile(r"divides both sides by \d+ and gets", re.I),
        re.compile(r"every multiple of 5 is even", re.I),
        re.compile(r"60 minutes and must complete tasks needing 90", re.I),
        re.compile(r"finish a project by friday and stay within budget", re.I),
        re.compile(r"earth is flat", re.I),
    ]

    @classmethod
    def validate(cls, question: CanonicalQuestion) -> Tuple[bool, List[str]]:
        errors: List[str] = []
        q = question.question or ""
        sec = (question.section or "").upper()

        if sec == "CREATE":
            if any(p.search(q) for p in cls.CREATE_WEAK):
                errors.append(
                    "Section classifier [CREATE]: Stem is recall/application, not construct-then-choose. "
                    "CREATE must require mentally constructing an object that satisfies constraints, then choosing it."
                )
            has_construct = bool(
                re.search(
                    r"construct|satisfy|design|which (?:object|figure|arrangement|configuration|"
                    r"expression|rule|net|set|path|colouring|coloring|triangle).{0,60}"
                    r"(?:must|can|that|could)|build|invent|choose the (?:only )?option that",
                    q,
                    re.I,
                )
            )
            if not has_construct and not errors:
                if re.search(r"how many|what is the image|what is the cost|what is the remainder", q, re.I):
                    errors.append(
                        "Section classifier [CREATE]: Looks like SOLVE/THINK calculation rather than CREATE construction."
                    )

        if sec == "DECIDE":
            if any(p.search(q) for p in cls.DECIDE_WEAK):
                errors.append(
                    "Section classifier [DECIDE]: Stem is a stock truth-check / estimate, not evaluation of a claim, "
                    "strategy, sufficiency, or method under constraints."
                )

        if sec == "ANALYSE":
            if re.search(r"silver.*>.*gold|recorded a value of exactly", q, re.I):
                errors.append(
                    "Section classifier [ANALYSE]: Direct cell lookup — ANALYSE must require derived interpretation."
                )

        return len(errors) == 0, errors


class DistractorSanityValidator:
    """Reject absurd options: negative counts, remainder ≥ divisor, values outside domain."""

    @classmethod
    def validate(cls, question: CanonicalQuestion) -> Tuple[bool, List[str]]:
        errors: List[str] = []
        q = (question.question or "").lower()
        opts = question.options or {}

        def nums(text: str) -> List[float]:
            return [float(x) for x in re.findall(r"-?\d+(?:\.\d+)?", str(text).replace(",", ""))]

        countish = bool(
            re.search(
                r"how many|how long|how many students|both\?|unshaded|handshakes|hours\?|"
                r"how many (?:people|tiles|cells|ways)",
                q,
            )
        )
        if countish:
            for k, v in opts.items():
                for n in nums(v):
                    if n < 0:
                        errors.append(
                            f"Distractor sanity: Option {k} is negative ({v}) for a counting/duration question."
                        )
                        break

        rem = re.search(r"remainder.+divided by\s+(\d+)|divided by\s+(\d+).+remainder", q, re.I)
        if rem:
            divisor = int(rem.group(1) or rem.group(2))
            for k, v in opts.items():
                ns = nums(v)
                if ns and (ns[0] < 0 or ns[0] >= divisor):
                    errors.append(
                        f"Distractor sanity: Option {k}={v} is not a valid remainder mod {divisor}."
                    )

        grid = re.search(r"(\d+)\s*[×x]\s*(\d+)\s+grid has\s+(\d+)\s+cells shaded", q, re.I)
        if grid:
            total = int(grid.group(1)) * int(grid.group(2))
            for k, v in opts.items():
                ns = nums(v)
                if ns and (ns[0] < 0 or ns[0] > total):
                    errors.append(
                        f"Distractor sanity: Option {k}={v} is impossible for a {total}-cell grid."
                    )

        if "how long does it take" in q or "how long will" in q:
            for k, v in opts.items():
                ns = nums(v)
                if ns and ns[0] <= 0:
                    errors.append(f"Distractor sanity: Option {k} has non-positive time ({v}).")

        return len(errors) == 0, errors
