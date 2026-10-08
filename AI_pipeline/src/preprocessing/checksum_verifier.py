import hashlib
import os
from pathlib import Path
from typing import Dict, List, Tuple
from datetime import datetime, timezone

from src.schemas.processed_corpus import ChecksumRecord, ChecksumsManifest
from src.config import EXTRACTED_ASSETS_DIR

class ChecksumVerifier:
    """
    Computes and verifies SHA-256 checksums to strictly guarantee that canonical JSONs
    and diagram image assets are never modified or overwritten during preprocessing.
    """

    @staticmethod
    def compute_sha256(file_path: Path) -> str:
        hasher = hashlib.sha256()
        with open(file_path, "rb") as f:
            while chunk := f.read(65536):
                hasher.update(chunk)
        return hasher.hexdigest()

    def snapshot_canonical_assets(self) -> Dict[str, str]:
        """
        Snapshots SHA-256 for all 7 canonical JSON files and all diagram images.
        """
        checksums = {}
        # 1. Canonical JSONs
        for i in range(1, 8):
            json_path = Path(EXTRACTED_ASSETS_DIR) / f"pdf{i}" / f"canonical_pdf{i}.json"
            if json_path.exists():
                checksums[str(json_path.resolve())] = self.compute_sha256(json_path)

        # 2. Diagram images
        for diag_path in Path(EXTRACTED_ASSETS_DIR).glob("pdf*/diagrams/*.png"):
            checksums[str(diag_path.resolve())] = self.compute_sha256(diag_path)

        return checksums

    def verify_immutability(
        self,
        pre_checksums: Dict[str, str]
    ) -> Tuple[bool, ChecksumsManifest]:
        """
        Re-computes post-processing SHA-256 checksums and asserts exact match.
        """
        canonical_records: List[ChecksumRecord] = []
        diagram_records: List[ChecksumRecord] = []
        all_matched = True

        for path_str, pre_hash in pre_checksums.items():
            path_obj = Path(path_str)
            if not path_obj.exists():
                post_hash = "FILE_MISSING"
                matched = False
                all_matched = False
            else:
                post_hash = self.compute_sha256(path_obj)
                matched = (pre_hash == post_hash)
                if not matched:
                    all_matched = False

            is_canonical = "canonical_pdf" in path_obj.name
            record = ChecksumRecord(
                file_path=str(path_obj),
                file_type="canonical_json" if is_canonical else "diagram_image",
                sha256_pre=pre_hash,
                sha256_post=post_hash,
                is_identical=matched
            )

            if is_canonical:
                canonical_records.append(record)
            else:
                diagram_records.append(record)

        manifest = ChecksumsManifest(
            verified_at=datetime.now(timezone.utc).isoformat(),
            total_canonical_files=len(canonical_records),
            total_diagram_files=len(diagram_records),
            all_checksums_matched=all_matched,
            canonical_checksums=canonical_records,
            diagram_checksums_sample=diagram_records[:20]  # Store representative sample in manifest
        )

        return all_matched, manifest
