import os
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from PIL import Image

from src.schemas.processed_corpus import CleanDiagramRef
from src.config import EXTRACTED_ASSETS_DIR, BASE_DIR

class DiagramVerifier:
    """
    Performs Step 7: Diagram / Image Verification & Linking.
    Verifies physical existence of cropped PNG files on disk, resolves relative/absolute paths,
    inspects image dimensions, and flags missing files as REVIEW_REQUIRED.
    """

    def __init__(self):
        # Build an index of all existing diagram files in extracted_assets for fast lookup
        self.file_index: Dict[str, Path] = {}
        for p in Path(EXTRACTED_ASSETS_DIR).glob("pdf*/diagrams/*.png"):
            # Index by full filename e.g. "p1_p1_d45.png" and stem variations
            self.file_index[p.name] = p
            self.file_index[p.stem] = p

    def resolve_and_verify_diagram(
        self,
        pdf_name: str,
        page_number: int,
        raw_diagram_id: str,
        canonical_diagrams_on_page: List[Dict],
    ) -> Tuple[Optional[CleanDiagramRef], List[str]]:
        """
        Locates the physical cropped diagram file, computes dimensions, and produces CleanDiagramRef.
        Returns: (CleanDiagramRef, flagged_issues)
        """
        pdf_stem = Path(pdf_name).stem
        diagrams_dir = Path(EXTRACTED_ASSETS_DIR) / pdf_stem / "diagrams"
        flagged_issues = []

        # Find matching diagram dict from the canonical page
        matching_diag = None
        for cd in canonical_diagrams_on_page:
            d_id = cd.get("diagram_id")
            if d_id == raw_diagram_id or d_id == f"p{page_number}_{raw_diagram_id}":
                matching_diag = cd
                break

        visual_desc = matching_diag.get("visual_description", "") if matching_diag else ""
        diag_type = matching_diag.get("diagram_type", "figure") if matching_diag else "figure"
        bbox = matching_diag.get("bounding_box_norm", []) if matching_diag else []

        # Candidate filenames to search on disk
        candidates = [
            diagrams_dir / f"p{page_number}_{raw_diagram_id}.png",
            diagrams_dir / f"{raw_diagram_id}.png",
            diagrams_dir / f"p{page_number}_p{page_number}_{raw_diagram_id}.png",
            diagrams_dir / f"p{page_number}_{raw_diagram_id.replace(f'p{page_number}_', '')}.png",
        ]
        if matching_diag and matching_diag.get("cropped_image_path"):
            candidates.insert(0, Path(matching_diag["cropped_image_path"]))

        found_path: Optional[Path] = None
        for c in candidates:
            if c.exists():
                found_path = c
                break

        # Fallback search in index if not found in standard paths
        if not found_path:
            clean_id = raw_diagram_id.replace(".png", "")
            if clean_id in self.file_index:
                found_path = self.file_index[clean_id]

        if found_path and found_path.exists():
            try:
                rel_path = str(found_path.relative_to(BASE_DIR)).replace("\\", "/")
            except ValueError:
                rel_path = str(found_path).replace("\\", "/")

            abs_path = str(found_path.resolve())
            file_size = found_path.stat().st_size
            dims = None
            try:
                with Image.open(found_path) as img:
                    dims = [img.width, img.height]
            except Exception as e:
                flagged_issues.append(f"Corrupted image file for diagram {raw_diagram_id}: {e}")

            ref = CleanDiagramRef(
                diagram_id=raw_diagram_id,
                file_path=rel_path,
                absolute_path=abs_path,
                file_exists=True,
                file_size_bytes=file_size,
                image_dimensions=dims,
                bounding_box_norm=bbox,
                diagram_type=diag_type,
                visual_description=visual_desc
            )
            return ref, flagged_issues
        else:
            # File missing on disk!
            flagged_issues.append(f"Missing diagram asset on disk for diagram ID '{raw_diagram_id}' in {pdf_name} page {page_number}")
            ref = CleanDiagramRef(
                diagram_id=raw_diagram_id,
                file_path=f"extracted_assets/{pdf_stem}/diagrams/p{page_number}_{raw_diagram_id}.png",
                absolute_path="",
                file_exists=False,
                file_size_bytes=0,
                image_dimensions=None,
                bounding_box_norm=bbox,
                diagram_type=diag_type,
                visual_description=visual_desc
            )
            return ref, flagged_issues
