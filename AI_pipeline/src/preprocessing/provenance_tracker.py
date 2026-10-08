from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional
from src.schemas.processed_corpus import ProvenanceInfo

class ProvenanceTracker:
    """
    Performs Step 12: Provenance Validation.
    Enforces that every record contains a complete, auditable link back to its source PDF,
    page number, original canonical JSON file, and diagram assets.
    """

    @staticmethod
    def create_provenance(
        pdf_name: str,
        page_number: int,
        item_number: Optional[str],
        canonical_json_path: Path,
        diagram_image_paths: List[str],
        extracted_at: Optional[str] = None
    ) -> ProvenanceInfo:
        rel_canonical = str(canonical_json_path).replace("\\", "/")
        return ProvenanceInfo(
            source_pdf=pdf_name,
            source_page=page_number,
            original_item_number=item_number,
            canonical_json_ref=f"{rel_canonical}#page_{page_number}",
            diagram_image_refs=diagram_image_paths,
            extracted_at=extracted_at,
            processed_at=datetime.now(timezone.utc).isoformat(),
            pipeline_version="2.0.0"
        )

    @staticmethod
    def generate_global_id(pdf_name: str, page_number: int, item_index: int, item_number: Optional[str]) -> str:
        stem = Path(pdf_name).stem
        if item_number:
            clean_num = str(item_number).strip().replace(" ", "_").replace(".", "_")
            return f"{stem}_p{page_number:02d}_q{clean_num}"
        return f"{stem}_p{page_number:02d}_it{item_index:02d}"
