import re
from typing import Dict, List, Optional, Tuple

class SolutionReconciler:
    """
    Performs Step 6: Answer / Solution Reconciliation.
    Correlates questions from question pages with solutions/answer keys from solution pages
    within the same document / section block.
    Flags missing or conflicting answers as REVIEW_REQUIRED without rewriting.
    """

    ANSWER_KEY_MAP = {
        'a': 'A', 'b': 'B', 'c': 'C', 'd': 'D', 'e': 'E',
        '1': 'A', '2': 'B', '3': 'C', '4': 'D', '5': 'E',
        '(a)': 'A', '(b)': 'B', '(c)': 'C', '(d)': 'D',
        '(1)': 'A', '(2)': 'B', '(3)': 'C', '(4)': 'D',
        '(A)': 'A', '(B)': 'B', '(C)': 'C', '(D)': 'D',
    }

    def build_solution_index(self, canonical_pages: List[Dict]) -> Dict[str, Dict]:
        """
        Extracts all solution records from pages classified as 'solutions' or 'mixed'.
        Returns dictionary keyed by normalized item_number.
        """
        sol_index: Dict[str, Dict] = {}
        for page in canonical_pages:
            p_type = page.get("page_type", "")
            if p_type in ("solutions", "mixed"):
                for it in page.get("items", []):
                    item_num = it.get("item_number")
                    has_sol = bool(it.get("correct_answer") or it.get("solution_or_explanation"))
                    if item_num and has_sol:
                        clean_num = str(item_num).strip().lstrip("Q").lstrip("q").strip()
                        # Clean answer key if present
                        ans = it.get("correct_answer")
                        clean_ans = None
                        if ans:
                            ans_str = str(ans).strip().lower()
                            # Match single letter like 'a' or '(a)' or '1'
                            clean_ans = self.ANSWER_KEY_MAP.get(ans_str, ans_str.upper())

                        sol_index[clean_num] = {
                            "source_page": page.get("page_number"),
                            "correct_answer": clean_ans,
                            "solution_explanation": it.get("solution_or_explanation"),
                            "raw_item": it
                        }
        return sol_index

    def reconcile_question(
        self,
        item_number: Optional[str],
        current_answer: Optional[str],
        current_solution: Optional[str],
        solution_index: Dict[str, Dict],
        options: Dict[str, str]
    ) -> Tuple[Optional[str], Optional[str], List[str]]:
        """
        Matches a question with the solution index and reconciles answers/explanations.
        Returns: (reconciled_answer, reconciled_solution, flagged_issues)
        """
        flagged_issues: List[str] = []
        final_answer = current_answer
        final_solution = current_solution

        if final_answer:
            final_answer = self.ANSWER_KEY_MAP.get(final_answer.strip().lower(), final_answer.strip().upper())

        clean_q_num = str(item_number).strip().lstrip("Q").lstrip("q").strip() if item_number else None

        if clean_q_num and clean_q_num in solution_index:
            sol_rec = solution_index[clean_q_num]
            ext_ans = sol_rec.get("correct_answer")
            ext_sol = sol_rec.get("solution_explanation")

            if ext_ans:
                if final_answer and final_answer != ext_ans:
                    flagged_issues.append(
                        f"Answer key conflict for Q{item_number}: question page marked '{final_answer}', but solution page marked '{ext_ans}'"
                    )
                else:
                    final_answer = ext_ans

            if ext_sol and not final_solution:
                final_solution = ext_sol

        # Validation: Verify that correct_answer exists in options if options are present
        if final_answer and options:
            if final_answer not in options:
                flagged_issues.append(
                    f"Answer key '{final_answer}' is not among available options: {list(options.keys())}"
                )

        if not final_answer:
            flagged_issues.append(f"No confirmed answer key available for item {item_number}")

        return final_answer, final_solution, flagged_issues
