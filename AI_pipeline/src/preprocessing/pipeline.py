import os
import sys
import json
from pathlib import Path
from typing import List, Dict, Tuple
from datetime import datetime, timezone

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

from src.config import EXTRACTED_ASSETS_DIR, PROCESSED_CORPUS_DIR
from src.schemas.ingestion import CanonicalPDFDocument
from src.schemas.processed_corpus import (
    ProcessedItem, ProcessedTable, ProcessedDocument,
    ProcessedDocumentSummary, ChecksumsManifest
)
from src.preprocessing.checksum_verifier import ChecksumVerifier
from src.preprocessing.text_normalizer import TextNormalizer
from src.preprocessing.math_validator import MathValidator
from src.preprocessing.question_normalizer import QuestionNormalizer
from src.preprocessing.diagram_verifier import DiagramVerifier
from src.preprocessing.solution_reconciler import SolutionReconciler
from src.preprocessing.table_normalizer import TableNormalizer
from src.preprocessing.duplicate_detector import DuplicateDetector
from src.preprocessing.classifier_and_enricher import ClassifierAndEnricher
from src.preprocessing.provenance_tracker import ProvenanceTracker

class PreprocessingPipeline:
    """
    Executes the 12-step Data Preprocessing Pipeline across all 7 canonical JSON documents.
    Strictly guarantees:
    - Zero LLM rewriting / paraphrasing
    - Checksum immutability verification for source canonical JSONs & diagram assets
    - Deterministic validation and REVIEW_REQUIRED flagging
    - Complete provenance preservation
    - Output saved cleanly into PROCESSED_CORPUS_DIR
    """

    def __init__(self):
        self.checksum_verifier = ChecksumVerifier()
        self.text_normalizer = TextNormalizer()
        self.math_validator = MathValidator()
        self.question_normalizer = QuestionNormalizer()
        self.diagram_verifier = DiagramVerifier()
        self.solution_reconciler = SolutionReconciler()
        self.table_normalizer = TableNormalizer()
        self.duplicate_detector = DuplicateDetector()
        self.classifier_enricher = ClassifierAndEnricher()
        self.provenance_tracker = ProvenanceTracker()

    def run_pipeline(self) -> Tuple[Dict[str, ProcessedDocument], ChecksumsManifest]:
        print("\n" + "=" * 65)
        print("PHASE 2A: 12-STEP DATA PREPROCESSING & CLEAN CORPUS GENERATION")
        print("=" * 65)

        # Pre-execution: Compute SHA-256 Checksums of Canonical Assets
        print("\n[Security Pre-Check] Calculating SHA-256 for canonical JSONs and diagrams...")
        pre_checksums = self.checksum_verifier.snapshot_canonical_assets()
        print(f"  --> Snapshotted {len(pre_checksums)} canonical source files.")

        processed_docs: Dict[str, ProcessedDocument] = {}
        all_processed_items: List[ProcessedItem] = []
        all_processed_tables: List[ProcessedTable] = []

        # Process each canonical PDF (pdf1 to pdf7)
        for i in range(1, 8):
            pdf_stem = f"pdf{i}"
            pdf_name = f"{pdf_stem}.pdf"
            canonical_path = Path(EXTRACTED_ASSETS_DIR) / pdf_stem / f"canonical_{pdf_stem}.json"

            if not canonical_path.exists():
                print(f"\n[Warning] Canonical file missing: {canonical_path}")
                continue

            print(f"\nProcessing {pdf_name} (Canonical Source: {canonical_path.name})...")

            # Step 1: Schema Validation of Input
            with open(canonical_path, "r", encoding="utf-8") as f:
                raw_json = json.load(f)
            canonical_doc = CanonicalPDFDocument.model_validate(raw_json)
            print(f"  [Step 1] Validated schema: {len(canonical_doc.pages)} pages, {canonical_doc.validation_report.total_items_extracted} items.")

            # Step 6 prep: Index solutions from solution/mixed pages in this document
            solution_index = self.solution_reconciler.build_solution_index(
                [p.model_dump() for p in canonical_doc.pages]
            )
            print(f"  [Step 6 Prep] Indexed {len(solution_index)} answer/solution records for reconciliation.")

            doc_items: List[ProcessedItem] = []
            doc_tables: List[ProcessedTable] = []

            for page in canonical_doc.pages:
                page_diag_dicts = [d.model_dump() for d in page.diagrams]

                # Process Items (Questions, Solutions, Content)
                for it_idx, raw_item in enumerate(page.items):
                    flagged_issues: List[str] = []

                    # Steps 2 & 3: Text / Noise Cleaning & Unicode Normalization
                    clean_q_text, text_notes = self.text_normalizer.clean_and_normalize(raw_item.question_text)
                    raw_sol = raw_item.solution_or_explanation or ""
                    clean_sol, sol_notes = self.text_normalizer.clean_and_normalize(raw_sol)

                    # Step 4: Math / LaTeX Validation
                    clean_latex, latex_issues = self.math_validator.validate_all(raw_item.math_latex)
                    flagged_issues.extend(latex_issues)

                    # Step 5: Question Structure & Option Normalization
                    norm_options, clean_q_text, opt_issues = self.question_normalizer.normalize_options(
                        raw_item.options, clean_q_text
                    )
                    flagged_issues.extend(opt_issues)

                    # Step 6: Answer / Solution Reconciliation
                    rec_ans, rec_sol, ans_issues = self.solution_reconciler.reconcile_question(
                        item_number=raw_item.item_number,
                        current_answer=raw_item.correct_answer,
                        current_solution=clean_sol if clean_sol else None,
                        solution_index=solution_index,
                        options=norm_options
                    )
                    # Filter out purely informational note if item is not a question
                    if not norm_options and "No confirmed answer key" in "".join(ans_issues):
                        ans_issues = [iss for iss in ans_issues if "No confirmed answer key" not in iss]
                    flagged_issues.extend(ans_issues)

                    # Step 7: Diagram / Image Verification & Linking
                    resolved_diagrams = []
                    for diag_id in raw_item.associated_diagram_ids:
                        diag_ref, diag_issues = self.diagram_verifier.resolve_and_verify_diagram(
                            pdf_name=pdf_name,
                            page_number=page.page_number,
                            raw_diagram_id=diag_id,
                            canonical_diagrams_on_page=page_diag_dicts
                        )
                        if diag_ref:
                            resolved_diagrams.append(diag_ref)
                        flagged_issues.extend(diag_issues)

                    has_diag = len(resolved_diagrams) > 0 or len(raw_item.associated_diagram_ids) > 0

                    # Step 12: Provenance Tracking & ID Generation
                    item_id = self.provenance_tracker.generate_global_id(
                        pdf_name=pdf_name,
                        page_number=page.page_number,
                        item_index=it_idx + 1,
                        item_number=raw_item.item_number
                    )
                    diag_file_paths = [d.file_path for d in resolved_diagrams]
                    prov = self.provenance_tracker.create_provenance(
                        pdf_name=pdf_name,
                        page_number=page.page_number,
                        item_number=raw_item.item_number,
                        canonical_json_path=canonical_path,
                        diagram_image_paths=diag_file_paths,
                        extracted_at=canonical_doc.extracted_at
                    )

                    # Overall quality status
                    quality = "VALIDATED" if len(flagged_issues) == 0 else "REVIEW_REQUIRED"

                    processed_item = ProcessedItem(
                        id=item_id,
                        content_type="multiple_choice_question",  # will be refined in step 10
                        quality_status=quality,
                        flagged_issues=flagged_issues,
                        provenance=prov,
                        question_text=clean_q_text,
                        options=norm_options,
                        correct_answer=rec_ans,
                        solution_explanation=rec_sol,
                        has_diagram=has_diag,
                        diagrams=resolved_diagrams,
                        math_latex=clean_latex,
                        subject="General",
                        topic="General",
                        bloom_taxonomy="Procedural"
                    )

                    # Steps 10 & 11: Content Classification & Topic/Reasoning Enrichment
                    processed_item = self.classifier_enricher.classify_and_enrich(processed_item)

                    doc_items.append(processed_item)

                # Step 8: Table Normalization
                for tbl in page.tables:
                    prov_tbl = self.provenance_tracker.create_provenance(
                        pdf_name=pdf_name,
                        page_number=page.page_number,
                        item_number=None,
                        canonical_json_path=canonical_path,
                        diagram_image_paths=[],
                        extracted_at=canonical_doc.extracted_at
                    )
                    proc_tbl, tbl_issues = self.table_normalizer.normalize_table(tbl.model_dump(), prov_tbl)
                    doc_tables.append(proc_tbl)

            # Step 9: Duplicate Detection
            doc_items = self.duplicate_detector.check_and_tag_duplicates(doc_items)

            # Summarize Document
            mcq_count = sum(1 for it in doc_items if it.content_type == "multiple_choice_question")
            val_count = sum(1 for it in doc_items if it.quality_status == "VALIDATED")
            rev_count = sum(1 for it in doc_items if it.quality_status == "REVIEW_REQUIRED")
            dup_count = sum(1 for it in doc_items if it.is_duplicate)
            diag_count = sum(len(it.diagrams) for it in doc_items)

            summary = ProcessedDocumentSummary(
                pdf_name=pdf_name,
                total_pages=len(canonical_doc.pages),
                total_items=len(doc_items),
                multiple_choice_count=mcq_count,
                tables_count=len(doc_tables),
                diagrams_count=diag_count,
                validated_count=val_count,
                review_required_count=rev_count,
                duplicates_count=dup_count
            )

            processed_doc = ProcessedDocument(
                pdf_name=pdf_name,
                total_pages=len(canonical_doc.pages),
                summary=summary,
                items=doc_items,
                tables=doc_tables
            )

            # Save clean document to PROCESSED_CORPUS_DIR/pdf{i}/processed_pdf{i}.json
            out_doc_dir = Path(PROCESSED_CORPUS_DIR) / pdf_stem
            out_doc_dir.mkdir(parents=True, exist_ok=True)
            out_json_path = out_doc_dir / f"processed_{pdf_stem}.json"
            with open(out_json_path, "w", encoding="utf-8") as f_out:
                f_out.write(processed_doc.model_dump_json(indent=2))

            print(f"  --> Saved: {out_json_path} ({len(doc_items)} items, {val_count} Validated, {rev_count} Review Required)")

            processed_docs[pdf_stem] = processed_doc
            all_processed_items.extend(doc_items)
            all_processed_tables.extend(doc_tables)

        # Save Unified Clean Corpus Catalog
        print("\nCompiling unified clean corpus catalog...")
        unified_path = Path(PROCESSED_CORPUS_DIR) / "unified_corpus.json"
        unified_catalog = {
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "pipeline_version": "2.0.0",
            "total_documents": len(processed_docs),
            "total_pages": sum(d.total_pages for d in processed_docs.values()),
            "total_items": len(all_processed_items),
            "total_multiple_choice_questions": sum(d.summary.multiple_choice_count for d in processed_docs.values()),
            "total_tables": len(all_processed_tables),
            "total_diagrams_linked": sum(d.summary.diagrams_count for d in processed_docs.values()),
            "total_duplicates_tagged": sum(d.summary.duplicates_count for d in processed_docs.values()),
            "quality_breakdown": {
                "VALIDATED": sum(d.summary.validated_count for d in processed_docs.values()),
                "REVIEW_REQUIRED": sum(d.summary.review_required_count for d in processed_docs.values())
            },
            "subject_breakdown": {
                "Mental Ability": sum(1 for it in all_processed_items if it.subject == "Mental Ability"),
                "Mathematics": sum(1 for it in all_processed_items if it.subject == "Mathematics"),
                "Language / English": sum(1 for it in all_processed_items if it.subject == "Language / English"),
                "General": sum(1 for it in all_processed_items if it.subject == "General")
            },
            "documents_summary": [d.summary.model_dump() for d in processed_docs.values()]
        }
        with open(unified_path, "w", encoding="utf-8") as uf:
            json.dump(unified_catalog, uf, indent=2)
        print(f"Saved Unified Catalog to: {unified_path}")

        # Post-execution Checksum Verification
        print("\n[Security Post-Check] Verifying SHA-256 immutability of canonical source assets...")
        immutability_passed, manifest = self.checksum_verifier.verify_immutability(pre_checksums)
        if not immutability_passed:
            raise RuntimeError("CRITICAL ERROR: Canonical assets were modified during preprocessing!")

        manifest_path = Path(PROCESSED_CORPUS_DIR) / "checksums_manifest.json"
        with open(manifest_path, "w", encoding="utf-8") as mf:
            mf.write(manifest.model_dump_json(indent=2))
        print(f"Immutability Verified: 100% of {manifest.total_canonical_files} canonical files and {manifest.total_diagram_files} diagrams are identical.")
        print(f"Saved Checksum Manifest to: {manifest_path}")

        # Generate Preprocessing Audit Report
        self._generate_audit_report(processed_docs, unified_catalog, manifest)

        print("\n" + "=" * 65)
        print("PREPROCESSING COMPLETE: CLEAN CORPUS GENERATED")
        print(f"Output Directory: {PROCESSED_CORPUS_DIR}")
        print(f"Total Items: {len(all_processed_items)} | Tables: {len(all_processed_tables)}")
        print(f"Immutability Status: PASSED (100% SHA-256 match)")
        print("=" * 65 + "\n")

        return processed_docs, manifest

    def _generate_audit_report(self, docs: Dict[str, ProcessedDocument], catalog: dict, manifest: ChecksumsManifest):
        report_path = Path(PROCESSED_CORPUS_DIR) / "preprocessing_audit_report.md"
        with open(report_path, "w", encoding="utf-8") as f:
            f.write("# Preprocessing & Clean Corpus Audit Report\n\n")
            f.write(f"- **Generated At**: `{catalog['generated_at']}`\n")
            f.write(f"- **Pipeline Version**: `{catalog['pipeline_version']}`\n")
            f.write(f"- **Immutability Status**: `PASSED` (All {manifest.total_canonical_files} canonical JSONs and {manifest.total_diagram_files} diagram PNGs verified identical by SHA-256)\n")
            f.write(f"- **Total Documents Processed**: `{catalog['total_documents']}`\n")
            f.write(f"- **Total Pages**: `{catalog['total_pages']}`\n")
            f.write(f"- **Total Processed Items**: `{catalog['total_items']}`\n")
            f.write(f"- **Multiple Choice Questions**: `{catalog['total_multiple_choice_questions']}`\n")
            f.write(f"- **Structured Tables**: `{catalog['total_tables']}`\n")
            f.write(f"- **Verified Diagram References**: `{catalog['total_diagrams_linked']}`\n")
            f.write(f"- **Tagged Duplicates**: `{catalog['total_duplicates_tagged']}`\n\n")

            f.write("## Quality Status Breakdown\n\n")
            f.write(f"- **VALIDATED**: `{catalog['quality_breakdown']['VALIDATED']}` items (100% compliant with standard schema)\n")
            f.write(f"- **REVIEW_REQUIRED**: `{catalog['quality_breakdown']['REVIEW_REQUIRED']}` items (preserved as-is, flagged without silent rewriting)\n\n")

            f.write("## Subject Distribution\n\n")
            f.write("| Subject | Items Count |\n")
            f.write("| :--- | :---: |\n")
            for subj, cnt in catalog['subject_breakdown'].items():
                f.write(f"| **{subj}** | {cnt} |\n")

            f.write("\n## Per-Document Processing Breakdown\n\n")
            f.write("| Document | Pages | Total Items | MCQs | Diagrams | Tables | Validated | Review Req | Duplicates |\n")
            f.write("| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |\n")
            for doc in docs.values():
                s = doc.summary
                f.write(f"| `{s.pdf_name}` | {s.total_pages} | {s.total_items} | {s.multiple_choice_count} | {s.diagrams_count} | {s.tables_count} | {s.validated_count} | {s.review_required_count} | {s.duplicates_count} |\n")

        print(f"Generated Audit Report at: {report_path}")

if __name__ == "__main__":
    pipeline = PreprocessingPipeline()
    pipeline.run_pipeline()
