import os
import json
import time
import warnings
from typing import List, Optional
from PIL import Image
from google import genai
from google.genai import types
from google.genai.errors import APIError, ClientError

from src.config import GEMINI_API_KEY, GEMINI_FLASH_MODEL
from src.schemas.ingestion import (
    CanonicalPage, ExtractedDiagram, ExtractedTable, ExtractedItem, PageAnalysis
)

warnings.filterwarnings("ignore")

class GeminiVisionExtractor:
    def __init__(self, api_key: str = None, model: str = None):
        key = api_key or GEMINI_API_KEY
        if not key or key == "your_gemini_api_key_here":
            self.client = None
        else:
            self.client = genai.Client(api_key=key)
        self.model = model or GEMINI_FLASH_MODEL

    def extract_canonical_page(
        self,
        image_path: str,
        page_number: int,
        max_retries: int = 3
    ) -> CanonicalPage:
        """
        Deeply extracts page content using Gemini Vision:
        - Clean full text
        - Math expressions in LaTeX
        - Structured tables
        - Diagrams & figures with normalized bounding boxes [ymin, xmin, ymax, xmax] (0-1000)
        - Structured question items and options associated with diagrams
        """
        if not self.client:
            return CanonicalPage(
                page_number=page_number,
                page_image_path=image_path,
                page_type="text",
                raw_text=f"[Mock OCR text for page {page_number}]",
                items=[
                    ExtractedItem(
                        item_number=f"Q{page_number}",
                        question_text=f"Mock question for page {page_number}",
                        options={"A": "Option 1", "B": "Option 2"}
                    )
                ]
            )

        prompt = """
You are an expert OCR, document understanding, and Vision AI assistant specializing in competitive exams, textbooks, and mathematics assessments.
Analyze this page image thoroughly and extract all content into structured JSON.

Extract the following:
1. page_type: Classify as one of "table_of_contents", "instruction", "questions", "solutions", "text", "mixed".
2. raw_text: Complete, clean text content of the entire page in correct reading order.
3. math_latex: List of all mathematical expressions, equations, or formulas present, converted into clean standard LaTeX notation (e.g. ["x^2 + y^2 = r^2", "\\frac{a}{b}"]).
4. tables: List of any tables found on the page:
   - table_id: e.g. "table_1"
   - headers: list of column header strings
   - rows: list of row lists
   - markdown: table formatted as a markdown table string
   - caption: table title/caption if present
5. diagrams: List of any diagrams, geometric figures, graphs, charts, grids, or visual puzzles present:
   - diagram_id: unique ID like "d1", "d2"
   - bounding_box_norm: [ymin, xmin, ymax, xmax] as integers normalized from 0 to 1000 (where 0 is top/left, 1000 is bottom/right)
   - associated_item_number: question number or section this diagram belongs to (e.g. "Q15", "Q23", or null)
   - diagram_type: one of "geometry", "chart", "graph", "grid", "illustration"
   - visual_description: detailed visual description of the diagram (labels, angles, axes, values, shapes, relations)
6. items: List of individual questions or structured content items detected on this page:
   - item_number: question number if present (e.g. "1", "2", "3", or "Q1")
   - section_or_subject: section name if identifiable (e.g. "Mathematics", "English", "General Intelligence", or null)
   - question_text: the complete text of the question or prompt, including inline LaTeX where appropriate
   - options: dictionary of options if multiple choice, e.g. {"A": "...", "B": "...", "C": "...", "D": "..."}
   - correct_answer: answer key if marked on this page (e.g. in a solution/answer page), else null
   - solution_or_explanation: explanation text if provided on this page, else null
   - associated_diagram_ids: list of diagram_id(s) that belong to this question
   - math_latex: list of LaTeX strings in this specific item

Return ONLY valid JSON matching this exact structure:
{
  "page_type": "questions",
  "raw_text": "...",
  "math_latex": ["..."],
  "tables": [
    {
      "table_id": "table_1",
      "headers": ["Col 1", "Col 2"],
      "rows": [["Val 1", "Val 2"]],
      "markdown": "| Col 1 | Col 2 |\\n|---|---|\\n| Val 1 | Val 2 |",
      "caption": "Sample Table"
    }
  ],
  "diagrams": [
    {
      "diagram_id": "d1",
      "bounding_box_norm": [150, 200, 450, 800],
      "associated_item_number": "1",
      "diagram_type": "geometry",
      "visual_description": "Triangle ABC with right angle at B"
    }
  ],
  "items": [
    {
      "item_number": "1",
      "section_or_subject": "Mathematics",
      "question_text": "In triangle ABC, what is the length of AC?",
      "options": {"A": "5 cm", "B": "10 cm", "C": "12 cm", "D": "15 cm"},
      "correct_answer": null,
      "solution_or_explanation": null,
      "associated_diagram_ids": ["d1"],
      "math_latex": ["AC^2 = AB^2 + BC^2"]
    }
  ]
}
"""

        for attempt in range(1, max_retries + 1):
            try:
                pil_image = Image.open(image_path)
                response = self.client.models.generate_content(
                    model=self.model,
                    contents=[pil_image, prompt],
                    config=types.GenerateContentConfig(
                        response_mime_type="application/json"
                    )
                )

                raw_text = response.text or "{}"
                try:
                    data = json.loads(raw_text)
                except Exception:
                    import re
                    # Escape any raw LaTeX backslashes not part of valid JSON escape sequences
                    sanitized = re.sub(r'\\(?!["\\/bfnrtu]|u[0-9a-fA-F]{4})', r'\\\\', raw_text)
                    data = json.loads(sanitized, strict=False)

                # Parse tables
                tables = []
                for t in data.get("tables", []) or []:
                    tables.append(ExtractedTable(
                        table_id=t.get("table_id") or f"p{page_number}_tbl",
                        headers=t.get("headers") or [],
                        rows=t.get("rows") or [],
                        markdown=t.get("markdown") or "",
                        caption=t.get("caption")
                    ))

                # Parse diagrams
                diagrams = []
                for d in data.get("diagrams", []) or []:
                    bbox = d.get("bounding_box_norm") or []
                    diagrams.append(ExtractedDiagram(
                        diagram_id=f"p{page_number}_{d.get('diagram_id') or 'fig'}",
                        bounding_box_norm=bbox,
                        associated_item_number=str(d.get("associated_item_number")) if d.get("associated_item_number") else None,
                        diagram_type=d.get("diagram_type") or "figure",
                        visual_description=d.get("visual_description") or ""
                    ))

                # Parse items
                items = []
                for it in data.get("items", []) or []:
                    # Link associated diagram ids with page prefix if not present
                    raw_diag_ids = it.get("associated_diagram_ids") or []
                    resolved_diag_ids = [
                        did if str(did).startswith(f"p{page_number}_") else f"p{page_number}_{did}"
                        for did in raw_diag_ids
                    ]
                    items.append(ExtractedItem(
                        item_number=str(it.get("item_number")) if it.get("item_number") else None,
                        section_or_subject=it.get("section_or_subject"),
                        question_text=it.get("question_text") or "",
                        options=it.get("options"),
                        correct_answer=it.get("correct_answer"),
                        solution_or_explanation=it.get("solution_or_explanation"),
                        associated_diagram_ids=resolved_diag_ids,
                        math_latex=it.get("math_latex") or []
                    ))

                return CanonicalPage(
                    page_number=page_number,
                    page_image_path=image_path,
                    page_type=data.get("page_type") or "text",
                    raw_text=data.get("raw_text") or "",
                    math_latex=data.get("math_latex") or [],
                    tables=tables,
                    diagrams=diagrams,
                    items=items
                )

            except (APIError, ClientError) as api_err:
                print(f"[Page {page_number}] API error attempt {attempt}/{max_retries}: {api_err}")
                if attempt < max_retries:
                    time.sleep(4 * attempt)
                else:
                    return CanonicalPage(
                        page_number=page_number,
                        page_image_path=image_path,
                        page_type="error",
                        raw_text=f"Extraction failed due to API error: {api_err}"
                    )
            except Exception as e:
                print(f"[Page {page_number}] General error attempt {attempt}/{max_retries}: {e}")
                if attempt < max_retries:
                    time.sleep(2 * attempt)
                else:
                    return CanonicalPage(
                        page_number=page_number,
                        page_image_path=image_path,
                        page_type="error",
                        raw_text=f"Extraction failed: {e}"
                    )

    # Legacy method for PageAnalysis backward compatibility
    def analyze_page(self, image_path: str, page_number: int) -> PageAnalysis:
        canonical = self.extract_canonical_page(image_path, page_number)
        fig_desc = "; ".join([d.visual_description for d in canonical.diagrams]) if canonical.diagrams else None
        labels = [it.section_or_subject for it in canonical.items if it.section_or_subject]
        return PageAnalysis(
            page_number=page_number,
            page_type=canonical.page_type,
            extracted_text=canonical.raw_text,
            math_latex="; ".join(canonical.math_latex) if canonical.math_latex else "",
            figure_description=fig_desc,
            detected_labels=labels,
            has_diagram=len(canonical.diagrams) > 0
        )
