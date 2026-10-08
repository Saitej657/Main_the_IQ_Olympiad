import hashlib
from typing import Union, List, Dict
from src.schemas.question import CanonicalQuestion

class QuestionFingerprinter:
    @staticmethod
    def generate_fingerprint(text: str, options: Union[List, Dict]) -> str:
        """
        Generates a SHA-256 fingerprint hash based on normalized question text and option texts.
        """
        norm_text = " ".join(text.strip().lower().split())
        if isinstance(options, dict):
            opts_list = [f"{k}:{v.strip().lower()}" for k, v in sorted(options.items())]
        elif isinstance(options, list):
            opts_list = [f"{opt.id}:{opt.text.strip().lower()}" for opt in options]
        else:
            opts_list = []
            
        norm_opts = "|".join(opts_list)
        raw_str = f"{norm_text}||{norm_opts}"
        return hashlib.sha256(raw_str.encode('utf-8')).hexdigest()

    @staticmethod
    def apply_fingerprint(question: CanonicalQuestion) -> CanonicalQuestion:
        question.fingerprint = QuestionFingerprinter.generate_fingerprint(
            question.question, question.options
        )
        return question
