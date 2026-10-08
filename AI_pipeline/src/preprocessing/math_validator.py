import re
from typing import List, Tuple

class MathValidator:
    """
    Performs Step 4: Deterministic Math/LaTeX validation.
    Strict constraint: NEVER use an LLM to silently rewrite or guess corrections.
    Checks structural balance and valid syntax. Flags anomalies as REVIEW_REQUIRED.
    """

    @staticmethod
    def validate_latex_expression(latex_str: str) -> Tuple[bool, List[str]]:
        """
        Validates bracket balance, delimiter pairing, and standard LaTeX syntax.
        Returns: (is_valid, list_of_errors)
        """
        if not latex_str or not isinstance(latex_str, str):
            return True, []

        errors = []

        # 1. Balanced Curly Braces {}
        # Ignore escaped braces \{ and \}
        cleaned = re.sub(r'\\[\{\}]', '', latex_str)
        brace_count = 0
        for ch in cleaned:
            if ch == '{':
                brace_count += 1
            elif ch == '}':
                brace_count -= 1
            if brace_count < 0:
                errors.append(f"Unmatched closing curly brace '}}' in LaTeX expression: '{latex_str}'")
                break
        if brace_count > 0:
            errors.append(f"Unclosed opening curly brace '{{' in LaTeX expression: '{latex_str}'")

        # 2. Balanced Math Delimiters ($ or $$)
        # Strip currency figures (e.g. $5, $12.50, $3) so they don't false-flag as unclosed LaTeX delimiters
        cleaned_latex = re.sub(r'\$\s*\d+(?:\.\d+)?\b', '', latex_str)
        dollar_matches = re.findall(r'(?<!\\)\$', cleaned_latex)
        if len(dollar_matches) % 2 != 0:
            errors.append(f"Unbalanced dollar '$' math delimiters in: '{latex_str}'")

        # 3. Balanced Parentheses and Square Brackets in math
        p_count = 0
        for ch in re.sub(r'\\[\(\)]', '', latex_str):
            if ch == '(':
                p_count += 1
            elif ch == ')':
                p_count -= 1
            if p_count < 0:
                errors.append(f"Unmatched closing parenthesis ')' in LaTeX: '{latex_str}'")
                break
        if p_count > 0:
            errors.append(f"Unclosed opening parenthesis '(' in LaTeX: '{latex_str}'")

        # 4. Check standard multi-arg commands like \frac without arguments
        if re.search(r'\\frac(?!\s*\{)', latex_str):
            errors.append(f"Malformed \\frac command without arguments in: '{latex_str}'")

        # 5. Check trailing backslash
        if latex_str.endswith('\\') and not latex_str.endswith('\\\\'):
            errors.append(f"Hanging backslash at end of LaTeX string: '{latex_str}'")

        is_valid = (len(errors) == 0)
        return is_valid, errors

    def validate_all(self, math_latex_list: List[str]) -> Tuple[List[str], List[str]]:
        """
        Validates a list of LaTeX strings for a question or page.
        Returns: (clean_list_as_is, flagged_issues)
        """
        if not math_latex_list:
            return [], []

        flagged_issues = []
        clean_list = []

        for expr in math_latex_list:
            stripped = expr.strip()
            if not stripped:
                continue
            clean_list.append(stripped)
            is_valid, errs = self.validate_latex_expression(stripped)
            if not is_valid:
                flagged_issues.extend(errs)

        return clean_list, flagged_issues
