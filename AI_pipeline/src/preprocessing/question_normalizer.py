import re
from typing import Dict, Optional, Tuple, List

class QuestionNormalizer:
    """
    Performs Step 5: Question Structure Normalization.
    Normalizes option keys to uppercase 'A', 'B', 'C', 'D' etc.
    Extracts embedded options if missing in dict, without rewriting question content.
    Flags incomplete or ambiguous questions as REVIEW_REQUIRED.
    """

    KEY_MAP = {
        'a': 'A', 'b': 'B', 'c': 'C', 'd': 'D', 'e': 'E',
        '1': 'A', '2': 'B', '3': 'C', '4': 'D', '5': 'E',
        '(a)': 'A', '(b)': 'B', '(c)': 'C', '(d)': 'D',
        '(1)': 'A', '(2)': 'B', '(3)': 'C', '(4)': 'D',
        '(A)': 'A', '(B)': 'B', '(C)': 'C', '(D)': 'D',
        'A.': 'A', 'B.': 'B', 'C.': 'C', 'D.': 'D',
        '1.': 'A', '2.': 'B', '3.': 'C', '4.': 'D',
    }

    EMBEDDED_OPTIONS_REGEX = re.compile(
        r'(?:^|\s)(?:\(?([A-D1-4])[\.\)]\s*)([^\(\n\r]+?)(?=(?:\s\(?[A-D1-4][\.\)]|$))',
        re.MULTILINE
    )

    def normalize_options(
        self,
        options: Optional[Dict[str, str]],
        question_text: str
    ) -> Tuple[Dict[str, str], str, List[str]]:
        """
        Normalizes option dictionary keys to standardized uppercase ('A', 'B', 'C', 'D').
        If options dict is empty, tries to extract embedded options from question_text.
        Returns: (normalized_options, clean_question_text, flagged_issues)
        """
        norm_options: Dict[str, str] = {}
        flagged_issues: List[str] = []
        updated_q_text = question_text.strip()

        # Case 1: Options provided as dict
        if options and isinstance(options, dict):
            for k, v in options.items():
                clean_k = str(k).strip()
                target_key = self.KEY_MAP.get(clean_k, clean_k.upper())
                clean_val = str(v).strip()
                # Strip duplicate leading prefix like "(a) " or "A. " inside the value
                clean_val = re.sub(r'^\(?[A-Da-d1-4][\.\)]\s*', '', clean_val).strip()
                norm_options[target_key] = clean_val

        # Case 2: Options were null/empty, check if embedded in question_text
        elif not options and updated_q_text:
            matches = list(self.EMBEDDED_OPTIONS_REGEX.finditer(updated_q_text))
            if len(matches) in (4, 5):  # Standard 4 or 5 options found
                extracted_dict = {}
                first_opt_pos = len(updated_q_text)
                for m in matches:
                    opt_letter = self.KEY_MAP.get(m.group(1), m.group(1).upper())
                    opt_val = m.group(2).strip()
                    extracted_dict[opt_letter] = opt_val
                    if m.start() < first_opt_pos:
                        first_opt_pos = m.start()

                if len(extracted_dict) >= 4:
                    norm_options = extracted_dict
                    updated_q_text = updated_q_text[:first_opt_pos].strip()

        # Validation checks
        if norm_options:
            if len(norm_options) < 4:
                flagged_issues.append(f"Incomplete option set: only {len(norm_options)} option(s) found ({list(norm_options.keys())})")
            # Verify keys are sequential starting with A
            expected_keys = ['A', 'B', 'C', 'D'][:len(norm_options)]
            actual_keys = sorted(list(norm_options.keys()))
            if actual_keys != expected_keys:
                flagged_issues.append(f"Non-standard option keys: {actual_keys} (expected {expected_keys})")

        return norm_options, updated_q_text, flagged_issues
