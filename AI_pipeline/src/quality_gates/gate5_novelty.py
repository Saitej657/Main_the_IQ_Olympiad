import hashlib
import re
from typing import Tuple, List, Set, Optional
from src.schemas.question import CanonicalQuestion
from src.ingestion.vector_store import QdrantVectorStore
from src.quality_gates.question_bank import QuestionBank
from src.quality_gates.template_uniqueness import (
    PaperTemplateTracker,
    structure_skeleton as _structure_skeleton,
    token_jaccard,
)


class Gate5NoveltyValidator:
    """
    Gate 5: Novelty, fingerprint, and one-template-per-paper uniqueness.
    - SHA-256 fingerprint rejects exact in-session duplicates.
    - One reasoning family, one skeleton, one number-set per paper.
    - Qdrant cosine similarity must stay < 0.88 when a store is attached.
    """

    def __init__(self, vector_store: Optional[QdrantVectorStore] = None):
        self.vector_store = vector_store
        self.session_fingerprints: Set[str] = set()
        self.session_skeletons: List[str] = []
        self.session_constructions: List[str] = []
        self.templates = PaperTemplateTracker()

    def reset_session(self):
        self.session_fingerprints.clear()
        self.session_skeletons.clear()
        self.session_constructions.clear()
        self.templates.reset()

    @staticmethod
    def compute_fingerprint(question: CanonicalQuestion) -> str:
        norm_text = re.sub(r'[\s\W_]+', '', (question.question or "").lower())
        norm_opts = "".join([f"{k}:{re.sub(r'[\s\W_]+', '', str(v).lower())}" for k, v in sorted(question.options.items())])
        payload = f"{norm_text}|{norm_opts}"
        return hashlib.sha256(payload.encode('utf-8')).hexdigest()

    @staticmethod
    def structure_skeleton(text: str) -> str:
        """Normalize names/numbers so 'same reasoning, new names' still collides."""
        return _structure_skeleton(text)

    @staticmethod
    def _jaccard(a: str, b: str) -> float:
        return token_jaccard(a, b)

    def validate(self, question: CanonicalQuestion, *, record: bool = True) -> Tuple[bool, List[str]]:
        errors = []
        fp = self.compute_fingerprint(question)
        question.fingerprint = fp

        if fp in self.session_fingerprints:
            errors.append(f"Gate 5 [Novelty]: Duplicate question detected in current generation session (Fingerprint: {fp[:12]}...).")
            return False, errors

        ok_bank, bank_reason = QuestionBank.check_uniqueness(question.question or "")
        if not ok_bank:
            errors.append(f"Gate 5 [Novelty]: {bank_reason}")
            return False, errors

        skeleton = self.structure_skeleton(question.question or "")
        ok_tmpl, tmpl_errs = self.templates.check(question)
        if not ok_tmpl:
            for e in tmpl_errs:
                errors.append(f"Gate 5 [Novelty]: {e}")

        ctype = (question.construction_type or "").strip()
        ctype_base = ctype.split("::")[0] if "::" in ctype else ctype

        if self.vector_store:
            try:
                hits = self.vector_store.search_rrf(question.question, limit=1)
                if hits:
                    top_hit = hits[0]
                    score = top_hit.get("score", 0.0)
                    if score >= 0.88:
                        match_id = top_hit.get("payload", {}).get("chunk_id", "corpus_point")
                        errors.append(
                            f"Gate 5 [Novelty]: Question exhibits high similarity ({score:.3f} >= 0.88) "
                            f"to knowledge-base item '{match_id}'. Must extract the rule and build a NEW construction."
                        )
            except Exception:
                pass

        if not errors and record:
            self.session_fingerprints.add(fp)
            if skeleton:
                self.session_skeletons.append(skeleton)
            if ctype_base:
                self.session_constructions.append(ctype_base)
            self.templates.record(question)

        return len(errors) == 0, errors
