import hashlib
import re
from typing import Dict, List, Set
from src.schemas.processed_corpus import ProcessedItem

class DuplicateDetector:
    """
    Performs Step 9: Duplicate Detection.
    Computes deterministic SHA-256 fingerprint for question content and options.
    Detects exact duplicates across pages and PDFs without deleting records (preserves provenance).
    Tags duplicate items with is_duplicate=True and duplicate_of_id.
    """

    def __init__(self):
        # Maps content_hash to first item_id seen
        self.seen_hashes: Dict[str, str] = {}

    @staticmethod
    def compute_content_hash(question_text: str, options: Dict[str, str], has_diagram: bool) -> str:
        # Strip all whitespace and punctuation for strict content signature
        norm_text = re.sub(r'[\s\W_]+', '', question_text.lower())
        norm_opts = "".join([f"{k}:{re.sub(r'[\s\W_]+', '', v.lower())}" for k, v in sorted(options.items())])
        payload = f"{norm_text}|{norm_opts}|diag={has_diagram}"
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()

    def check_and_tag_duplicates(self, items: List[ProcessedItem]) -> List[ProcessedItem]:
        """
        Processes a list of ProcessedItems, computing content hashes and tagging duplicates.
        """
        for it in items:
            # Only check questions or meaningful content (skip empty instruction items)
            if not it.question_text and not it.options and not it.has_diagram:
                it.content_hash = "EMPTY_ITEM"
                continue

            h = self.compute_content_hash(it.question_text, it.options, it.has_diagram)
            it.content_hash = h

            if h in self.seen_hashes:
                it.is_duplicate = True
                it.duplicate_of_id = self.seen_hashes[h]
            else:
                self.seen_hashes[h] = it.id
                it.is_duplicate = False
                it.duplicate_of_id = None

        return items
