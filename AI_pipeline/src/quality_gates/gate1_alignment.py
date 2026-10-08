import re
from typing import Tuple, List
from src.schemas.question import CanonicalQuestion

class Gate1AlignmentValidator:
    """
    Gate 1: Section Alignment & Knowledge Fairness.
    - Validates that the question tests the target cognitive section:
      THINK, ANALYSE, SOLVE, DECIDE, CREATE.
    - Enforces knowledge-fairness: rejects rote curriculum trivia or external domain facts.
    """

    # Disallowed external rote knowledge triggers (history, chemistry, biology recall, geographical trivia)
    BANNED_ROTE_PATTERNS = [
        re.compile(r'\b(?:capital of|president of|prime minister of|dynasty|battle of|treaty of)\b', re.IGNORECASE),
        re.compile(r'\b(?:atomic number|valency of|chemical formula of|photosynthesis|mitochondria)\b', re.IGNORECASE),
        re.compile(r'\b(?:memorize|textbook chapter|according to ncert|cbse syllabus)\b', re.IGNORECASE),
    ]

    # Section-specific cognitive cues
    SECTION_CUES = {
        "THINK": [
            r"pattern", r"sequence", r"next figure", r"logic", r"deduc", r"spatial", r"rotat",
            r"matrix", r"fold", r"series", r"rule", r"odd", r"relationship", r"invari",
            r"property", r"grid", r"matchstick", r"mirror", r"cube", r"dice", r"die",
            r"arrow", r"triangle", r"symmetry", r"punch", r"hole", r"paint", r"figure",
            r"clockwise", r"unfold", r"square", r"shape", r"remainder", r"divid", r"race",
            r"finish", r"team", r"member", r"machine", r"clock", r"calendar", r"arrang",
            r"outer", r"centre", r"center", r"example", r"encoder", r"input", r"output", r"operation"
        ],
        "ANALYSE": [r"data", r"table", r"evidence", r"argument", r"conclu", r"infer", r"graph", r"compar", r"statement", r"trend", r"premise", r"chart", r"figure", r"metric", r"bar", r"week", r"group", r"percent", r"average", r"travel", r"distance", r"value", r"constraint", r"score", r"rank", r"student", r"frequen", r"distribution", r"item", r"count", r"\|"],
        "SOLVE": [r"calculat", r"optim", r"constrain", r"cost", r"speed", r"time", r"number", r"path", r"allocat", r"maximum", r"minimum", r"equation", r"rate", r"distance", r"value", r"total", r"hour", r"share", r"ratio", r"boat", r"pack", r"area", r"handshake", r"multipl", r"subtract", r"divid", r"result", r"evaluat", r"upstream", r"downstream", r"stage"],
        "DECIDE": [r"plan", r"trade[\s-]off", r"risk", r"priorit", r"strateg", r"choos", r"decid", r"criteri", r"action", r"evaluat", r"scenario", r"claim", r"valid", r"justif", r"assertion", r"fallacy", r"suffic", r"correct", r"argument", r"conclu", r"true", r"false", r"estimate", r"statement", r"counterexample", r"assumption", r"method"],
        "CREATE": [r"construct", r"design", r"arrang", r"counterexample", r"hypothes", r"rule", r"produc", r"configur", r"alternat", r"formulat", r"express", r"satisfy", r"model", r"partition", r"mapping", r"equation", r"sequence", r"grid", r"tile", r"cipher", r"encrypt", r"image", r"order"]
    }

    @classmethod
    def validate(cls, question: CanonicalQuestion) -> Tuple[bool, List[str]]:
        errors = []
        q_text = question.question or ""
        sol_text = question.verification or ""
        combined = f"{q_text} {sol_text}".lower()

        # 1. Section Validity
        sec = question.section
        if sec not in cls.SECTION_CUES:
            errors.append(f"Gate 1 [Alignment]: Invalid cognitive section '{sec}'. Must be one of THINK, ANALYSE, SOLVE, DECIDE, CREATE.")
            return False, errors

        # 2. Knowledge Fairness: Reject external rote trivia
        for pat in cls.BANNED_ROTE_PATTERNS:
            if pat.search(combined):
                errors.append(f"Gate 1 [Fairness]: Question relies on external rote trivia: matched '{pat.pattern}'. Problem must be self-contained.")

        # 3. Section Cognitive Alignment Check
        cues = cls.SECTION_CUES[sec]
        has_cue = any(re.search(cue, combined) for cue in cues)
        # For THINK or CREATE, diagram presence also qualifies as visual spatial reasoning
        if question.diagram_required or question.diagram:
            has_cue = True

        if not has_cue:
            errors.append(f"Gate 1 [Alignment]: Question content lacks core cognitive markers for section '{sec}'. Expected keywords related to {cues[:4]}.")

        # 4. Actual cognitive-section classifier (esp. CREATE / DECIDE / ANALYSE)
        from src.quality_gates.production_classifiers import SectionBehaviorClassifier
        sec_ok, sec_errs = SectionBehaviorClassifier.validate(question)
        if not sec_ok:
            errors.extend(sec_errs)

        return len(errors) == 0, errors
