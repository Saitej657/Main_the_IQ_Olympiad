import re
from typing import Tuple, List
from src.schemas.question import CanonicalQuestion
from src.quality_gates.math_solver import SymPyMathSolver

class Gate2SolvabilityValidator:
    """
    Gate 2: Logical & Mathematical Solvability.
    - Proves mathematically and logically that a valid solution exists.
    - Uses SymPy for symbolic math expressions.
    - Validates that the verification contains a demonstrable step-by-step deduction.
    """

    @classmethod
    def validate(cls, question: CanonicalQuestion) -> Tuple[bool, List[str]]:
        errors = []
        q_text = question.question or ""
        sol_text = question.verification or ""
        correct_ans = question.correct_answer
        correct_val = question.options.get(correct_ans, "")

        # 1. Verification presence and length
        if not sol_text or len(sol_text.strip()) < 20:
            errors.append("Gate 2 [Solvability]: Solution verification is missing or too brief (< 20 characters). Must provide step-by-step proof.")
            return False, errors

        # 2. Contradictory premises check in question text
        # e.g., "A > B and B > A", "x > 5 and x < 2"
        contradiction_patterns = [
            re.compile(r'(\b\w+\b)\s*>\s*(\b\w+\b).*\2\s*>\s*\1', re.IGNORECASE),
            re.compile(r'(\b\w+\b)\s*=\s*(\b\w+\b).*\1\s*!=\s*\2', re.IGNORECASE),
        ]
        for c_pat in contradiction_patterns:
            if c_pat.search(q_text):
                errors.append("Gate 2 [Solvability]: Question premises appear mutually contradictory.")

        # 3. Mathematical validation via SymPy if mathematical equations or sequences are detected
        has_equation = bool(re.search(r'[\d\w]+\s*[\+\-\*\/=]\s*[\d\w]+', q_text) and '=' in q_text)
        if has_equation and question.section in ("SOLVE", "ANALYSE", "THINK"):
            status, msg = SymPyMathSolver.verify_math_expression(q_text, correct_val)
            if status == "FAIL":
                errors.append(f"Gate 2 [Solvability]: Symbolic solver check failed: {msg}")

        # Check explicit sequence evaluation (e.g. T(n) = 2n + 1, find T(2))
        seq_match = re.search(r'T\(n\)\s*=\s*([0-9a-zA-Z\+\-\*\/\s\^]+)', q_text)
        term_match = re.search(r'T\((\d+)\)', q_text)
        if seq_match and term_match:
            try:
                import sympy as sp
                expr_raw = seq_match.group(1).replace("^", "**")
                # Handle implicit multiplication like 2n -> 2*n
                expr_clean = re.sub(r'(\d+)\s*([a-zA-Z])', r'\1*\2', expr_raw)
                n_val = int(term_match.group(1))
                n_sym = sp.Symbol('n')
                computed_val = int(sp.sympify(expr_clean).subs(n_sym, n_val))
                
                # Check how many options equal computed_val
                matching_opts = [
                    k for k, v in question.options.items()
                    if re.sub(r'[^\d\-]', '', str(v)) == str(computed_val)
                ]
                if len(matching_opts) == 0:
                    errors.append(
                        f"Gate 2 [Solvability]: Sequence formula T({n_val}) evaluates to {computed_val}, "
                        f"but no option matches {computed_val}. Options are {question.options}."
                    )
                elif len(matching_opts) > 1:
                    errors.append(
                        f"Gate 2 [Solvability]: Multiple options {matching_opts} match evaluated answer {computed_val}."
                    )
                elif matching_opts[0] != correct_ans:
                    errors.append(
                        f"Gate 2 [Solvability]: Evaluated answer {computed_val} matches Option {matching_opts[0]}, "
                        f"but designated correct answer is Option {correct_ans} ({correct_val})."
                    )
            except Exception:
                pass

        # 4. Diagram Uniqueness Check for Chart Questions
        if question.diagram and question.diagram.spec:
            spec_data = question.diagram.spec.get("data", {}) if isinstance(question.diagram.spec.get("data"), dict) else question.diagram.spec
            vals = spec_data.get("values", [])
            cats = spec_data.get("categories", [])
            # If question asks which category has value X
            target_metric_match = re.search(r'(?:value of exactly|recorded a metric value of exactly)\s+(\d+)', q_text)
            if target_metric_match and vals and cats and len(vals) == len(cats):
                t_val = int(target_metric_match.group(1))
                matches = [cats[i] for i, v in enumerate(vals) if v == t_val]
                if len(matches) > 1:
                    errors.append(
                        f"Gate 2 [Solvability]: Multiple departments/categories {matches} share the exact target metric value {t_val}. "
                        f"Question has ambiguous multiple correct answers."
                    )

        # 5. Solution derivation check: Verification text must mention or reference the correct option value or letter
        clean_val = re.sub(r'[\$\s]', '', correct_val).lower()
        clean_sol = re.sub(r'[\$\s]', '', sol_text).lower()
        
        # Check if option letter (e.g. "(B)" or "Option B") or value is mentioned in verification
        letter_mentioned = bool(re.search(rf'\b(?:option\s*)?\(?{correct_ans}\)?\b', sol_text, re.IGNORECASE))
        val_mentioned = bool(clean_val and clean_val in clean_sol)

        if not (letter_mentioned or val_mentioned):
            errors.append(f"Gate 2 [Solvability]: Solution verification does not derive or reference the correct answer '{correct_ans}' ({correct_val}).")

        # 6. Independent arithmetic gate — every claimed equality in verification must be true
        ok_arith, arith_errs = SymPyMathSolver.verify_arithmetic_equations(sol_text)
        if not ok_arith:
            for e in arith_errs:
                errors.append(f"Gate 2 [Solvability]: {e}")

        # 7. Exact parameters / whole-number verification (no non-exact 43.33 shown as 43)
        ok_exact, exact_errs = SymPyMathSolver.verify_exact_numeric_answer(q_text, sol_text, question.options, correct_ans)
        if not ok_exact:
            for e in exact_errs:
                errors.append(e)

        # 8. Ordering / race solver check: exactly one valid order or reject
        ord_status, ord_msg, ord_opt = SymPyMathSolver.solve_ordering_puzzle(q_text, question.options)
        if ord_status == "FAIL":
            errors.append(f"Gate 2 [Solvability]: {ord_msg}")
        elif ord_status == "PASS" and ord_opt and ord_opt != correct_ans:
            errors.append(f"Gate 2 [Solvability]: Ordering solver found answer matching Option {ord_opt}, but designated key is Option {correct_ans}.")

        # 9. Independent template solver (venn / stream / remainder / …) — must agree with key
        from src.quality_gates.independent_verifier import IndependentAnswerVerifier
        iv_ok, iv_errs = IndependentAnswerVerifier.validate(question)
        if not iv_ok:
            # Only surface solver / arithmetic / exactly-one errors here (trivial handled in Gate4)
            for e in iv_errs:
                if any(tag in e for tag in ("Solver", "Arithmetic", "ExactlyOne", "Key/", "Exactness")):
                    errors.append(e.replace("Independent verifier", "Gate 2"))

        return len(errors) == 0, errors
