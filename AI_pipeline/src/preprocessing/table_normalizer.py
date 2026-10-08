from typing import List, Tuple, Optional
from src.schemas.processed_corpus import ProcessedTable, ProvenanceInfo

class TableNormalizer:
    """
    Performs Step 8: Table Normalization.
    Validates column alignment, row count consistency, and clean Markdown representation.
    Flags malformed or truncated tables as REVIEW_REQUIRED.
    """

    def normalize_table(
        self,
        table_dict: dict,
        provenance: ProvenanceInfo
    ) -> Tuple[ProcessedTable, List[str]]:
        table_id = table_dict.get("table_id") or f"p{provenance.source_page}_tbl"
        raw_headers = table_dict.get("headers") or []
        raw_rows = table_dict.get("rows") or []
        caption = table_dict.get("caption")
        flagged_issues: List[str] = []

        # Clean header strings
        headers = [str(h).strip().replace("\n", " ") for h in raw_headers]
        num_cols = len(headers)

        # Clean rows and check column counts
        cleaned_rows = []
        for r_idx, row in enumerate(raw_rows):
            clean_row = [str(cell).strip().replace("\n", " ") for cell in row]
            if num_cols > 0 and len(clean_row) != num_cols:
                flagged_issues.append(
                    f"Row {r_idx + 1} has {len(clean_row)} columns, expected {num_cols} from headers."
                )
            cleaned_rows.append(clean_row)

        if not headers and cleaned_rows:
            # Fallback: synthesize Col 1, Col 2 if missing
            max_cols = max(len(r) for r in cleaned_rows)
            headers = [f"Col {i+1}" for i in range(max_cols)]
            num_cols = max_cols
            flagged_issues.append("Missing headers: synthesized column headers.")

        # Build clean Markdown table string
        md_lines = []
        if headers:
            md_lines.append("| " + " | ".join(headers) + " |")
            md_lines.append("| " + " | ".join(["---"] * len(headers)) + " |")
        for row in cleaned_rows:
            # Pad row if shorter
            padded = row + [""] * max(0, num_cols - len(row))
            md_lines.append("| " + " | ".join(padded[:num_cols]) + " |")

        markdown_str = "\n".join(md_lines)
        quality_status = "VALIDATED" if len(flagged_issues) == 0 else "REVIEW_REQUIRED"

        processed = ProcessedTable(
            table_id=table_id,
            provenance=provenance,
            headers=headers,
            rows=cleaned_rows,
            markdown=markdown_str,
            caption=caption,
            quality_status=quality_status,
            flagged_issues=flagged_issues
        )

        return processed, flagged_issues
