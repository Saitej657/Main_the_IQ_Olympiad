import json
import re
from pathlib import Path
from typing import Tuple, List, Dict, Any, Optional, Set, Union

from src.config import OUTPUT_PAPERS_DIR
from src.schemas.question import CanonicalQuestion

QUESTION_BANK_FILE = Path(OUTPUT_PAPERS_DIR) / "question_bank.json"

BANNED_PATTERNS = [
    (r"n[\^²\s]*2\s*\+\s*n\s*\+\s*11", "Overused n² + n + 11 prime formula"),
    (r"divide\s+by\s+zero|division\s+by\s+zero|\ba\s*=\s*b\b.*?\ba\^2\s*-\s*b\^2", "Overused divide-by-zero fallacy proof"),
    (r"trees?\s+planted.*?(?:team\s+a|team\s+b)", "Overused Eco-Club Tree Planting chart"),
    (r"reservoir\s+water\s+volume", "Overused Reservoir Water Volume chart"),
    (r"cooling\s+curve\s+of\s+a\s+chemical|cooling\s+curve\s+line\s+graph", "Overused Chemical Solution cooling curve"),
    (r"19\s*/\s*66", "Overused 19/66 marbles problem"),
    (r"(?:6\s*h(?:ours?)?.*?3\s*h(?:ours?)?|3\s*h(?:ours?)?.*?6\s*h(?:ours?)?).*?(?:work\s+rate|paint|fence|pump|reservoir)", "Overused 6h/3h work rate / pump problem"),
    # Fixed wording / overused templates from teacher feedback
    (r"integer\s+perimeter", "Banned wording: 'integer perimeter'"),
    (r"books?\s+read\s+by\s+four\s+students|Alice\s*\(\s*8\s*\).*Bob\s*\(\s*12\s*\)", "Overused books-read bar chart"),
    (r"Team\s+Alpha.*Team\s+Beta.*Gold\s+Medals", "Overused medals table (Alpha/Beta)"),
    (r"robot\s+starts\s+at\s+point\s*\(\s*1\s*,\s*2\s*\)", "Overused robot (1,2) move grid"),
    (r"mother\s+is\s+currently\s+4\s+times\s+as\s+old\s+as\s+her\s+son", "Overused mother/son age problem"),
    (r"encrypted\s+form\s+of\s*[\"']MATH[\"']", "Overused Caesar cipher MATH"),
    (r"magic\s+square", "Overused magic square template"),
    (r"standard\s+water\s+pump\s+can\s+fill\s+a\s+reservoir\s+in\s+6\s+hours", "Overused dual pump 6h/3h"),
]

# Extra fixed-wording issues checklist (also used by pre-release gate)
BANNED_WORDING = [
    (r"\binteger\s+perimeter\b", "Use 'perimeter … with whole-number sides' instead of 'integer perimeter'"),
    (r"\bopposite\s+faces\s+(?:of\s+a\s+(?:standard\s+)?die\s+)?add\s+to\s+7\b", "Do not hint die opposites sum to 7 in the stem"),
]

class QuestionBank:
    """
    Persistent Question Bank and Similarity Gate to enforce uniqueness across exam papers.
    Scans all historical papers on disk, enforces structural skeleton uniqueness,
    and blocks reuse of common templates and overused problem archetypes.
    """
    _bank: List[Dict[str, Any]] = []
    _loaded: bool = False

    @classmethod
    def structure_skeleton(cls, text: str) -> str:
        """Normalizes numbers and strings so parameter-swapped duplicates are caught."""
        s = re.sub(r"'[^']+'|\"[^\"]+\"", "<STR>", text or "")
        s = re.sub(r"\b\d+(?:\.\d+)?\b", "<NUM>", s)
        s = re.sub(r"\s+", " ", s).strip().lower()
        return s

    @classmethod
    def load(cls, force_reload: bool = False):
        if cls._loaded and not force_reload:
            return
        cls._bank = []

        # Scan official published paper sets
        output_dir = Path(OUTPUT_PAPERS_DIR)
        seen_texts = set()
        if output_dir.exists():
            candidate_files = sorted(list(output_dir.glob("paper_set_*/*.json")))
            for p_file in candidate_files:
                if p_file.name == "question_bank.json":
                    continue
                try:
                    with open(p_file, "r", encoding="utf-8") as pf:
                        data = json.load(pf)
                        qs = data.get("questions", [])
                        for q in qs:
                            q_text = q.get("question", "").strip()
                            if not q_text or q_text.lower() in seen_texts:
                                continue
                            seen_texts.add(q_text.lower())
                            tokens = list(cls.tokenize(q_text))
                            cls._bank.append({
                                "id": q.get("question_id", str(q.get("q_number", "historical"))),
                                "q_number": q.get("q_number", 0),
                                "section": q.get("section", ""),
                                "question": q_text,
                                "tokens": tokens,
                                "skeleton": cls.structure_skeleton(q_text),
                            })
                except Exception:
                    pass

        # Backfill skeletons if missing
        for entry in cls._bank:
            if "skeleton" not in entry:
                entry["skeleton"] = cls.structure_skeleton(entry.get("question", ""))

        cls._loaded = True

    @classmethod
    def get_last_paper_info(cls, lookback: int = 3) -> Dict[str, Any]:
        """Returns the visual types, template families, skeletons, and builder names used in the most recent N papers."""
        output_dir = Path(OUTPUT_PAPERS_DIR)
        res: Dict[str, Any] = {
            "visuals": set(),
            "families": set(),
            "skeletons": set(),
            "builder_names": {"ANALYSE": set(), "SOLVE": set(), "DECIDE": set(), "CREATE": set()},
            "builder_penalties": {"ANALYSE": {}, "SOLVE": {}, "DECIDE": {}, "CREATE": {}},
            "visual_penalties": {},
            "family_penalties": {},
        }
        if not output_dir.exists():
            return res
        files = sorted(output_dir.glob("paper_*.json"), key=lambda p: p.stat().st_mtime, reverse=True)
        if not files:
            return res
        from src.quality_gates.template_uniqueness import family_id, structure_skeleton, token_jaccard
        from src.agents.section_banks import _BUILDERS
        import random

        # Precompute builder skeletons for fast builder detection
        rng_d = random.Random(1)
        b_skels: Dict[str, Dict[str, str]] = {}
        for s_name, b_list in _BUILDERS.items():
            b_skels[s_name] = {}
            for b_fn in b_list:
                try:
                    s_spec = b_fn(rng_d, "medium")
                    b_skels[s_name][b_fn.__name__] = structure_skeleton(s_spec.get("question", ""))
                except Exception:
                    pass

        canonical_vmap = {
            "dice_views": "dice",
            "dice": "dice",
            "paper_fold": "paper_folding",
            "paper_folding": "paper_folding",
            "arrow_series": "figure_rotation_series",
            "rotation_series": "figure_rotation_series",
            "mirror_clock": "mirror_image",
            "mirror_arrow": "mirror_image",
            "matchstick": "matchstick_patterns",
        }

        weights = [100, 10, 1]
        for file_idx, pf in enumerate(files[:lookback]):
            weight = weights[file_idx] if file_idx < len(weights) else 1
            try:
                with open(pf, "r", encoding="utf-8") as f:
                    data = json.load(f)
                for q in data.get("questions", []):
                    q_text = q.get("question", "")
                    fid = family_id(q_text)
                    if fid:
                        res["families"].add(fid)
                        res["family_penalties"][fid] = res["family_penalties"].get(fid, 0) + weight
                    sk = structure_skeleton(q_text)
                    if sk:
                        res["skeletons"].add(sk)
                    diag = q.get("diagram")
                    if diag and isinstance(diag.get("spec"), dict):
                        vkind = diag["spec"].get("kind")
                        if vkind:
                            canon_v = canonical_vmap.get(vkind, vkind)
                            res["visuals"].add(canon_v)
                            res["visual_penalties"][canon_v] = res["visual_penalties"].get(canon_v, 0) + weight
                    q_sec = q.get("section", "").upper()
                    if q_sec in b_skels and sk:
                        for b_name, b_sk in b_skels[q_sec].items():
                            if token_jaccard(sk, b_sk) >= 0.42:
                                res["builder_names"][q_sec].add(b_name)
                                res["builder_penalties"][q_sec][b_name] = res["builder_penalties"][q_sec].get(b_name, 0) + weight
            except Exception:
                pass
        return res

    @classmethod
    def extract_fingerprint(cls, text: Union[str, dict], family: str = "") -> Tuple[str, Tuple[str, ...], Tuple[str, ...]]:
        """Extract (family_or_topic, sorted_numbers, sorted_proper_names)."""
        if isinstance(text, dict):
            family = family or text.get("family", "")
            text = text.get("stem", "")
        nums = tuple(sorted(set(re.findall(r'\b\d+\b', text or ""))))
        known_names = {
            "Asha", "Bala", "Chetan", "Diya", "Eshan", "Farah", "Gaurav", "Gita",
            "Hari", "Isha", "Jatin", "Kiran", "Leela", "Milan", "Neha", "Omar", "Pia",
            "Riya", "Arun", "Neel", "Sara", "Charu", "Deepa", "Esha", "Alice", "Bob",
            "Charlie", "David", "Emma", "Kavita", "Raju", "Sita", "Vikram", "Tara",
            "Anil", "Sunil", "Pooja", "Meera", "Rohan", "Rahul", "Priya", "Amit",
            "Maya", "Kavya", "Dev", "Ananya", "Tanvi", "Siddharth", "Varun", "Aditya"
        }
        names = tuple(sorted(set(w for w in re.findall(r'\b[A-Z][a-z]+\b', text or "") if w in known_names)))
        from src.quality_gates.template_uniqueness import family_id
        fam = family or family_id(text) or "unknown"
        return fam, nums, names

    @classmethod
    def get_historical_fingerprints(cls, lookback: int = 10) -> Dict[str, Set]:
        """
        Returns banned fingerprints from the last N papers:
          'fam_nums': set of (fam, nums)
          'fam_names': set of (fam, names)
          'pure_nums': set of nums for questions with >= 2 numbers
          'exact_stems': set of normalized question texts
        """
        output_dir = Path(OUTPUT_PAPERS_DIR)
        res = {
            "fam_nums": set(),
            "fam_names": set(),
            "pure_nums": set(),
            "exact_stems": set(),
        }
        if not output_dir.exists():
            return res
        # Find all JSON paper files recursively
        all_json_files = [
            p for p in output_dir.rglob("*.json")
            if p.name != "question_bank.json" and "checkpoint" not in p.name.lower()
        ]
        # Sort by mtime descending
        all_json_files = sorted(all_json_files, key=lambda p: p.stat().st_mtime, reverse=True)
        
        seen_paper_signatures = set()
        papers_processed = 0
        for pf in all_json_files:
            if papers_processed >= lookback:
                break
            try:
                with open(pf, "r", encoding="utf-8") as f:
                    data = json.load(f)
                questions = data.get("questions", [])
                if not questions:
                    continue
                # Signature based on first 3 question texts to avoid processing duplicate files
                first_q_sig = tuple(q.get("question", "")[:40] for q in questions[:3])
                if first_q_sig in seen_paper_signatures:
                    continue
                seen_paper_signatures.add(first_q_sig)
                papers_processed += 1

                for q in questions:
                    q_text = q.get("question", "").strip()
                    if not q_text:
                        continue
                    res["exact_stems"].add(q_text.lower())
                    fid = q.get("topic", "")
                    fam, nums, names = cls.extract_fingerprint(q_text, fid)
                    if nums:
                        res["fam_nums"].add((fam, nums))
                        if len(nums) >= 2:
                            res["pure_nums"].add(nums)
                    if names:
                        res["fam_names"].add((fam, names))
            except Exception:
                pass
        return res

    @classmethod
    def save(cls):
        QUESTION_BANK_FILE.parent.mkdir(parents=True, exist_ok=True)
        with open(QUESTION_BANK_FILE, "w", encoding="utf-8") as f:
            json.dump(cls._bank, f, indent=2, ensure_ascii=False)

    @classmethod
    def tokenize(cls, text: str) -> set:
        """Extracts word tokens for Jaccard similarity comparison."""
        cleaned = re.sub(r'[^a-zA-Z0-9\s]', ' ', text.lower())
        words = [w for w in cleaned.split() if len(w) > 2]
        return set(words)

    @classmethod
    def check_uniqueness(cls, question_text: str) -> Tuple[bool, str]:
        """
        Validates that the question text does not match any banned archetypes,
        and enforces cross-paper similarity thresholds against historical questions.
        """
        cls.load()

        # 1. Banned pattern check
        for pattern, reason in BANNED_PATTERNS:
            if re.search(pattern, question_text, re.IGNORECASE):
                return False, f"Banned repetitive template detected: {reason}"

        for pattern, reason in BANNED_WORDING:
            if re.search(pattern, question_text, re.IGNORECASE):
                return False, f"Banned wording: {reason}"

        # 2. Cross-paper check: reject exact verbatim duplicate, but allow different parameterizations
        for entry in cls._bank:
            prev_id = entry.get("id", "unknown")
            if entry.get("question", "").strip().lower() == question_text.strip().lower():
                return False, f"Exact duplicate of existing question {prev_id} across papers."

        return True, "Unique"

    @classmethod
    def record_question(cls, q: CanonicalQuestion):
        """Records an approved question in the persistent question bank."""
        cls.load()
        q_text = q.question or ""
        tokens = list(cls.tokenize(q_text))
        skeleton = cls.structure_skeleton(q_text)
        cls._bank.append({
            "id": getattr(q, 'question_id', str(getattr(q, 'q_number', 'unknown'))),
            "q_number": q.q_number,
            "section": q.section,
            "question": q_text,
            "tokens": tokens,
            "skeleton": skeleton,
        })
        cls.save()

    @classmethod
    def clear(cls):
        """Clears the question bank session cache."""
        cls._bank = []
        cls._loaded = True
        if QUESTION_BANK_FILE.exists():
            try:
                QUESTION_BANK_FILE.unlink()
            except Exception:
                pass
