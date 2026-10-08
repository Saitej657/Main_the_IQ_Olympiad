import re
from typing import Tuple, List, Dict, Any
from src.schemas.question import CanonicalQuestion

class Gate4DepthValidator:
    """
    Gate 4: Independent Difficulty & Age-Fairness Verification Gate.
    - Age Fairness: Ensures mathematical machinery is strictly Class-7 accessible.
      Rejects high-school / university concepts (calculus, trigonometry, matrices, quadratic equations, complex numbers)
      and obscure contest jargon (cyclic invariants, modular congruences, recurrence relations).
    - Anti-trivial floor: Rejects 1-step lookups, stated-rule stems, and predicted-'easy' content.
      Olympiad papers use Easy/Medium/Hard with computational definitions.
      Easy is allowed (12/50) but TRIVIAL 1-step readouts are always rejected.
    - Objective Complexity Inspection:
      * Number of reasoning steps in verification
      * Condition count & constraint density in question
      * Calculation burden
      * Reading word complexity & cognitive load
      * Nested reasoning & case analysis
    - Difficulty Calibration:
      Independently predicts actual difficulty: 'easy', 'medium', or 'hard'.
      Rejects predicted-easy content and hard overshoots so the setter can regenerate.
    """

    STEP_MARKERS = [
        r'\bstep\s*\d+\b', r'\bfirst\b', r'\bsecond\b', r'\bthird\b', r'\bfourth\b',
        r'\bthen\b', r'\bnext\b', r'\btherefore\b', r'\bhence\b', r'\bsince\b',
        r'\bbecause\b', r'\bsubstitut\b', r'\bdeduc\b', r'\bobserv\b', r'\bcontrast\b',
        r'\bimplies\b', r'\bleading to\b', r'\bconclude\b', r'\byields\b'
    ]

    CONDITION_MARKERS = [
        r'\bif\b', r'\bwhen\b', r'\bgiven that\b', r'\bsuch that\b', r'\bwhere\b',
        r'\bsatisfying\b', r'\bprovided\b', r'\bsuppose\b', r'\bcondition\b',
        r'\bat least\b', r'\bat most\b', r'\bbetween\b', r'\bneither\b', r'\beach of\b',
        r'\brequires\b', r'\bconstraint\b'
    ]

    NESTED_CASE_MARKERS = [
        r'\bcase\s*\d\b', r'\bcase\s*[a-d]\b', r'\beither\b.*?\bor\b',
        r'\balternatively\b', r'\bpossibility\b', r'\bsub-case\b',
        r'\bassuming\b', r'\bif and only if\b'
    ]

    # Stems that are too shallow for an olympiad paper (1-step / rule-given / pure lookup)
    TRIVIAL_STEM_PATTERNS = [
        (
            re.compile(
                r"the number sequence increases by \d+ each time",
                re.IGNORECASE,
            ),
            "stem states the sequence rule (no discovery required)",
        ),
        (
            re.compile(
                r"which unit recorded (?:a value of )?exactly \d+",
                re.IGNORECASE,
            ),
            "direct chart value lookup with no interpretation",
        ),
        (
            re.compile(
                r"^when \d+ is divided by \d+, what is the remainder\??$",
                re.IGNORECASE | re.DOTALL,
            ),
            "bare single-division remainder with no extra constraint",
        ),
        (
            re.compile(
                r"what time does it show after exactly \d+ hours\??$",
                re.IGNORECASE,
            ),
            "single-step clock addition",
        ),
        (
            re.compile(
                r"how many ways can a 2-member team be formed if .+ must be on the team\??$",
                re.IGNORECASE,
            ),
            "one-restriction team count (total − 1) with no second constraint",
        ),
        (
            re.compile(
                r"finished before .+, .+ finished before .+, and .+ finished before .+\.\s*who finished second",
                re.IGNORECASE | re.DOTALL,
            ),
            "fully specified ranking; who-came-second is a direct readout",
        ),
        (
            re.compile(
                r"in how many (?:different )?orders can \d+ distinct",
                re.IGNORECASE,
            ),
            "bare n! permutation with no extra restriction",
        ),
        (
            re.compile(
                r"statement 1:\s*\d+\s+is an odd number",
                re.IGNORECASE,
            ),
            "literal parity / divisibility of a given integer",
        ),
    ]

    # Concepts and advanced machinery that violate Class 7 accessibility
    BANNED_ADVANCED_MACHINERY = [
        (re.compile(r'\b(?:quadratic\s+equation|discriminant|polynomial\s+of\s+degree)\b', re.IGNORECASE), "Quadratic equations/polynomials"),
        (re.compile(r'\b(?:quadratic\s+inequalit\w*|rational\s+inequalit\w*)\b', re.IGNORECASE), "Rational or quadratic inequalities"),
        (re.compile(r'\b(?:matrix|matrices|determinant|eigenvalue)\b', re.IGNORECASE), "Matrices and determinants"),
        (re.compile(r'\b(?:complex\s+number|imaginary\s+unit|argand)\b', re.IGNORECASE), "Complex numbers"),
        (re.compile(r'\b(?:trigonometr\w+|sin\(|cos\(|tan\(|cot\(|sec\(|csc\()\b', re.IGNORECASE), "Trigonometry"),
        (re.compile(r'\b(?:calculus|derivative|integral|differentiat\w+|limit\s+as)\b', re.IGNORECASE), "Calculus"),
        (re.compile(r'\b(?:logarithm|log\s*\(|ln\s*\(|\blog2\b|\blog10\b)\b', re.IGNORECASE), "Logarithms"),
        (re.compile(r'\b(?:cyclic\s+invariant|monovariant|invariant\s+analysis)\b', re.IGNORECASE), "Cyclic invariants / advanced invariant analysis"),
        (re.compile(r'\b(?:recurrence\s+relation|generating\s+function)\b', re.IGNORECASE), "Recurrence relations / generating functions"),
        (re.compile(r'\b(?:cauchy|am-gm|schwarz)\b', re.IGNORECASE), "Advanced Olympiad inequality machinery"),
        (re.compile(r'\b(?:modular\s+inverse|modulo\s+inverse|inverse\s+modulo|\\pmod\b|\bmodular\s+arithmetic\b|\bcongruence\b)', re.IGNORECASE), "Modular inverse / modular arithmetic / congruences"),
        (re.compile(r'\b(?:volume\b|cylinder\b|sphere\b|cone\b|hemisphere\b|prism\b|pyramid\b|cuboid\s+volume|cubic\s+(?:cm|m|centimeter|meter|unit)\w*|cm[³3\^3]|m[³3\^3])', re.IGNORECASE), "3D volume"),
        (re.compile(r'(?:\bpi\b|\bπ\b|\b3\.14\b|\b22/7\b)', re.IGNORECASE), "π (pi circle formulas)"),
        # Visual figure-series / arrow turns are allowed (mental ability). Block only advanced math rotation.
        (re.compile(r'\b(?:rotation\s+matrix|rotational\s+symmetry\s+of\s+(?:a\s+)?matrix|rotate\s+(?:the\s+)?(?:point|vector|coordinate))\b', re.IGNORECASE), "Advanced mathematical rotations")
    ]

    @classmethod
    def inspect_features(cls, question: CanonicalQuestion) -> Dict[str, Any]:
        """Extracts objective difficulty and cognitive load features."""
        q_text = question.question or ""
        sol_text = question.verification or ""
        sol_lower = sol_text.lower()
        q_lower = q_text.lower()

        # 1. Reasoning Steps: count explicit Step numbers or distinct reasoning transitions
        numbered_steps = set(re.findall(r'\bstep\s*(\d+)\b', sol_lower))
        sentences = [s.strip() for s in re.split(r'[\.\;\n]', sol_text) if len(s.strip()) > 10]
        if numbered_steps:
            step_count = len(numbered_steps)
        else:
            # Count distinct logical deduction transitions (e.g. therefore, hence, so, deduce, yields)
            transitions = [
                s for s in sentences
                if any(re.search(marker, s.lower()) for marker in cls.STEP_MARKERS)
            ]
            # Normal explanations have 1-2 transitions for simple deduction, more for chained logic
            step_count = max(1, min(len(sentences), len(transitions) if transitions else len(sentences)))

        # Count individual step markers for depth check
        step_matches = set()
        for marker in cls.STEP_MARKERS:
            for match in re.finditer(marker, sol_lower):
                step_matches.add(match.group(0))

        # 2. Condition Count
        condition_count = 0
        for marker in cls.CONDITION_MARKERS:
            condition_count += len(re.findall(marker, q_lower))

        # 3. Nested / Branching Reasoning
        nested_matches = []
        for marker in cls.NESTED_CASE_MARKERS:
            nested_matches.extend(re.findall(marker, sol_lower) + re.findall(marker, q_lower))
        has_nested = len(nested_matches) > 0

        # 4. Reading Complexity (word count)
        words = q_text.split()
        word_count = len(words)

        # 5. Calculation Burden
        large_numbers = re.findall(r'\b\d{4,}\b', sol_text)
        awkward_large_nums = [n for n in large_numbers if not n.endswith("00")]
        calc_burden_score = len(awkward_large_nums) + (1 if len(re.findall(r'[\+\-\*\/\=]', sol_text)) > 6 else 0)

        return {
            "step_count": step_count,
            "condition_count": condition_count,
            "has_nested": has_nested,
            "word_count": word_count,
            "calc_burden_score": calc_burden_score,
            "sentences": sentences,
            "step_matches": step_matches
        }

    @classmethod
    def predict_actual_difficulty(cls, features: Dict[str, Any]) -> str:
        """Independently predicts actual difficulty based on cognitive features."""
        steps = features["step_count"]
        conds = features["condition_count"]
        nested = features["has_nested"]
        words = features["word_count"]
        calc = features["calc_burden_score"]

        # Hard criteria: nested case analysis, or 4+ deduction steps with multiple conditions
        if nested or (steps >= 4 and conds >= 2) or (steps >= 3 and conds >= 3):
            return "hard"
        # Medium criteria: 2-3 steps, moderate conditions or calculations
        elif steps >= 2 or conds >= 2 or words >= 55 or calc >= 2:
            return "medium"
        # Easy criteria: 1-2 direct steps, few conditions, low reading burden
        else:
            return "easy"

    @classmethod
    def validate(cls, question: CanonicalQuestion) -> Tuple[bool, List[str]]:
        errors = []
        q_text = question.question or ""
        sol_text = question.verification or ""
        combined = f"{q_text} {sol_text}"
        req_diff = (question.difficulty or "medium").lower()

        # 1. AGE FAIRNESS: Check for banned advanced mathematical machinery
        for pat, label in cls.BANNED_ADVANCED_MACHINERY:
            if pat.search(combined):
                errors.append(
                    f"Gate 4 [Age Fairness]: Question relies on advanced mathematical machinery beyond Class 7 access ('{label}'). "
                    f"Assessment questions must rely on simple mathematics with deeper reasoning, not advanced curriculum."
                )

        # 2. Independent difficulty classifier (content, not author label)
        from src.quality_gates.production_classifiers import IndependentDifficultyClassifier

        predicted_diff, features = IndependentDifficultyClassifier.classify(question)
        steps = features["step_count"]
        conds = features["condition_count"]
        words = features["word_count"]
        nested = features["has_nested"]
        sentences = features["sentences"]
        # Persist for paper-level predicted-mix checks
        question.validation.details = dict(question.validation.details or {})
        question.validation.details["predicted_difficulty"] = predicted_diff
        question.validation.details["difficulty_features"] = {
            k: v for k, v in features.items() if k not in ("sentences", "step_matches")
        }

        # 3. Anti-trivial floor — never ship 1-step readouts (even in Easy slots)
        q_stripped = q_text.strip()
        for pat, reason in cls.TRIVIAL_STEM_PATTERNS:
            if pat.search(q_stripped):
                errors.append(
                    f"Gate 4 [Depth]: Question is too easy / trivial ({reason}). "
                    f"Change the reasoning STRUCTURE (hidden rule, extra constraint, derived quantity) — "
                    f"not just names and numbers."
                )
                break

        if features.get("trivial_readout"):
            errors.append(
                "Gate 4 [Depth]: Independent classifier flags stem as trivial readout / stock family. "
                "Replace the reasoning structure before reuse."
            )

        from src.quality_gates.independent_verifier import IndependentAnswerVerifier
        iv_ok, iv_errs = IndependentAnswerVerifier.validate(question)
        if not iv_ok:
            errors.extend(iv_errs)

        # 4. Computational difficulty vs requested tier
        # During pool generation, label may be provisional; paper assembly sets label = predicted.
        # Enforce: never ship trivial; medium/hard slots must not be predicted easy when label is set.
        if req_diff == "easy":
            if predicted_diff == "hard" and (steps >= 4 or nested):
                errors.append(
                    f"Gate 4 [Difficulty Verification]: Requested 'easy' but predicted '{predicted_diff}' "
                    f"({steps} steps, {conds} conditions, nested={nested}). Scale down while keeping a real reasoning step."
                )
            if len(sol_text.strip()) < 10:
                errors.append("Gate 4 [Depth]: Easy question verification is missing.")
        elif req_diff == "medium":
            if predicted_diff == "easy":
                errors.append(
                    f"Gate 4 [Depth]: Requested 'medium' but predicted '{predicted_diff}' "
                    f"({steps} step(s), {conds} condition(s), {words} words, transform={features.get('transform')}). "
                    f"Medium must combine information or infer something unstated (not a 1-step easy stem)."
                )
            if len(features.get("step_matches") or []) < 1 and len(sentences) < 2:
                errors.append(
                    "Gate 4 [Depth]: Medium question lacks multi-step reasoning."
                )
        elif req_diff == "hard":
            if predicted_diff == "easy":
                errors.append(
                    f"Gate 4 [Difficulty Verification]: Requested 'hard' but predicted '{predicted_diff}'. "
                    f"Hard needs multi-condition / nested / non-obvious strategy (Class-7 math only)."
                )
            if predicted_diff == "medium" and not features.get("hard_cues") and steps < 3 and not nested:
                errors.append(
                    "Gate 4 [Difficulty Verification]: Requested 'hard' but predicted 'medium' without hard cues. "
                    "Add an extra constraint, exclusion, or nested case."
                )
            if len(features.get("step_matches") or []) < 2 and len(sentences) < 3:
                errors.append(
                    "Gate 4 [Depth]: Hard question needs at least 3 reasoning steps or nested cases."
                )
            if steps > 5 or features["calc_burden_score"] >= 3:
                errors.append(
                    f"Gate 4 [Difficulty Verification]: Hard question has excessive computational grind "
                    f"({steps} steps, calc score {features['calc_burden_score']}). "
                    f"Hard must mean simple mathematics + deeper reasoning."
                )

        return len(errors) == 0, errors
