import os
from pathlib import Path
from typing import List, Tuple
import pymupdf  # PyMuPDF
from PIL import Image

class PDFRenderer:
    def __init__(self, dpi: int = 200):
        self.dpi = dpi

    def render_pdf_to_images(self, pdf_path: str, output_dir: str) -> List[Tuple[int, str]]:
        """
        Renders pages of a PDF file to PNG images at specified DPI.
        Returns a list of tuples: (page_number, image_path).
        """
        pdf_name = Path(pdf_path).stem
        target_dir = Path(output_dir) / pdf_name
        target_dir.mkdir(parents=True, exist_ok=True)

        doc = pymupdf.open(pdf_path)
        rendered_images = []
        zoom = self.dpi / 72  # 72 is standard PDF point size
        matrix = pymupdf.Matrix(zoom, zoom)

        for page_idx in range(len(doc)):
            page_num = page_idx + 1
            page = doc.load_page(page_idx)
            pix = page.get_pixmap(matrix=matrix, alpha=False)
            
            image_path = target_dir / f"page_{page_num}.png"
            if not image_path.exists():
                pix.save(str(image_path))
            rendered_images.append((page_num, str(image_path)))

        doc.close()
        return rendered_images
