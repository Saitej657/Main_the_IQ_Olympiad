import re
from typing import Tuple, List
from src.schemas.question import CanonicalQuestion

class Gate7ClarityValidator:
    """
    Gate 7: Clarity & Ambiguity (The Objective Function & Leakage Gate).
    - Objective Function Check: Catches naked subjective words ('better', 'best', 'ideal', 'preferable')
      unless an explicit objective function (e.g. lowest cost, highest return, shortest time) is defined.
    - Zero Answer Leakage Check: Ensures the prompt does not inadvertently reveal the correct answer.
    - Contradiction Check: Verifies no self-contradictory phrasing.
    - Ambiguity Minimization: Confirms that questions have a single, non-subjective correct answer.
    """

    # Subjective/evaluative terms that require an explicit objective function
    AMBIGUOUS_EVALUATIVE_WORDS = [
        r'\bbetter\b', r'\bbest\b', r'\bideal\b', r'\bpreferable\b', r'\boptimal\b',
        r'\bworst\b', r'\bsuperior\b', r'\binferior\b'
    ]

    # Explicit objective criteria that legalize an evaluative word
    OBJECTIVE_CRITERIA_WORDS = [
        r'\bcost\b', r'\brisk\b', r'\btime\b', r'\bspeed\b', r'\bprofit\b', r'\breturn\b',
        r'\bmargin\b', r'\baccura\w+\b', r'\bprobabilit\w+\b', r'\bdistance\b', r'\befficienc\w+\b',
        r'\blowest\b', r'\bhighest\b', r'\bshortest\b', r'\blongest\b', r'\bmaximum\b',
        r'\bminimum\b', r'\bmost\b', r'\bleast\b', r'\bsafest\b', r'\bfastest\b', r'\bcheapest\b',
        r'\bheaviest\b', r'\blightest\b', r'\blargest\b', r'\bsmallest\b', r'\bgreater\b', r'\bfewer\b'
    ]

    @classmethod
    def validate(cls, question: CanonicalQuestion) -> Tuple[bool, List[str]]:
        errors = []
        q_text = question.question or ""
        q_lower = q_text.lower()
        correct_ans = question.correct_answer
        correct_val = str(question.options.get(correct_ans, "")).strip()

        # 1. Objective Function Check (Anti-Subjectivity)
        # Particularly vital for Part D (DECIDE) and Part E (CREATE)
        for eval_pat in cls.AMBIGUOUS_EVALUATIVE_WORDS:
            if re.search(eval_pat, q_lower):
                # An evaluative word was used; check if an explicit objective criterion is present
                has_objective = any(re.search(crit, q_lower) for crit in cls.OBJECTIVE_CRITERIA_WORDS)
                if not has_objective:
                    word_match = re.search(eval_pat, q_lower).group(0)
                    errors.append(
                        f"Gate 7 [Clarity]: Question uses subjective evaluative word '{word_match}' without defining an explicit objective criterion "
                        f"(e.g., 'lowest cost', 'shortest time', 'highest probability', 'minimum risk'). Decisions must be objectively testable."
                    )
                    break

        # 2. Answer Leakage Check
        # Check if the correct answer value is accidentally stated in the question prompt itself
        clean_correct = correct_val.lower().strip()
        # Only check substantive non-numeric strings with length >= 4
        if len(clean_correct) >= 4 and not clean_correct.isdigit():
            # Check if prompt explicitly gives it away e.g. "Because X is the answer, which..."
            giveaway_patterns = [
                rf'\b(?:the answer is|correctly is|which is|result of)\s+{re.escape(clean_correct)}\b',
                rf'\b(?:known as|namely)\s+{re.escape(clean_correct)}\b',
            ]
            for g_pat in giveaway_patterns:
                if re.search(g_pat, q_lower):
                    errors.append(f"Gate 7 [Clarity]: Accidental answer leakage detected in prompt: '{clean_correct}'.")

        # 3. Contradiction Check
        # e.g., "All ... but none", "increase ... decrease" in same unconditioned statement
        contradictory_phrases = [
            re.compile(r'\ball\s+.*?\s+are\s+.*?\s+but\s+none\s+are\b', re.IGNORECASE),
            re.compile(r'\balways\s+.*?\s+never\b', re.IGNORECASE)
        ]
        for c_pat in contradictory_phrases:
            if c_pat.search(q_text):
                errors.append("Gate 7 [Clarity]: Contradictory phrasing detected in question prompt.")

        # 4. Question Prompt Completeness
        # Question should not end mid-sentence and should pose a clear inquiry
        if not re.search(r'[\?\:\.]\s*[\)\"\']*\s*$', q_text.strip()):
            errors.append("Gate 7 [Clarity]: Question text does not end with a proper punctuation mark ('?', ':', or '.').")

        # 5. Grammar & Article Precision Check (e.g. "A urban" -> "An urban")
        if re.search(r'\b[aA]\s+(?:urban|optimal|odd|even|integer|exponential|algorithm|invariant|operation)\b', q_text):
            errors.append("Gate 7 [Clarity]: Indefinite article mismatch ('A' instead of 'An' before vowel-sound word).")

        # 7. Internal Pipeline Metadata Leakage Check
        metadata_leak_patterns = [
            (r'\btrial\s+\d+\b', "trial ID"),
            (r'\bsimulation\s+\d+\b', "simulation ID"),
            (r'\bassessment\s+case\s+\d+\b', "assessment case ID"),
            (r'\bFor\s+topic\s+[\'"][^\'"]+[\'"]', "internal topic declaration"),
            (r'\bmathematical\s+construction\s+problem\s+\d+\b', "internal construction index"),
        ]
        for m_pat, m_desc in metadata_leak_patterns:
            if re.search(m_pat, q_text, re.IGNORECASE):
                errors.append(f"Gate 7 [Clarity]: Internal pipeline metadata leak detected: '{m_desc}'. Prompt text must contain only clean exam problem statements.")
                break

        # 8. Programmer Syntax Check (e.g. 2*n, 3*x instead of standard mathematical formatting 2n, 3x)
        if re.search(r'\b\d+\s*\*\s*[a-zA-Z]\b', q_text):
            errors.append("Gate 7 [Clarity]: Programmer syntax detected (e.g., '2*n' or '3*x'). Use standard mathematical formatting (e.g., '2n' or '3x').")

        # 9. Underspecification / ambiguity gate
        underspec = [
            (
                re.compile(
                    r"how many ways can .{0,80}?split into two unlabeled teams.{0,120}?"
                    r"choose the count of team-size",
                    re.I | re.S,
                ),
                "CREATE set-partition stem confuses combinatorics with team size — underspecified objective.",
            ),
            (
                re.compile(
                    r"one valid complete colouring|one valid complete coloring",
                    re.I,
                ),
                "Refers to 'one valid colouring' without specifying uniqueness criteria — ambiguous.",
            ),
            (
                re.compile(
                    r"which (?:decision rule|plan|option) is best\?$",
                    re.I | re.M,
                ),
                "Asks for 'best' without numeric criteria in the stem itself.",
            ),
            (
                re.compile(
                    r"who scored highest\?\s*statement 1:.{0,200}?statement 2:",
                    re.I | re.S,
                ),
                # sufficiency stems are OK if options are about sufficiency — skip unless options are names
                None,
            ),
        ]
        for pat, reason in underspec:
            if reason is None:
                continue
            if pat.search(q_text):
                errors.append(f"Gate 7 [Ambiguity]: {reason}")

        # Missing diagram reference when diagram_required
        if question.diagram_required and not re.search(
            r"figure|diagram|chart|table|grid|shown|refer", q_text, re.I
        ):
            errors.append(
                "Gate 7 [Ambiguity]: diagram_required is set but the stem does not refer to a figure/table."
            )

        # 10. Production reliability (painted-cube category, exclusion clarity,
        # claim↔option modality, recursive notation)
        from src.quality_gates.production_reliability import validate_question_reliability

        ok_rel, rel_errs = validate_question_reliability(question)
        if not ok_rel:
            for e in rel_errs:
                errors.append(f"Gate 7 [Reliability]: {e}")

        return len(errors) == 0, errors
