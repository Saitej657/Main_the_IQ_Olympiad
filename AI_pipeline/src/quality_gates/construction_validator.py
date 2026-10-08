from typing import Tuple, List
from src.schemas.question import CanonicalQuestion

class ConstructionValidator:
    """
    Deterministic gate: Verifies that declared section matches approved construction patterns
    and that specific section requirements are respected.
    """
    SECTION_CONSTRUCTIONS = {
        "THINK": {
            "patterns": ["pattern", "deduction", "invariant", "number structure", "parity", "geometric relationship", "symmetry"],
            "description": "Requires reasoning about patterns, relationships, number structures, geometry, or invariants."
        },
        "ANALYSE": {
            "patterns": ["table", "graph", "chart", "diagram", "dataset", "comparison", "multi-condition", "data interpretation"],
            "description": "Requires interpretation and analysis of supplied data, tables, figures, or conditions."
        },
        "SOLVE": {
            "patterns": ["rate", "time", "work", "money", "measurement", "geometry application", "optimization", "resource allocation", "constraints"],
            "description": "Requires applied mathematical problem solving and multi-step modelling."
        },
        "DECIDE": {
            "patterns": ["claim", "evaluation", "strategy", "sufficiency", "reasoning error", "best justified conclusion", "validity", "counterexample"],
            "description": "Requires evaluation of a claim, argument, solution strategy, or data sufficiency."
        },
        "CREATE": {
            "patterns": ["construct", "identify valid object", "equation configuration", "arrangement", "set construction", "mathematical object", "expression"],
            "description": "Requires construct-then-choose reasoning from options A-D satisfying constraints."
        }
    }

    @classmethod
    def validate(cls, question: CanonicalQuestion) -> Tuple[bool, List[str]]:
        errors = []
        section = question.section.upper()

        if section not in cls.SECTION_CONSTRUCTIONS:
            errors.append(f"Invalid section '{section}'. Must be one of: {list(cls.SECTION_CONSTRUCTIONS.keys())}")
            return False, errors

        # ANALYSE specific check: must provide structured data/conditions/table or diagram
        if section == "ANALYSE":
            has_table_or_data = any(keyword in question.question.lower() for keyword in [
                "table", "data", "following values", "given below", "graph", "chart", "distribution", "conditions:", "figure", "diagram"
            ])
            if not has_table_or_data and not question.diagram_required:
                errors.append(
                    "ANALYSE section violation: Question must supply explicit data, conditions, table, dataset, or diagram to interpret."
                )

        # DECIDE specific check: must ask student to evaluate or judge
        if section == "DECIDE":
            has_decision_verb = any(verb in question.question.lower() for verb in [
                "claim", "statement", "correctly concludes", "valid", "error", "sufficient",
                "which student is correct", "true or false", "evaluate", "justified", "conclusion",
                "which reasoning", "best strategy", "which assertion"
            ])
            if not has_decision_verb:
                errors.append(
                    "DECIDE section violation: Question must explicitly ask the student to evaluate a claim, argument, error, or sufficiency."
                )

        # CREATE specific check: must use construct-then-choose
        if section == "CREATE":
            has_create_keyword = any(kw in question.question.lower() for kw in [
                "which of the following", "satisfies", "represents", "construct", "expression",
                "equation", "arrangement", "configuration", "pair of values", "function"
            ])
            if not has_create_keyword:
                errors.append(
                    "CREATE section violation: Question must require constructing an object or expression satisfying constraints."
                )

        return len(errors) == 0, errors
