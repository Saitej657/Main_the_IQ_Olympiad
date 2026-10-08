import re
from typing import Dict, List, Tuple
from src.schemas.processed_corpus import ProcessedItem

class ClassifierAndEnricher:
    """
    Performs Step 10 (Content Classification) and Step 11 (Topic & Reasoning Metadata Enrichment).
    Deterministic rule-based classification. Never relies on LLM to rewrite or invent context.
    """

    # Keyword dictionaries for topic inference
    MATH_TOPICS = {
        "Geometry & Mensuration": [r"\barea\b", r"\bperimeter\b", r"\bvolume\b", r"\btriangle\b", r"\brectangle\b", r"\bsquare\b", r"\bcircle\b", r"\bradius\b", r"\bangle\b", r"\bcm\b", r"\bmeter\b"],
        "Number System": [r"\blakh\b", r"\bcrore\b", r"\bthousand\b", r"\bprime\b", r"\bcomposite\b", r"\bplace value\b", r"\bdigits?\b", r"\bdivisible\b", r"\beven\b", r"\bodd\b"],
        "Fractions & Decimals": [r"\bfraction\b", r"\bdecimal\b", r"\\frac", r"\bnumerator\b", r"\bdenominator\b"],
        "LCM and HCF": [r"\blcm\b", r"\bhcf\b", r"\bgcd\b", r"\bmultiple\b", r"\bfactor\b"],
        "Percentage & Profit-Loss": [r"%", r"\bpercent\b", r"\bprofit\b", r"\bloss\b", r"\bcost price\b", r"\bselling price\b", r"\bcp\b", r"\bsp\b"],
        "Speed, Distance & Time": [r"\bspeed\b", r"\bdistance\b", r"\bkm/h\b", r"\btrain\b", r"\btime taken\b"],
        "Simple Interest": [r"\binterest\b", r"\bprincipal\b", r"\brate\s*per\s*annum\b", r"\bs\.?i\.?\b"]
    }

    MENTAL_ABILITY_TOPICS = {
        "Odd-Man-Out": [r"\bodd[\s-]man[\s-]out\b", r"\bdifferent from others\b", r"\bone which is different\b"],
        "Figure Series Completion": [r"\bseries\b", r"\bnext figure\b", r"\bcontinues? the series\b"],
        "Pattern Completion": [r"\bcomplete the pattern\b", r"\bpattern\b", r"\bmissing part\b"],
        "Mirror Image": [r"\bmirror\b", r"\breflection\b"],
        "Paper Folding & Cutting": [r"\bfolded\b", r"\bpunched\b", r"\bcut\b", r"\bunfolded\b"],
        "Embedded Figure": [r"\bembedded\b", r"\bhidden\b", r"\bcontains the figure\b"],
        "Analogy": [r"\banalogy\b", r"\brelated in the same way\b", r"\bsimilar relationship\b"]
    }

    LANGUAGE_TOPICS = {
        "Reading Comprehension": [r"\bpassage\b", r"\bread the passage\b", r"\baccording to the passage\b"],
        "Vocabulary & Synonyms": [r"\bsynonym\b", r"\bantonym\b", r"\bopposite in meaning\b", r"\bclosest in meaning\b"]
    }

    def classify_and_enrich(self, item: ProcessedItem) -> ProcessedItem:
        """
        Classifies item content_type and enriches subject, topic, and bloom_taxonomy.
        """
        q_text = item.question_text or ""
        q_lower = q_text.lower()
        has_opts = len(item.options) >= 2
        is_sol_only = not q_text and not has_opts and bool(item.correct_answer or item.solution_explanation)
        is_instruction = ("directions" in q_lower or "instructions" in q_lower) and not has_opts

        # Step 10: Content Type
        if is_instruction:
            item.content_type = "instruction"
        elif is_sol_only:
            item.content_type = "solution_only"
        elif "read the following passage" in q_lower or (len(q_text) > 400 and not has_opts):
            item.content_type = "reading_passage"
        elif has_opts:
            item.content_type = "multiple_choice_question"
        else:
            item.content_type = "descriptive_question"

        # Step 11: Subject Classification
        # Check Mental Ability cues
        has_visual_puzzle = item.has_diagram or "question figures" in q_lower or "answer figures" in q_lower
        has_math_cues = bool(item.math_latex) or any(char in q_text for char in ['=', '+', '×', '÷', '$', '%']) or any(
            re.search(pat, q_lower) for patterns in self.MATH_TOPICS.values() for pat in patterns
        )
        has_passage_cues = any(re.search(pat, q_lower) for patterns in self.LANGUAGE_TOPICS.values() for pat in patterns)

        if has_visual_puzzle and not has_math_cues:
            item.subject = "Mental Ability"
        elif has_math_cues:
            item.subject = "Mathematics"
        elif has_passage_cues or "passage" in q_lower:
            item.subject = "Language / English"
        elif item.has_diagram:
            item.subject = "Mental Ability"
        else:
            item.subject = "General"

        # Topic Enrichment
        item.topic = self._infer_topic(item.subject, q_lower, item.diagrams)

        # Bloom's Taxonomy Classification
        if item.subject == "Mental Ability" or item.has_diagram:
            item.bloom_taxonomy = "Visual_Spatial"
        elif item.subject == "Mathematics":
            if any(term in q_lower for term in ["prove", "why", "determine if", "explain"]):
                item.bloom_taxonomy = "Analytical_Reasoning"
            else:
                item.bloom_taxonomy = "Procedural"
        elif item.subject == "Language / English":
            if "synonym" in q_lower or "antonym" in q_lower or "meaning of" in q_lower:
                item.bloom_taxonomy = "Recall"
            else:
                item.bloom_taxonomy = "Analytical_Reasoning"
        else:
            item.bloom_taxonomy = "Recall"

        return item

    def _infer_topic(self, subject: str, text: str, diagrams: list) -> str:
        if subject == "Mental Ability":
            # Check description of diagrams too
            diag_text = " ".join([d.visual_description.lower() for d in diagrams])
            combined = f"{text} {diag_text}"
            for topic, patterns in self.MENTAL_ABILITY_TOPICS.items():
                if any(re.search(pat, combined) for pat in patterns):
                    return topic
            return "Spatial Reasoning & Mental Ability"

        elif subject == "Mathematics":
            for topic, patterns in self.MATH_TOPICS.items():
                if any(re.search(pat, text) for pat in patterns):
                    return topic
            return "General Mathematics"

        elif subject == "Language / English":
            for topic, patterns in self.LANGUAGE_TOPICS.items():
                if any(re.search(pat, text) for pat in patterns):
                    return topic
            return "Language & Comprehension"

        return "General Knowledge & Assessment"
