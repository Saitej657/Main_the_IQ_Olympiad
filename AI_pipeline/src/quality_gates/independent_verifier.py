"""
Independent deterministic verification of options / answer key.

Does NOT trust the author's designated correct_answer as proof.
Rejects:
- designated key that does not uniquely match an independently derived value
- more than one option that satisfies the stem
- known trivial stems
- known-template arithmetic mismatches (venn, stream, grid, remainder, handshake, …)
"""

from __future__ import annotations

import re
from typing import Dict, List, Optional, Tuple

from src.schemas.question import CanonicalQuestion


class IndependentAnswerVerifier:
    TRIVIAL_PATTERNS = [
        (
            re.compile(
                r"finished before .+, .+ finished before .+, and .+ finished before .+\.\s*who finished second",
                re.IGNORECASE | re.DOTALL,
            ),
            "fully specified ranking; asking who came second is a direct readout",
        ),
        (
            re.compile(r"more silver than gold|silver\s*>\s*gold", re.IGNORECASE),
            "direct two-column cell comparison with no derived quantity",
        ),
        (
            re.compile(r"(?:is|whether)\s+\d+\s+is\s+(?:odd|even)", re.IGNORECASE),
            "literal parity / divisibility of a given integer",
        ),
        (
            re.compile(
                r"statement 1:\s*\d+\s+is an odd number\.?\s*statement 2:\s*\d+\s+is divisible by 2",
                re.IGNORECASE | re.DOTALL,
            ),
            "true/false of two elementary facts about a single integer",
        ),
        (
            re.compile(
                r"in how many (?:different )?orders can \d+ distinct .{0,40}be arranged",
                re.IGNORECASE,
            ),
            "bare n! permutation count with no extra restriction",
        ),
        (
            re.compile(r"how many (?:different )?orders can \d+ distinct", re.IGNORECASE),
            "bare permutation count",
        ),
        (
            re.compile(r"which unit recorded (?:a value of )?exactly \d+", re.IGNORECASE),
            "chart value lookup",
        ),
        (
            re.compile(r"^when \d+ is divided by \d+, what is the remainder", re.IGNORECASE | re.DOTALL),
            "bare remainder",
        ),
        (
            re.compile(r"earth is flat", re.IGNORECASE),
            "stock absurd-assumption distractor family",
        ),
        (
            re.compile(r"closest estimate of\s+\d+\s*[÷/]\s*\d+", re.IGNORECASE),
            "stock one-step estimation stem",
        ),
        (
            re.compile(r"finish a project by friday and stay within budget", re.IGNORECASE),
            "stock Friday-budget decision stem",
        ),
        (
            re.compile(r"60 minutes and must complete tasks needing 90", re.IGNORECASE),
            "stock schedule-infeasibility stem",
        ),
    ]

    @classmethod
    def validate(cls, question: CanonicalQuestion) -> Tuple[bool, List[str]]:
        errors: List[str] = []
        q_text = question.question or ""
        options = question.options or {}
        correct = question.correct_answer

        for pat, reason in cls.TRIVIAL_PATTERNS:
            if pat.search(q_text):
                errors.append(
                    f"Independent verifier [Trivial]: {reason}. "
                    f"Change the reasoning structure — not just names/numbers."
                )
                break

        if cls._is_constant_ap_next_term(q_text):
            errors.append(
                "Independent verifier [Trivial]: sequence is a constant-gap AP asking only for the next term. "
                "Use a hidden/growing/interleaved rule instead."
            )

        errors.extend(cls._unique_numeric_option(question))
        errors.extend(cls._solve_known_templates(question))

        if correct not in options:
            errors.append("Independent verifier [Key]: designated correct_answer is not among A–D.")

        return len(errors) == 0, errors

    @staticmethod
    def _is_constant_ap_next_term(text: str) -> bool:
        nums = [int(n) for n in re.findall(r"\b\d+\b", text)]
        if len(nums) < 4:
            return False
        for i in range(len(nums) - 3):
            run = nums[i : i + 5] if i + 5 <= len(nums) else nums[i : i + 4]
            if len(run) < 4:
                continue
            diffs = [run[j + 1] - run[j] for j in range(len(run) - 1)]
            if diffs and all(d == diffs[0] and d != 0 for d in diffs):
                if re.search(r"which rule|find the rule|what rule|rule constructs", text, re.IGNORECASE):
                    return False
                if re.search(r"what is the next term|find the next term|next term in the", text, re.IGNORECASE):
                    return True
        return False

    @staticmethod
    def _lone_number(text: str) -> Optional[str]:
        raw = str(text).strip().replace(",", "").replace("$", "").replace("₹", "").replace("£", "")
        m = re.fullmatch(r"(-?\d+(?:\.\d+)?)\s*[a-zA-Z%°]*", raw)
        return m.group(1) if m else None

    @classmethod
    def _unique_numeric_option(cls, question: CanonicalQuestion) -> List[str]:
        errors: List[str] = []
        options = question.options or {}

        lone_numbers: Dict[str, str] = {}
        for k, v in options.items():
            val = cls._lone_number(v)
            if val is None:
                continue
            if val in lone_numbers:
                errors.append(
                    f"Independent verifier [Options]: Options {lone_numbers[val]} and {k} share the same numeric value {val}."
                )
            else:
                lone_numbers[val] = k

        sol = question.verification or ""
        computed = re.findall(
            r"(?:=\s*|remainder is\s*|difference\s*=\s*|count\s*)(-?\d+(?:\.\d+)?)",
            sol,
            flags=re.IGNORECASE,
        )
        if computed and lone_numbers:
            last = computed[-1]
            matches = [k for k, v in options.items() if cls._lone_number(v) == last]
            if matches and question.correct_answer not in matches:
                errors.append(
                    f"Independent verifier [Key]: verification derives {last}, which matches option(s) {matches}, "
                    f"not designated {question.correct_answer}."
                )
            if len(matches) > 1:
                errors.append(
                    f"Independent verifier [Options]: derived value {last} matches multiple options {matches}."
                )
        return errors

    @classmethod
    def _check_unique_value(
        cls,
        question: CanonicalQuestion,
        expected: float,
        label: str,
        *,
        int_only: bool = True,
    ) -> List[str]:
        """Exactly-one-correct gate for a independently computed numeric answer."""
        errors: List[str] = []
        options = question.options or {}
        exp_str = str(int(expected)) if int_only and float(expected).is_integer() else str(expected)

        matches = []
        for k, v in options.items():
            n = cls._lone_number(v)
            if n is None:
                continue
            try:
                fv = float(n)
            except ValueError:
                continue
            if abs(fv - float(expected)) < 1e-6:
                matches.append(k)

        if not matches:
            errors.append(
                f"Independent verifier [Solver/{label}]: computed {exp_str}, but no option matches."
            )
        elif len(matches) > 1:
            errors.append(
                f"Independent verifier [ExactlyOne/{label}]: computed {exp_str} matches multiple options {matches}."
            )
        elif matches[0] != question.correct_answer:
            errors.append(
                f"Independent verifier [Key/{label}]: computed {exp_str} is Option {matches[0]}, "
                f"but key says {question.correct_answer}."
            )
        return errors

    @classmethod
    def _solve_known_templates(cls, question: CanonicalQuestion) -> List[str]:
        errors: List[str] = []
        q = question.question or ""

        # Venn both: group of N, A do X, B do Y, Z neither → both = A+B-(N-Z)
        m = re.search(
            r"group of\s+(\d+)\s+students?.{0,80}?(\d+)\s+do\s+\w+.{0,40}?(\d+)\s+do\s+\w+.{0,40}?"
            r"(\d+)\s+do neither.{0,40}?how many do both",
            q,
            re.I | re.S,
        )
        if m:
            total, a, b, neither = map(int, m.groups())
            both = a + b - (total - neither)
            errors.extend(cls._check_unique_value(question, both, "venn-both"))

        # Downstream time
        m = re.search(
            r"boat speed in still water is\s+(\d+)\s*km/h.{0,80}?current is\s+(\d+)\s*km/h.{0,80}?"
            r"travel\s+(\d+)\s*km\s+downstream",
            q,
            re.I | re.S,
        )
        if m:
            boat, current, dist = map(int, m.groups())
            speed = boat + current
            if speed <= 0 or dist % speed != 0:
                errors.append(
                    f"Independent verifier [Solver/stream]: distance {dist} is not divisible by "
                    f"downstream speed {speed}; question is underspecified or ill-posed for integer hours."
                )
            else:
                t = dist // speed
                errors.extend(cls._check_unique_value(question, t, "downstream-time"))

        # Grid unshaded
        m = re.search(
            r"(\d+)\s*[×x]\s*(\d+)\s+grid has\s+(\d+)\s+cells shaded.{0,80}?unshaded",
            q,
            re.I | re.S,
        )
        if m:
            r, c, shaded = map(int, m.groups())
            unshaded = r * c - shaded
            errors.extend(cls._check_unique_value(question, unshaded, "grid-unshaded"))

        # Remainder when N divided by D
        m = re.search(
            r"(?:when\s+)?(\d+)\s+is divided by\s+(\d+).{0,40}?remainder",
            q,
            re.I | re.S,
        )
        if m:
            n, d = map(int, m.groups())
            if d <= 0:
                errors.append("Independent verifier [Solver/remainder]: divisor must be positive.")
            else:
                errors.extend(cls._check_unique_value(question, n % d, "remainder"))

        # Handshakes
        m = re.search(
            r"meeting of\s+(\d+)\s+people.{0,120}?how many handshakes",
            q,
            re.I | re.S,
        )
        if m:
            n = int(m.group(1))
            if re.search(r"\b(?:exclude|excluded|leaves|left|absent|among the rest)\b", q, re.I):
                ex_m = re.search(r"if\s+([A-Za-z]+)\s+and\s+([A-Za-z]+)\s+are\s+excluded", q, re.I)
                if ex_m:
                    n -= 2
                    errors.extend(cls._check_unique_value(question, n * (n - 1) // 2, "handshake"))
            else:
                errors.extend(cls._check_unique_value(question, n * (n - 1) // 2, "handshake"))

        # Journey: speed, distance → time (simple)
        m = re.search(
            r"travels\s+(\d+)\s*km at\s+(\d+)\s*km/h.{0,40}?how long",
            q,
            re.I | re.S,
        )
        if m:
            dist, speed = map(int, m.groups())
            if speed > 0 and dist % speed == 0:
                errors.extend(cls._check_unique_value(question, dist // speed, "journey-time"))

        # Combined work: A hours + B hours → together (only if not a switch/staggered rest problem)
        if not re.search(r"\b(?:stop|stops|alone|leaves|rest|finishes the rest|remaining)\b", q, re.I):
            m = re.search(
                r"(?:takes|needs)\s+(\d+)\s+hours?.{0,60}?(?:takes|needs)\s+(\d+)\s+hours?.{0,80}?"
                r"(?:together|combined).{0,40}?how (?:long|many hours)",
                q,
                re.I | re.S,
            )
            if m:
                a, b = map(int, m.groups())
                if {a, b} == {6, 3}:
                    errors.append(
                        "Independent verifier [Solver/combined-rate]: banned 6h/3h work-rate pair."
                    )
                elif a > 0 and b > 0:
                    if (a * b) % (a + b) == 0:
                        errors.extend(cls._check_unique_value(question, (a * b) // (a + b), "combined-rate"))

        # Equation options: exactly one option may be true at the given x
        xm = re.search(r"x\s*=\s*(\d+)|number is (\d+)|equal to (\d+)", q, re.I)
        if xm and any("=" in str(v) for v in (question.options or {}).values()):
            xval = int(xm.group(1) or xm.group(2) or xm.group(3))
            true_opts = []
            for k, v in (question.options or {}).items():
                if cls._equation_true_at(str(v), xval):
                    true_opts.append(k)
            if len(true_opts) > 1:
                errors.append(
                    f"Independent verifier [ExactlyOne/equation]: options {true_opts} are all true at x={xval}."
                )
            elif len(true_opts) == 1 and true_opts[0] != question.correct_answer:
                errors.append(
                    f"Independent verifier [Key/equation]: x={xval} satisfies option {true_opts[0]}, "
                    f"not {question.correct_answer}."
                )

        # Triangle inequality: exactly one option must form a triangle
        if re.search(r"constructed into a triangle", q, re.I):
            valid = []
            for k, v in (question.options or {}).items():
                nums = [int(n) for n in re.findall(r"\d+", str(v))]
                if len(nums) >= 3:
                    a, b, c = nums[0], nums[1], nums[2]
                    if a + b > c and a + c > b and b + c > a:
                        valid.append(k)
            if len(valid) > 1:
                errors.append(
                    f"Independent verifier [ExactlyOne/triangle]: options {valid} all satisfy the triangle inequality."
                )
            elif len(valid) == 1 and valid[0] != question.correct_answer:
                errors.append(
                    f"Independent verifier [Key/triangle]: only option {valid[0]} is a triangle, "
                    f"not {question.correct_answer}."
                )

        # Ordering / race puzzle solver check
        from src.quality_gates.math_solver import SymPyMathSolver

        ord_st, ord_msg, ord_opt = SymPyMathSolver.solve_ordering_puzzle(q, question.options or {})
        if ord_st == "FAIL":
            errors.append(f"Independent verifier [Solver/ordering]: {ord_msg}")
        elif ord_st == "PASS" and ord_opt and ord_opt != question.correct_answer:
            errors.append(
                f"Independent verifier [Key/ordering]: ordering solver found Option {ord_opt}, "
                f"but key says Option {question.correct_answer}."
            )

        # Percentage table: check exact percentage divisibility
        pm = re.search(r"collection of\s+(\d+)\s+items is classified as.*percentage", q, re.I | re.S)
        if pm:
            total_items = int(pm.group(1))
            # Check if options are percentages
            pct_opts = [int(re.sub(r'[^\d]', '', str(v))) for v in (question.options or {}).values() if re.search(r'\d+\s*%', str(v))]
            if pct_opts:
                # In verification, look for new_nonf or nonf count
                sol_nonf = re.search(r'(?:Non-Fiction|percentage)\s*=\s*(\d+)/(\d+)', question.verification or "", re.I)
                if sol_nonf:
                    n_cnt, d_cnt = int(sol_nonf.group(1)), int(sol_nonf.group(2))
                    if (100 * n_cnt) % d_cnt != 0:
                        errors.append(
                            f"Independent verifier [Exactness/percent-table]: non-exact percentage 100*{n_cnt}/{d_cnt} = "
                            f"{100*n_cnt/d_cnt:.2f}%. Parameters must be chosen to give whole numbers."
                        )

        # Average speed: check exact divisibility
        sm = re.search(r"average speed for the whole time including the rest", q, re.I)
        if sm:
            sol_avg = re.search(r'total time\s*=\s*(\d+)\s*h.*Distance\s*=\s*(\d+)\s*km', question.verification or "", re.I | re.S)
            if not sol_avg:
                sol_avg = re.search(r'Distance\s*=\s*(\d+)\s*km.*total time\s*=\s*(\d+)\s*h', question.verification or "", re.I | re.S)
            if sol_avg:
                dist_v, time_v = int(sol_avg.group(1)), int(sol_avg.group(2))
                if dist_v < time_v:
                    dist_v, time_v = time_v, dist_v
                if time_v > 0 and dist_v % time_v != 0:
                    errors.append(
                        f"Independent verifier [Exactness/average-speed]: non-exact average speed {dist_v}/{time_v} = "
                        f"{dist_v/time_v:.2f} km/h. Parameters must be chosen to give whole numbers."
                    )

        # Study slot: exactly one option has required minutes <= slot
        sm_slot = re.search(r"(\d+)-minute study slot", q, re.I)
        if sm_slot:
            slot_limit = int(sm_slot.group(1))
            feasible_opts = []
            for k, v in (question.options or {}).items():
                m_min = re.search(r"\((\d+)\s*minutes?\)", str(v), re.I)
                if m_min:
                    val = int(m_min.group(1))
                    if val <= slot_limit:
                        feasible_opts.append(k)
            if len(feasible_opts) == 0:
                errors.append(f"Independent verifier [ExactlyOne/study-slot]: no option fits within the {slot_limit}-minute constraint.")
            elif len(feasible_opts) > 1:
                errors.append(f"Independent verifier [ExactlyOne/study-slot]: multiple options {feasible_opts} fit within the {slot_limit}-minute constraint.")
            elif feasible_opts[0] != question.correct_answer:
                errors.append(f"Independent verifier [Key/study-slot]: option {feasible_opts[0]} fits constraint, but key is {question.correct_answer}.")

        # Grid shading: 3x3 grid no two share an edge
        if re.search(r"no two shaded cells share an edge", q, re.I):
            correct_opts = []
            for k, v in (question.options or {}).items():
                v_str = str(v).lower()
                if "corner" in v_str and "centre" not in v_str and "block" not in v_str and "row" not in v_str and "edge-centre" not in v_str:
                    correct_opts.append(k)
            if len(correct_opts) != 1:
                errors.append(f"Independent verifier [ExactlyOne/grid-shading]: expected exactly 1 valid non-adjacent option, found {correct_opts}.")
            elif correct_opts[0] != question.correct_answer:
                errors.append(f"Independent verifier [Key/grid-shading]: option {correct_opts[0]} is valid, but key is {question.correct_answer}.")

        # Overlapping supervision intervals: union duration check
        if re.search(r"counting overlapping hours only once", q, re.I):
            m_union = re.search(r"Total distinct hours covered =.*=\s*(\d+)\s*hours", question.verification or "", re.I)
            if m_union:
                union_val = int(m_union.group(1))
                errors.extend(cls._check_unique_value(question, union_val, "supervision-union"))

        # Strategic plan: verify exactly one plan satisfies constraints
        m_plan = re.search(r"must finish within (\d+) days and spend at most \$(\d+)", q, re.I)
        if m_plan:
            p_dead, p_bud = int(m_plan.group(1)), int(m_plan.group(2))
            plan_matches = re.findall(r"(Plan [A-Z]):\s*(\d+)\s*days,\s*\$(\d+)", q)
            if plan_matches:
                is_hard = "finishes at least one day early" in q or "finishes early" in q
                valid_plans = []
                for p_name, p_days, p_cost in plan_matches:
                    d_val, c_val = int(p_days), int(p_cost)
                    if d_val <= p_dead and c_val <= p_bud:
                        if not is_hard or d_val <= p_dead - 1:
                            valid_plans.append((p_name, c_val))
                if valid_plans:
                    min_cost = min(c for _, c in valid_plans)
                    best = [n for n, c in valid_plans if c == min_cost]
                    if len(best) != 1:
                        errors.append(f"Independent verifier [ExactlyOne/plan]: multiple plans tie for best: {best}.")
                    else:
                        matching_keys = [k for k, v in (question.options or {}).items() if str(v).strip() == best[0]]
                        if not matching_keys:
                            errors.append(f"Independent verifier [Solver/plan]: plan {best[0]} not in options.")
                        elif matching_keys[0] != question.correct_answer:
                            errors.append(f"Independent verifier [Key/plan]: plan {best[0]} is Option {matching_keys[0]}, but key says Option {question.correct_answer}.")
                else:
                    errors.append("Independent verifier [ExactlyOne/plan]: no plan satisfies the specified constraints.")

        # Bundle cost: verify lowest total cost matches key and no option is below mathematical minimum
        m_bundle = re.search(r"need at least (\d+) (\w+)\. A pack of (\d+) costs \$(\d+); individual items cost \$(\d+) each", q, re.I)
        if m_bundle:
            b_need, _, b_pack_n, b_pack_cost, b_single = (
                int(m_bundle.group(1)), m_bundle.group(2), int(m_bundle.group(3)),
                int(m_bundle.group(4)), int(m_bundle.group(5))
            )
            b_packs = b_need // b_pack_n
            b_rem = b_need % b_pack_n
            c1 = b_packs * b_pack_cost + b_rem * b_single
            c2 = (b_packs + 1) * b_pack_cost if b_rem else c1 + b_pack_cost
            c3 = b_need * b_single
            b_min = min(c1, c2, c3)
            errors.extend(cls._check_unique_value(question, b_min, "bundle-cost"))
            for k, v in (question.options or {}).items():
                m_cost = re.search(r"\$(\d+)", str(v))
                if m_cost and int(m_cost.group(1)) < b_min:
                    errors.append(f"Independent verifier [Options/bundle-cost]: option {k} (${m_cost.group(1)}) is below mathematical minimum ${b_min}.")

        # Verification arithmetic must be true (catches Q28-type author typos)
        ok, arith_errs = SymPyMathSolver.verify_arithmetic_equations(question.verification or "")
        if not ok:
            for e in arith_errs:
                errors.append(f"Independent verifier [Arithmetic]: {e}")

        # Dual-check: on lines naming the answer quantity, take the RIGHTMOST "= number"
        sol = question.verification or ""
        before_therefore = re.split(r"therefore", sol, flags=re.I)[0]
        final_vals = []
        for line in before_therefore.splitlines():
            if not re.search(
                r"\b(?:total|both|exactly one|time|unshaded|remainder|handshakes?|cost|"
                r"difference|average|mean|tiles? needed|largest|water to add)\b",
                line,
                re.I,
            ):
                continue
            nums = re.findall(r"=\s*(-?\d+(?:\.\d+)?)\s*(?:hours?|km|%|tiles?)?\s*\.?\s*$", line.strip(), re.I)
            if not nums:
                # fallback: rightmost "= number" on the line
                nums = re.findall(r"=\s*(-?\d+(?:\.\d+)?)(?!\s*[\*×/÷\+−\-])", line)
            if nums:
                final_vals.append(nums[-1])
        if final_vals:
            try:
                val = float(final_vals[-1])
                numeric_opts = sum(1 for v in (question.options or {}).values() if cls._lone_number(v))
                if numeric_opts >= 3:
                    errors.extend(cls._check_unique_value(question, val, "verification-final", int_only=False))
            except ValueError:
                pass

        return errors

    @staticmethod
    def _equation_true_at(text: str, xval: int) -> bool:
        if "=" not in text:
            return False
        try:
            import sympy as sp

            lhs, rhs = text.replace("−", "-").replace("×", "*").split("=", 1)
            x = sp.symbols("x")
            return bool(sp.Eq(sp.sympify(lhs), sp.sympify(rhs)).subs(x, xval))
        except Exception:
            return False
