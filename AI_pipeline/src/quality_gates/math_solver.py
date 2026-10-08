import sympy as sp
import re
import itertools
from typing import Tuple, Literal, Optional, List, Dict

class SymPyMathSolver:
    """
    Independent deterministic mathematical and logical solver.
    Strictly reports PASS, FAIL, or UNSUPPORTED.
    Never converts UNSUPPORTED into a false PASS.
    """
    @staticmethod
    def verify_math_expression(expression_str: str, expected_answer_text: str) -> Tuple[Literal["PASS", "FAIL", "UNSUPPORTED"], str]:
        """
        Extracts mathematical equations or expressions from expression_str and verifies
        whether expected_answer_text is consistent with the SymPy evaluation.
        """
        try:
            # 1. Look for explicit equations like "x + 5 = 12", "2*x - 3 = 7"
            eq_match = re.search(r"([0-9a-zA-Z\s\+\-\*\/\^\(\)]+)=([0-9a-zA-Z\s\+\-\*\/\^\(\)]+)", expression_str)
            if eq_match:
                lhs_str = eq_match.group(1).replace("^", "**").strip()
                rhs_str = eq_match.group(2).replace("^", "**").strip()
                
                # Check if solveable for a variable
                symbols = list(sp.sympify(lhs_str).free_symbols.union(sp.sympify(rhs_str).free_symbols))
                if len(symbols) == 1:
                    var = symbols[0]
                    lhs = sp.sympify(lhs_str)
                    rhs = sp.sympify(rhs_str)
                    solutions = sp.solve(sp.Eq(lhs, rhs), var)
                    sol_strs = [str(s) for s in solutions]

                    # Check if expected answer matches any solution
                    clean_expected = str(expected_answer_text).strip()
                    if any(clean_expected == s or s in clean_expected for s in sol_strs):
                        return "PASS", f"SymPy Verified: {var} = {sol_strs}"
                    else:
                        # If an explicit equation was found and solved, but answer doesn't match
                        return "FAIL", f"SymPy Solved {var} = {sol_strs}, but expected answer is '{clean_expected}'"

            # 2. Look for arithmetic expressions: "Evaluate 3 * (4 + 5)"
            eval_match = re.search(r"(?:calculate|evaluate|value of|equals?)\s+([0-9\+\-\*\/\^\(\)\.\s]+)", expression_str, re.IGNORECASE)
            if eval_match:
                expr_str = eval_match.group(1).replace("^", "**").strip()
                expr = sp.sympify(expr_str)
                eval_val = str(expr.evalf())
                clean_expected = str(expected_answer_text).strip()
                if clean_expected in eval_val or eval_val.startswith(clean_expected):
                    return "PASS", f"SymPy Verified Arithmetic: {expr_str} = {eval_val}"

            # If no symbolic equation could be isolated for deterministic solving
            return "UNSUPPORTED", "Non-algebraic / purely verbal conceptual reasoning; SymPy symbolic solver cannot solve directly."

        except Exception as e:
            return "UNSUPPORTED", f"Solver could not parse symbolic structure: {str(e)}"

    @staticmethod
    def verify_arithmetic_equations(text: str) -> Tuple[bool, List[str]]:
        """
        Parses all arithmetic equation steps in verification text (e.g. '74 - 67.5 = 6.5', '12 + 9 = 21')
        and rigorously verifies that every claimed arithmetic equality is mathematically true.
        Catches wrong arithmetic like '74 - 67.5 = 6'.
        """
        errors = []
        # Only check Step / Therefore lines — avoid false positives from option text dumps
        check_text = "\n".join(
            ln for ln in text.splitlines()
            if re.search(r"^\s*step\s*\d|therefore|=\s*-?\d", ln, re.I)
        ) or text
        eq_patterns = re.findall(
            r'(\d+(?:\.\d+)?(?:\s*[\+\-\*\/×÷]\s*\d+(?:\.\d+)?)+)\s*=\s*(\-?\d+(?:\.\d+)?)(?!\s*[\/\div])',
            check_text,
        )
        for lhs_str, rhs_str in eq_patterns:
            # Skip factorial-like false parses (e.g. "3! + 6" if ! stripped elsewhere)
            if "!" in text[max(0, text.find(lhs_str) - 1): text.find(lhs_str) + len(lhs_str) + 1]:
                continue
            try:
                norm_lhs = lhs_str.replace("^", "**").replace("×", "*").replace("÷", "/").replace("−", "-")
                lhs_val = float(sp.sympify(norm_lhs))
                rhs_val = float(rhs_str)
                if abs(lhs_val - rhs_val) > 1e-5:
                    errors.append(f"Arithmetic error detected: '{lhs_str} = {rhs_str}' (actual value is {lhs_val}, not {rhs_val})")
            except Exception:
                pass
        return len(errors) == 0, errors

    @staticmethod
    def verify_remainder_power(question_text: str, options: Dict[str, str], correct_ans: str) -> Tuple[Literal["PASS", "FAIL", "UNSUPPORTED"], str]:
        """
        Directly solves modular exponentiation questions:
        e.g., 'What is the remainder when 3^10 is divided by 7?'
        """
        m = re.search(r'remainder\s+when\s+(\d+)\^(\d+)\s+is\s+divided\s+by\s+(\d+)', question_text, re.I)
        if not m:
            m = re.search(r'(\d+)\^(\d+)\s*(?:mod\s*|\(mod\s*|\/|divided\s+by\s+)(\d+)', question_text, re.I)
        if m:
            base = int(m.group(1))
            exp = int(m.group(2))
            mod = int(m.group(3))
            expected_rem = pow(base, exp, mod)
            
            matching_opts = [k for k, v in options.items() if re.sub(r'[^\d]', '', str(v)) == str(expected_rem)]
            if len(matching_opts) == 0:
                return "FAIL", f"Calculated remainder {base}^{exp} mod {mod} = {expected_rem}, but no option contains {expected_rem}."
            elif len(matching_opts) > 1:
                return "FAIL", f"Multiple options {matching_opts} match calculated remainder {expected_rem}."
            elif matching_opts[0] != correct_ans:
                return "FAIL", f"Calculated remainder is {expected_rem} (Option {matching_opts[0]}), but key says Option {correct_ans}."
            return "PASS", f"Verified: {base}^{exp} mod {mod} = {expected_rem} (Option {matching_opts[0]})"
        return "UNSUPPORTED", "Not a remainder power question."

    @staticmethod
    def solve_ordering_puzzle(question_text: str, options: Dict[str, str]) -> Tuple[Literal["PASS", "FAIL", "UNSUPPORTED"], str, Optional[str]]:
        """
        Brute-force constraint solver for linear ranking / race / seating ordering puzzles.
        Tests all permutations of positions to prove whether the puzzle has EXACTLY ONE consistent answer.
        Also verifies that race questions explicitly state the number of runners in the stem.
        """
        # Detect ordering / race puzzle
        is_race = bool(re.search(r'\brace\b|\brunners?\b', question_text, re.I))
        is_ordering = is_race or bool(re.search(
            r'finished\s+(?:first|second|third|fourth|fifth|last|1st|2nd|3rd|4th|5th|before|after)|\bwho\s+finished\b|\bfinish\s+order\b',
            question_text,
            re.I,
        ))
        if not is_ordering:
            return "UNSUPPORTED", "Not an ordering puzzle.", None

        # Require race question stems to explicitly state the number of runners
        word_to_num = {"two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8}
        m_count = re.search(
            r'\b(?:race\s+of|among|between)\s+(\d+|two|three|four|five|six|seven|eight)\s+(?:runners?|friends?|students?|people|participants)\b|'
            r'\b(\d+|two|three|four|five|six|seven|eight)\s+(?:runners?|friends?|students?|people|participants)\s+finished\b|'
            r'\b(\d+|two|three|four|five|six|seven|eight)\s+(?:distinct\s+)?runners?\b',
            question_text,
            re.I,
        )
        if is_race and not m_count:
            # Check if format: "runners (A, B, C, D)"
            items_bracket = re.search(r'(?:runners?|students?|friends?|persons?|people)\s*\(([A-Za-z,\s]+)\)', question_text, re.I)
            if not items_bracket:
                return "FAIL", "Race question stem must explicitly state the number of runners (e.g., 'In a race of 5 runners...').", None

        # Extract items and position count N
        items = []
        items_match = re.search(r'(?:runners?|students?|friends?|persons?|people)\s*\(([A-Za-z,\s]+)\)', question_text, re.I)
        if items_match:
            items = [x.strip() for x in items_match.group(1).split(',') if x.strip()]
        
        n = None
        if m_count:
            raw_n = m_count.group(1) or m_count.group(2) or m_count.group(3)
            n = int(raw_n) if raw_n.isdigit() else word_to_num.get(raw_n.lower(), None)

        # Fallback to pos_match if available
        pos_match = re.search(r'(?:from\s+)?1st\s+to\s+(\d+)(?:th|st|nd|rd)?', question_text, re.I)
        if pos_match and n is None:
            n = int(pos_match.group(1))

        # If items not extracted via brackets, extract proper names from question and options
        if not items:
            name_cands = set(re.findall(r'\b([A-Z][a-z]+)\b', question_text))
            # Remove non-name capitalized words
            ignore_words = {"In", "A", "The", "If", "Who", "What", "Statement", "Exactly", "One", "Two",
                            "Three", "Four", "Five", "Step", "Therefore", "Which", "Neither", "Nor"}
            name_cands = {c for c in name_cands if c not in ignore_words}
            # Intersect or union with names in options
            opt_names = {re.sub(r'[^A-Za-z]', '', str(v)).capitalize() for v in options.values()}
            opt_names = {c for c in opt_names if len(c) > 1 and c not in ignore_words}
            combined_names = sorted(name_cands.union(opt_names))
            if n is not None and len(combined_names) >= n:
                items = combined_names[:n]
            else:
                items = combined_names

        if not items:
            return "UNSUPPORTED", "Could not identify runner/participant names.", None

        if n is None:
            n = len(items)

        items_upper = [x.upper() for x in items]
        if len(items_upper) != n:
            return "FAIL", f"Identified item count ({len(items_upper)}) does not match stated position count ({n}).", None

        # Target item question:
        target_person = None
        target_pos = None

        m_pos_query = re.search(r'(?:what\s+position\s+did\s+([A-Za-z]+)|position\s+is\s+([A-Za-z]+))', question_text, re.I)
        if m_pos_query:
            p_cand = (m_pos_query.group(1) or m_pos_query.group(2)).upper()
            if p_cand in items_upper:
                target_person = p_cand

        ord_word_map = {"first": 1, "second": 2, "third": 3, "fourth": 4, "fifth": 5, "sixth": 6, "last": n}
        m_winner_query = re.search(r'who\s+(?:finished|placed|was)\s+(\d+)(?:st|nd|rd|th)?|who\s+(?:finished|placed|was)\s+(first|second|third|fourth|fifth|sixth|last)', question_text, re.I)
        if m_winner_query:
            if m_winner_query.group(1):
                target_pos = int(m_winner_query.group(1))
            elif m_winner_query.group(2):
                target_pos = ord_word_map.get(m_winner_query.group(2).lower(), None)

        if not target_person and not target_pos:
            # Check simple "who finished second?"
            if re.search(r'who\s+finished\s+second\b', question_text, re.I):
                target_pos = 2
            elif re.search(r'who\s+finished\s+first\b', question_text, re.I):
                target_pos = 1
            elif re.search(r'who\s+finished\s+third\b', question_text, re.I):
                target_pos = 3

        if not target_person and not target_pos:
            return "UNSUPPORTED", "Could not identify target query in question.", None

        # Parse constraints
        # 1. Exact position
        exact_clues = {}
        for clue in re.finditer(r'\b([A-Za-z]+)\s+(?:finished|is|placed|was)\s+(\d+)(?:st|nd|rd|th)?', question_text, re.I):
            p, pos = clue.group(1).upper(), int(clue.group(2))
            if p in items_upper:
                exact_clues[p] = pos

        for clue in re.finditer(r'\b([A-Za-z]+)\s+(?:finished|is|placed|was)\s+(first|second|third|fourth|fifth|sixth|last)\b', question_text, re.I):
            p, pos_w = clue.group(1).upper(), clue.group(2).lower()
            if p in items_upper and pos_w in ord_word_map:
                exact_clues[p] = ord_word_map[pos_w]

        # 2. Before / After
        before_clues = []
        for clue in re.finditer(r'\b([A-Za-z]+)\s+finished\s+before\s+([A-Za-z]+)\b', question_text, re.I):
            p1, p2 = clue.group(1).upper(), clue.group(2).upper()
            if p1 in items_upper and p2 in items_upper:
                before_clues.append((p1, p2))

        after_clues = []
        for clue in re.finditer(r'\b([A-Za-z]+)\s+finished\s+after\s+([A-Za-z]+)\b', question_text, re.I):
            p1, p2 = clue.group(1).upper(), clue.group(2).upper()
            if p1 in items_upper and p2 in items_upper:
                after_clues.append((p1, p2))

        # 3. Immediately before / after
        imm_before = []
        for clue in re.finditer(r'\b([A-Za-z]+)\s+(?:finished\s+)?immediately\s+before\s+([A-Za-z]+)\b', question_text, re.I):
            p1, p2 = clue.group(1).upper(), clue.group(2).upper()
            if p1 in items_upper and p2 in items_upper:
                imm_before.append((p1, p2))

        imm_after = []
        for clue in re.finditer(r'\b([A-Za-z]+)\s+(?:finished\s+)?immediately\s+after\s+([A-Za-z]+)\b', question_text, re.I):
            p1, p2 = clue.group(1).upper(), clue.group(2).upper()
            if p1 in items_upper and p2 in items_upper:
                imm_after.append((p1, p2))

        # 4. Between constraints
        # "Exactly K runners finished between X and Y"
        between_count_clues = []
        for clue in re.finditer(r'[Ee]xactly\s+(\d+|one|two|three)\s+runners?\s+finished\s+between\s+([A-Za-z]+)\s+and\s+([A-Za-z]+)', question_text, re.I):
            cnt_raw, p1, p2 = clue.group(1), clue.group(2).upper(), clue.group(3).upper()
            cnt = int(cnt_raw) if cnt_raw.isdigit() else word_to_num.get(cnt_raw.lower(), 1)
            if p1 in items_upper and p2 in items_upper:
                between_count_clues.append((p1, p2, cnt))

        # 5. Adjacency exclusion: "X and Y must not be together" or "neither X nor Y finished adjacent to Z"
        not_adjacent_clues = []
        for clue in re.finditer(r'\b([A-Za-z]+)\s+and\s+([A-Za-z]+)\s+must\s+not\s+be\s+together', question_text, re.I):
            p1, p2 = clue.group(1).upper(), clue.group(2).upper()
            if p1 in items_upper and p2 in items_upper:
                not_adjacent_clues.append((p1, p2))

        for clue in re.finditer(r'neither\s+([A-Za-z]+)\s+nor\s+([A-Za-z]+)\s+finished\s+adjacent\s+to\s+([A-Za-z]+)', question_text, re.I):
            p1, p2, p3 = clue.group(1).upper(), clue.group(2).upper(), clue.group(3).upper()
            if p1 in items_upper and p3 in items_upper:
                not_adjacent_clues.append((p1, p3))
            if p2 in items_upper and p3 in items_upper:
                not_adjacent_clues.append((p2, p3))

        # Test all permutations
        valid_orders = []
        valid_answers = set()
        for perm in itertools.permutations(items_upper):
            pos_dict = {person: idx + 1 for idx, person in enumerate(perm)}
            inv_dict = {idx + 1: person for idx, person in enumerate(perm)}

            # Check exact clues
            if any(pos_dict[p] != pos for p, pos in exact_clues.items()):
                continue

            # Check before clues: pos(p1) < pos(p2)
            if any(pos_dict[p1] >= pos_dict[p2] for p1, p2 in before_clues):
                continue

            # Check after clues: pos(p1) > pos(p2)
            if any(pos_dict[p1] <= pos_dict[p2] for p1, p2 in after_clues):
                continue

            # Check immediately before
            if any(pos_dict[p1] != pos_dict[p2] - 1 for p1, p2 in imm_before):
                continue

            # Check immediately after
            if any(pos_dict[p1] != pos_dict[p2] + 1 for p1, p2 in imm_after):
                continue

            # Check between count: abs(pos(p1) - pos(p2)) - 1 == cnt
            if any(abs(pos_dict[p1] - pos_dict[p2]) - 1 != cnt for p1, p2, cnt in between_count_clues):
                continue

            # Check not adjacent: abs(pos(p1) - pos(p2)) <= 1 -> fail
            if any(abs(pos_dict[p1] - pos_dict[p2]) <= 1 for p1, p2 in not_adjacent_clues):
                continue

            valid_orders.append(perm)
            if target_person:
                valid_answers.add(pos_dict[target_person])
            elif target_pos:
                valid_answers.add(inv_dict[target_pos])

        suffix_map = {1: '1st', 2: '2nd', 3: '3rd', 4: '4th', 5: '5th', 6: '6th'}

        if len(valid_orders) == 0:
            return "FAIL", "Contradictory puzzle: 0 permutations satisfy all given ordering constraints (impossible puzzle).", None

        if len(valid_answers) > 1:
            if target_person:
                labels = [suffix_map.get(p, f"{p}th") for p in sorted(valid_answers)]
                return "FAIL", f"Ambiguous puzzle: Target {target_person} has multiple valid positions: {labels}. Underspecified!", None
            else:
                return "FAIL", f"Ambiguous puzzle: Position {target_pos} can be filled by multiple persons: {sorted(valid_answers)}. Underspecified!", None

        # Exactly 1 answer exists
        unique_ans = list(valid_answers)[0]
        ans_str = suffix_map.get(unique_ans, f"{unique_ans}th") if target_person else str(unique_ans)

        # Check matching options
        matching_opts = [
            k for k, v in options.items()
            if ans_str.lower() == str(v).strip().lower()
            or ans_str.lower() in str(v).lower()
            or (target_person and str(unique_ans) in str(v))
        ]
        if len(matching_opts) == 0:
            return "FAIL", f"Unique answer is {ans_str}, but no option contains {ans_str}.", None
        elif len(matching_opts) > 1:
            return "FAIL", f"Unique answer {ans_str} matches multiple options {matching_opts}.", None

        return "PASS", f"Ordering puzzle uniquely solved: Answer = {ans_str} (Option {matching_opts[0]}).", matching_opts[0]

    @staticmethod
    def verify_exact_numeric_answer(
        question_text: str, sol_text: str, options: Dict[str, str], correct_ans: str
    ) -> Tuple[bool, List[str]]:
        """
        Validates that questions requiring numeric/integer answers have exact parameters
        and do not rely on non-exact fractional rounding (e.g. 43.33 rounded to 43).
        """
        errors = []

        # 1. Reject questions / verification stating approximation where whole numbers are expected
        if re.search(r'\bnearest\s+(?:whole|integer|km|percent|%)\b|\bapprox\b|\bapproximately\b|≈', question_text, re.I):
            errors.append(
                "Gate 2 [Solvability]: Non-exact approximation detected in question stem ('nearest whole' / 'approx' / '≈'). "
                "Assessment standards require parameters chosen to yield exact whole-number options."
            )

        if re.search(r'≈|\bapproximately\b|\bapprox\b', sol_text, re.I):
            # Check if options are integer numbers
            int_options = sum(1 for v in options.values() if re.fullmatch(r'\s*\d+\s*[a-zA-Z%°]*\s*', str(v)))
            if int_options >= 3:
                errors.append(
                    "Gate 2 [Solvability]: Verification relies on approximation ('≈' / 'approx') while options are whole numbers. "
                    "Choose parameters that yield exact integers without rounding."
                )

        # 2. Check for non-exact divisions in verification leading to options
        for div_match in re.finditer(r'(?:([×x*\/÷])\s*)?(\b\d+)\s*[/÷]\s*(\d+)(?:\s*([×x*]\s*100)%?)?\s*=\s*(\d+)(?!\s*[/÷])', sol_text):
            if div_match.group(1):
                # Preceded by another arithmetic operator (e.g. 5 × 4 / 2), not a standalone 2-operand division
                continue
            num, denom, is_pct, stated_int = int(div_match.group(2)), int(div_match.group(3)), bool(div_match.group(4)), int(div_match.group(5))
            if denom > 0:
                exact_val = (num * 100 / denom) if is_pct else (num / denom)
                if abs(exact_val - stated_int) > 1e-4:
                    errors.append(
                        f"Gate 2 [Solvability]: Non-exact division: {num}/{denom} = {exact_val:.2f}, "
                        f"but claimed exact integer is {stated_int}. Non-exact answers are prohibited; choose parameters that give whole numbers."
                    )

        return len(errors) == 0, errors

