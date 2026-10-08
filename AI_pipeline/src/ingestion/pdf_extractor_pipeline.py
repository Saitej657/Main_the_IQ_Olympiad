import os
import sys
import json
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional, List
import pymupdf

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

from src.config import PDF_DATA_DIR, EXTRACTED_ASSETS_DIR, GEMINI_API_KEY
from src.schemas.ingestion import (
    CanonicalPDFDocument, CanonicalPage, ExtractionValidationReport
)
from src.ingestion.pdf_renderer import PDFRenderer
from src.ingestion.preprocessor import ImagePreprocessor
from src.ingestion.vision_extractor import GeminiVisionExtractor
from src.ingestion.diagram_cropper import DiagramCropper

class PDFExtractionPipeline:
    """
    Standalone Phase 1 PDF Content Extraction Pipeline.
    Strictly performs:
    - High-res page rendering
    - Vision extraction (text, LaTeX, tables, diagram bounding boxes, questions)
    - Diagram cropping & question association
    - Integrity validation & canonical JSON generation
    Does NOT perform chunking, embedding, vector storage, or question generation.
    """

    def __init__(
        self,
        pdf_name: str = "pdf1.pdf",
        dpi: int = 200,
        api_key: Optional[str] = None,
        delay_seconds: float = 1.5
    ):
        self.pdf_name = pdf_name
        self.pdf_path = Path(PDF_DATA_DIR) / pdf_name
        self.output_dir = Path(EXTRACTED_ASSETS_DIR) / self.pdf_path.stem
        self.diagrams_dir = self.output_dir / "diagrams"
        self.dpi = dpi
        self.delay_seconds = delay_seconds

        self.renderer = PDFRenderer(dpi=self.dpi)
        self.preprocessor = ImagePreprocessor()
        self.vision_extractor = GeminiVisionExtractor(api_key=api_key or GEMINI_API_KEY)
        self.cropper = DiagramCropper()

    def run_extraction(self) -> CanonicalPDFDocument:
        print(f"\n==================================================")
        print(f"PHASE 1: PDF CONTENT EXTRACTION ONLY")
        print(f"Target: {self.pdf_name}")
        print(f"Output Directory: {self.output_dir}")
        print(f"==================================================\n")

        if not self.pdf_path.exists():
            raise FileNotFoundError(f"Source PDF not found at {self.pdf_path}")

        # Step 1: Inspect PDF
        doc = pymupdf.open(str(self.pdf_path))
        total_pages = len(doc)
        doc.close()
        print(f"[Step 1/5] PDF inspected: {total_pages} total pages.")

        # Step 2: Render all pages to high-resolution PNGs
        print(f"\n[Step 2/5] Rendering all {total_pages} pages at {self.dpi} DPI...")
        pages_info = self.renderer.render_pdf_to_images(
            pdf_path=str(self.pdf_path),
            output_dir=str(EXTRACTED_ASSETS_DIR)
        )
        print(f"Rendered/Verified {len(pages_info)} page images in {self.output_dir}.")

        # Ensure diagrams and cache directory exist
        self.diagrams_dir.mkdir(parents=True, exist_ok=True)
        cache_dir = self.output_dir / "pages_cache"
        cache_dir.mkdir(parents=True, exist_ok=True)

        # Step 3: Run Gemini Vision Extraction & Diagram Cropping
        print(f"\n[Step 3/5] Performing Deep Vision Extraction (Text, LaTeX, Tables, Diagrams, Items)...")
        canonical_pages: List[CanonicalPage] = []
        failed_pages: List[int] = []
        total_diagrams = 0
        total_tables = 0
        total_items = 0

        for page_num, img_path in pages_info:
            print(f"  --> Processing Page {page_num:02d}/{total_pages:02d}...", end=" ", flush=True)
            cache_file = cache_dir / f"page_{page_num}.json"

            try:
                # Check cache first
                if cache_file.exists():
                    with open(cache_file, "r", encoding="utf-8") as cf:
                        page_data = CanonicalPage.model_validate_json(cf.read())
                    print(f"LOADED (Cached) [Type: {page_data.page_type} | Items: {len(page_data.items)} | Diagrams: {len(page_data.diagrams)} | Tables: {len(page_data.tables)}]")
                else:
                    # Preprocess image
                    preprocessed_img = self.preprocessor.preprocess_image(img_path)

                    # Extract page via Gemini Vision
                    page_data = self.vision_extractor.extract_canonical_page(
                        image_path=preprocessed_img,
                        page_number=page_num
                    )

                    # Save to cache if valid
                    if page_data.page_type != "error":
                        with open(cache_file, "w", encoding="utf-8") as cf:
                            cf.write(page_data.model_dump_json(indent=2))

                    print(f"OK [Type: {page_data.page_type} | Items: {len(page_data.items)} | Diagrams: {len(page_data.diagrams)} | Tables: {len(page_data.tables)}]")

                # Crop any detected diagrams (or verify existing crops)
                for diag in page_data.diagrams:
                    if diag.bounding_box_norm and len(diag.bounding_box_norm) == 4:
                        crop_filename = f"p{page_num}_{diag.diagram_id}.png"
                        crop_target = str(self.diagrams_dir / crop_filename)
                        if not Path(crop_target).exists():
                            saved_path = self.cropper.crop_diagram(
                                page_image_path=img_path,
                                bounding_box_norm=diag.bounding_box_norm,
                                output_image_path=crop_target
                            )
                            if saved_path:
                                diag.cropped_image_path = saved_path
                        else:
                            diag.cropped_image_path = crop_target

                        if diag.cropped_image_path:
                            total_diagrams += 1

                total_tables += len(page_data.tables)
                total_items += len(page_data.items)

                if page_data.page_type == "error":
                    failed_pages.append(page_num)

                canonical_pages.append(page_data)

            except Exception as e:
                print(f"EXCEPTION: {e}")
                failed_pages.append(page_num)
                canonical_pages.append(CanonicalPage(
                    page_number=page_num,
                    page_image_path=img_path,
                    page_type="error",
                    raw_text=f"Extraction crashed: {e}"
                ))

            # Respect rate limit only when actually calling the API
            if not cache_file.exists() and page_num < total_pages:
                time.sleep(self.delay_seconds)

        # Step 4: Validate Extraction Integrity
        print(f"\n[Step 4/5] Validating Extraction Results...")
        successful_pages = total_pages - len(failed_pages)
        status = "VALIDATED" if len(failed_pages) == 0 else ("WARNING" if successful_pages > 0 else "FAILED")

        validation_notes = [
            f"Successfully processed {successful_pages}/{total_pages} pages.",
            f"Extracted {total_items} question/content items.",
            f"Extracted {total_tables} structured tables.",
            f"Cropped {total_diagrams} individual diagram figures."
        ]
        if failed_pages:
            validation_notes.append(f"Pages with errors: {failed_pages}")

        validation_report = ExtractionValidationReport(
            total_pages=total_pages,
            successful_pages=successful_pages,
            failed_pages=failed_pages,
            total_diagrams_extracted=total_diagrams,
            total_tables_extracted=total_tables,
            total_items_extracted=total_items,
            status=status,
            notes=validation_notes
        )

        # Step 5: Save Structured Canonical JSON
        print(f"\n[Step 5/5] Generating Structured Canonical JSON...")
        doc_summary = f"Full extraction of {self.pdf_name} containing {total_pages} pages. Total {total_items} items, {total_diagrams} diagrams, and {total_tables} tables."
        canonical_doc = CanonicalPDFDocument(
            pdf_name=self.pdf_name,
            total_pages=total_pages,
            extracted_at=datetime.now(timezone.utc).isoformat(),
            dpi=self.dpi,
            summary=doc_summary,
            pages=canonical_pages,
            validation_report=validation_report
        )

        canonical_json_path = self.output_dir / f"canonical_{self.pdf_path.stem}.json"
        with open(canonical_json_path, "w", encoding="utf-8") as f:
            f.write(canonical_doc.model_dump_json(indent=2))

        # Save summary markdown report
        summary_md_path = self.output_dir / f"extraction_report_{self.pdf_path.stem}.md"
        with open(summary_md_path, "w", encoding="utf-8") as f:
            f.write(f"# Extraction Report: {self.pdf_name}\n\n")
            f.write(f"- **Status**: {status}\n")
            f.write(f"- **Total Pages**: {total_pages}\n")
            f.write(f"- **Successful Pages**: {successful_pages}\n")
            f.write(f"- **Failed Pages**: {failed_pages}\n")
            f.write(f"- **Extracted Items**: {total_items}\n")
            f.write(f"- **Cropped Diagrams**: {total_diagrams}\n")
            f.write(f"- **Structured Tables**: {total_tables}\n")
            f.write(f"- **Canonical JSON**: `{canonical_json_path.name}`\n")

        print(f"\n==================================================")
        print(f"EXTRACTION COMPLETE FOR {self.pdf_name}")
        print(f"Canonical JSON: {canonical_json_path}")
        print(f"Status: {status} ({successful_pages}/{total_pages} pages)")
        print(f"Cropped Diagrams: {total_diagrams} saved in {self.diagrams_dir}")
        print(f"Total Items: {total_items} | Tables: {total_tables}")
        print(f"==================================================\n")

        return canonical_doc

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Phase 1 PDF Extraction Pipeline")
    parser.add_argument("--pdf", type=str, default="pdf1.pdf", help="Target PDF file name in pdf_data directory")
    parser.add_argument("--dpi", type=int, default=200, help="Rendering DPI")
    parser.add_argument("--delay", type=float, default=1.5, help="Delay between page requests (seconds)")
    args = parser.parse_args()

    pipeline = PDFExtractionPipeline(pdf_name=args.pdf, dpi=args.dpi, delay_seconds=args.delay)
    pipeline.run_extraction()
