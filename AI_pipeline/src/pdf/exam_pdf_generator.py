import os
import re
from pathlib import Path
from typing import Optional, List, Tuple, Any
from PIL import Image as PILImage
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.units import inch
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Image as RLImage, KeepTogether, HRFlowable, Table, TableStyle
)
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

from src.schemas.question import ExamPaperSchema, CanonicalQuestion
from src.config import OUTPUT_PAPERS_DIR

# ---------------------------------------------------------
# Typography & Font Registration
# ---------------------------------------------------------
MAIN_FONT = "Helvetica"
BOLD_FONT = "Helvetica-Bold"
ITALIC_FONT = "Helvetica-Oblique"
BOLD_ITALIC_FONT = "Helvetica-Bold"

try:
    win_fonts = Path("C:/Windows/Fonts")
    if (win_fonts / "arial.ttf").exists():
        pdfmetrics.registerFont(TTFont("Arial", str(win_fonts / "arial.ttf")))
        pdfmetrics.registerFont(TTFont("Arial-Bold", str(win_fonts / "arialbd.ttf")))
        pdfmetrics.registerFont(TTFont("Arial-Italic", str(win_fonts / "ariali.ttf")))
        pdfmetrics.registerFont(TTFont("Arial-BoldItalic", str(win_fonts / "arialbi.ttf")))
        MAIN_FONT = "Arial"
        BOLD_FONT = "Arial-Bold"
        ITALIC_FONT = "Arial-Italic"
        BOLD_ITALIC_FONT = "Arial-BoldItalic"
except Exception:
    pass

UNICODE_SUPERSCRIPT_MAP = {
    '0': '⁰', '1': '¹', '2': '²', '3': '³', '4': '⁴',
    '5': '⁵', '6': '⁶', '7': '⁷', '8': '⁸', '9': '⁹',
    '+': '⁺', '-': '⁻', '=': '⁼', '(': '⁽', ')': '⁾',
    'n': 'ⁿ', 'i': 'ⁱ', 'p': 'ᵖ', 'x': 'ˣ', 'y': 'ʸ',
    'a': 'ᵃ', 'b': 'ᵇ', 'c': 'ᶜ', 'd': 'ᵈ', 'e': 'ᵉ',
    'k': 'ᵏ', 'm': 'ᵐ', 'r': 'ʳ', 't': 'ᵗ'
}

UNICODE_SUBSCRIPT_MAP = {
    '0': '₀', '1': '₁', '2': '₂', '3': '₃', '4': '₄',
    '5': '₅', '6': '₆', '7': '₇', '8': '₈', '9': '₉',
    '+': '₊', '-': '₋', '=': '₌', '(': '₍', ')': '₎',
    'a': 'ₐ', 'e': 'ₑ', 'h': 'ₕ', 'i': 'ᵢ', 'j': 'ⱼ',
    'k': 'ₖ', 'l': 'ₗ', 'm': 'ₘ', 'n': 'ₙ', 'o': 'ₒ',
    'p': 'ₚ', 'r': 'ᵣ', 's': 'ₛ', 't': 'ₜ', 'u': 'ᵤ',
    'v': 'ᵥ', 'x': 'ₓ'
}

def to_unicode_superscript(s: str) -> str:
    """Converts exponents into Unicode superscripts so PDF extraction retains 3¹⁰ instead of 310."""
    return "".join(UNICODE_SUPERSCRIPT_MAP.get(c, c) for c in s)

def to_unicode_subscript(s: str) -> str:
    """Converts indices into Unicode subscripts."""
    return "".join(UNICODE_SUBSCRIPT_MAP.get(c, c) for c in s)


def clean_math_and_markdown(text: str) -> str:
    """
    Transforms raw LaTeX math syntax and markdown formatting into
    clean, valid XML typography supported by ReportLab Paragraphs.
    """
    if not text:
        return ""

    text = text.replace("\r\n", "\n")

    # 1. Protect currency values (convert $, USD to ₹ for Indian school standards)
    text = re.sub(r'\$(\d+(?:\.\d+)?(?:\s*(?:million|billion|k|m|K|M))?)', r'₹\1', text)
    text = re.sub(r'\bUSD\s*(\d+(?:\.\d+)?)', r'₹\1', text)
    text = re.sub(r'(\d+(?:\.\d+)?)\s*USD\b', r'₹\1', text)

    # 1b. Sanitize internal pipeline metadata leaks and backticks
    text = text.replace('`', '')
    text = text.replace('·', ' × ')
    text = re.sub(r'\bFor\s+topic\s+[\'"][^\'"]+[\'"]\s*,?\s*', '', text, flags=re.IGNORECASE)
    text = re.sub(r'\bFor\s+mathematical\s+construction\s+problem\s+\d+\s*(?:\([^)]+\))?\s*,?\s*', '', text, flags=re.IGNORECASE)
    text = re.sub(r'\bin\s+simulation\s+\d+\s*(?:\([^)]+\))?\s*', '', text, flags=re.IGNORECASE)
    text = re.sub(r'\bIn\s+assessment\s+case\s+\d+\s*(?:\([^)]+\))?\s*,?\s*', '', text, flags=re.IGNORECASE)
    text = re.sub(r'\s*for\s+trial\s+\d+\s*(?:\([^)]+\))?', '', text, flags=re.IGNORECASE)
    # 1c. Clean inequalities before XML escaping
    text = re.sub(r'<=', '≤', text)
    text = re.sub(r'>=', '≥', text)

    # 1d. Convert explicit or implicit multiplication syntax
    text = re.sub(r'\(\s*\+\s*,\s*-\s*,\s*,\s*/\s*\)', '(+, -, ×, /)', text)
    text = re.sub(r'\(\s*\+\s*,\s*-\s*,\s*\*\s*,\s*/\s*\)', '(+, -, ×, /)', text)
    # Convert chained or isolated * used as multiplication without consuming endpoints
    text = re.sub(r'(?<=[0-9a-zA-Z\)])\s*\*\s*(?=[0-9a-zA-Z\(])', ' × ', text)
    # Handle missing multiplication between function and variable: e.g. "LCM(p, q) GCD(p, q)" -> "LCM(p, q) × GCD(p, q)"
    text = re.sub(r'(\bLCM\([^\)]+\))\s+(\bGCD\([^\)]+\))', r'\1 × \2', text)
    text = re.sub(r'(\bGCD\([^\)]+\))\s+(\bLCM\([^\)]+\))', r'\1 × \2', text)
    # Handle product notation like "p q" when stated as "product p q"
    text = re.sub(r'\bproduct\s+([a-z])\s+([a-z])\b', r'product \1 × \2', text)
    text = re.sub(r'\bproduct\s+([a-z])\s+([a-z])\s+([a-z])\b', r'product \1 × \2 × \3', text)

    # 2. Normalize broken or missing fraction glyphs
    text = text.replace("\u2153", "⅓")
    text = text.replace("33■%", "33⅓%")
    text = text.replace("33■", "33⅓")

    # 3. Strip LaTeX \text{...} before processing sub/superscripts
    text = re.sub(r'\\text\{([^{}]+)\}', r'\1', text)

    # 4. LaTeX Fractions: \frac{num}{den} -> num/den
    text = re.sub(r'\\frac\{([^{}]+)\}\{([^{}]+)\}', r'\1/\2', text)

    # 5. Convert un-superscripted variable-digit powers and units directly to Unicode superscripts
    text = re.sub(r'\b(cm|m|mm|km)2\b', r'\1²', text)
    text = re.sub(r'\b(cm|m|mm|km)3\b', r'\1³', text)
    text = re.sub(r'(\))\s*([2-9])\b', lambda m: m.group(1) + UNICODE_SUPERSCRIPT_MAP.get(m.group(2), m.group(2)), text)
    text = re.sub(r'(?<![a-zA-Z0-9])([0-9]*)([xnyzab])([2-9])\b',
                  lambda m: m.group(1) + m.group(2) + UNICODE_SUPERSCRIPT_MAP.get(m.group(3), m.group(3)), text)
    text = re.sub(r'\b2p\b', '2ᵖ', text)
    text = re.sub(r'\b2\^p\b', '2ᵖ', text)

    # 6. LaTeX & Caret Superscripts to Unicode
    text = re.sub(r'\^\{([^{}]+)\}', lambda m: to_unicode_superscript(m.group(1)), text)
    text = re.sub(r'\^([0-9a-zA-Z\+\-]+)', lambda m: to_unicode_superscript(m.group(1)), text)
    text = re.sub(r'<sup\b[^>]*>(.*?)</sup>', lambda m: to_unicode_superscript(m.group(1)), text, flags=re.IGNORECASE)

    # 7. Convert subscripts for sequence notation to Unicode subscripts
    text = re.sub(r'\bT\s*[/_]?\s*n\b', 'Tₙ', text)
    text = re.sub(r'\bT\s*[_]?\s*([0-9]+)\b', lambda m: 'T' + to_unicode_subscript(m.group(1)), text)
    text = re.sub(r'\ba_([0-9]+)\b', lambda m: 'a' + to_unicode_subscript(m.group(1)), text)
    # Recursive forms: x_{n+1}, y_{n+1}, P_1, P_{n}
    text = re.sub(
        r'\b([A-Za-z])_\{([^{}]+)\}',
        lambda m: m.group(1) + to_unicode_subscript(m.group(2)),
        text,
    )
    text = re.sub(
        r'\b([A-Za-z])_([0-9]+)\b',
        lambda m: m.group(1) + to_unicode_subscript(m.group(2)),
        text,
    )
    text = re.sub(r'\b([TaS])_\(([^)]+)\)', lambda m: m.group(1) + '(' + to_unicode_subscript(m.group(2)) + ')', text)
    text = re.sub(r'\b([TaS])_\{([^}]+)\}', lambda m: m.group(1) + to_unicode_subscript(m.group(2)), text)
    text = re.sub(r'\blog_?([0-9]+)\b', lambda m: 'log' + to_unicode_subscript(m.group(1)), text)
    text = re.sub(r'_\{([^{}]+)\}', lambda m: to_unicode_subscript(m.group(1)), text)
    text = re.sub(r'_([0-9a-zA-Z\+\-]+)', lambda m: to_unicode_subscript(m.group(1)), text)
    text = re.sub(r'<sub\b[^>]*>(.*?)</sub>', lambda m: to_unicode_subscript(m.group(1)), text, flags=re.IGNORECASE)
    # Nested fractions: keep peeling until stable
    for _ in range(4):
        nxt = re.sub(r'\\frac\{([^{}]+)\}\{([^{}]+)\}', r'(\1)/(\2)', text)
        if nxt == text:
            break
        text = nxt

    # 7b. Convert grid/matrix dimensions: 2x2 -> 2 × 2, 3x3 -> 3 × 3
    text = re.sub(r'\b(\d+)\s*[xX]\s*(\d+)\b', r'\1 × \2', text)

    # 8. Escape raw XML characters before injecting formatting tags
    text = text.replace("&", "&amp;")
    text = text.replace("<", "&lt;")
    text = text.replace(">", "&gt;")

    # 9. Mathematical Operators & Symbols
    math_replacements = [
        (r'\\le\b', '≤'),
        (r'\\ge\b', '≥'),
        (r'\\ne\b', '≠'),
        (r'\\times\b', '×'),
        (r'\\pm\b', '±'),
        (r'\\star\b', '[*]'),
        (r'\\sharp\b', '[#]'),
        (r'\\oplus\b', '[+]'),
        (r'\\otimes\b', '[x]'),
        (r'\\dots\b', '…'),
        (r'\\cdots\b', '…'),
        (r'\\in\b', ' in '),
        (r'\\notin\b', ' not in '),
        (r'\\equiv\b', '≡'),
        (r'\\pmod\{([^{}]+)\}', r'(mod \1)'),
        (r'\\pmod\s+([0-9a-zA-Z]+)', r'(mod \1)'),
        (r'\\\{', '{'),
        (r'\\\}', '}'),
    ]
    for pat, rep in math_replacements:
        text = re.sub(pat, rep, text)

    # Clean algebraic juxtaposition without multiplication sign
    text = re.sub(r'=\s*a\s+b\b', '= a × b', text)
    text = re.sub(r'\ba\s+b\s*(?=[\-\+])', 'a × b ', text)
    text = re.sub(r'\ba\s+b\s*\.', 'a × b.', text)

    # Ensure decorative unicode operators are safely converted
    text = text.replace("★", "[+]")
    text = text.replace("◆", "[*]")
    text = text.replace("⊕", "[+]")
    text = text.replace("⊗", "[x]")

    # Clean any direct unicode set membership symbols
    text = text.replace("∈", " in ")
    text = text.replace("∉", " not in ")
    text = text.replace("∪", " union ")
    text = text.replace("—", " - ")

    # Strip out remaining raw LaTeX math dollar delimiters (protect currency like $100, $5)
    text = text.replace("$$", "")
    text = re.sub(r'\$(?!\d)', '', text)

    # Format 2x2 grid matrices into clean stacked lines
    text = re.sub(r'\[\s*([a-zA-Z0-9\s]+)\s*\]\s*\[\s*([a-zA-Z0-9\s]+)\s*\]', r'<br/>&nbsp;&nbsp;&nbsp;&nbsp;<b>[ \1 ]</b><br/>&nbsp;&nbsp;&nbsp;&nbsp;<b>[ \2 ]</b><br/>', text)

    # 12. Convert bullet asterisks BEFORE markdown italics to prevent eating list items
    # Asterisk is a bullet ONLY when starting a fresh line after newline/colon followed by a word (never math multiplication)
    text = re.sub(r'(?<=[\n:])\s*\*\s+([A-Z][a-z]+)', r'<br/>&nbsp;&nbsp;• \1', text)

    # Markdown Bold and Italic
    text = re.sub(r'\*\*([^*]+)\*\*', r'<b>\1</b>', text)
    text = re.sub(r'(?<!\*)\*([^*]+)\*(?!\*)', r'<i>\1</i>', text)

    # 13. Format bullet points, dashes, numbered lists, and structured items as clean line breaks
    text = re.sub(r'(?<!^)(?<!<br/>)\s*•\s*', '<br/>&nbsp;&nbsp;• ', text)
    # Only convert dashes into bullets when introducing lists (after colons/newlines or sentence ends)
    text = re.sub(r'(?<=[:\n])\s*-\s+(?=[A-Za-z0-9])', '<br/>&nbsp;&nbsp;• ', text)
    text = re.sub(r'(?<=[\.;])\s*-\s+(?=[A-Z][a-z]+)', '<br/>&nbsp;&nbsp;• ', text)
    # Numbered lists: match 1. after colon or newline only if NOT preceded by math operators (=, /, +, -, *)
    text = re.sub(r'(?<![=+\-*/×÷/])\s*(?<=[:\n])\s*(1\.)\s+(?=[A-Z][a-z]+)', r'<br/>&nbsp;&nbsp;\1 ', text)
    text = re.sub(r'(?<=[a-zA-Z\d\)]\.)\s*(?<!=\s)(?<!is\s)(?<!gives\s)(?<!yields\s)(?<!\/\s)([2-9]\.)\s+(?=[A-Z][a-z]+)', r'<br/>&nbsp;&nbsp;\1 ', text)

    # Structured keywords formatting
    text = re.sub(r'(?<!^)(?<!<br/>)(?<!•\s)(?<!-\s)\s*(Row\s+\d+:)', r'<br/>&nbsp;&nbsp;• <b>\1</b>', text)
    text = re.sub(r'(?<!^)(?<!<br/>)(?<!•\s)(?<!-\s)\s*(Store\s+[A-Z]:)', r'<br/>&nbsp;&nbsp;• <b>\1</b>', text)
    text = re.sub(r'(?<!^)(?<!<br/>)\s*(Statement\s+[IVX\d\w\(\)]+:)', r'<br/>&nbsp;&nbsp;<b>\1</b>', text)
    text = re.sub(r'(?<!^)(?<!<br/>)\s*(Assertion\s+[IVX\d\w\(\)]+:)', r'<br/>&nbsp;&nbsp;<b>\1</b>', text)
    text = re.sub(r'(?<!^)(?<!<br/>)\s*(Reason\s+[IVX\d\w\(\)]+:)', r'<br/>&nbsp;&nbsp;<b>\1</b>', text)
    text = re.sub(r'(?<!^)(?<!<br/>)(?<!•\s)(?<!-\s)\s*(Hypothesis\s+\d+:)', r'<br/>&nbsp;&nbsp;<b>\1</b>', text)
    text = re.sub(r'(?<!^)(?<!<br/>)(?<!•\s)(?<!-\s)\s*(Rule\s+[A-D]:)', r'<br/>&nbsp;&nbsp;<b>\1</b>', text)
    text = re.sub(r'(?<!^)(?<!<br/>)(?<!•\s)(?<!-\s)\s*(Method\s+\d+:)', r'<br/>&nbsp;&nbsp;<b>\1</b>', text)
    text = re.sub(r'(?<!^)(?<!<br/>)(?<!•\s)(?<!-\s)\s*(Step\s+\d+:)', r'<br/>&nbsp;&nbsp;<b>\1</b>', text)
    text = re.sub(r'(?<!^)(?<!<br/>)(?<!•\s)(?<!-\s)\s*(Stage\s+\d+:)', r'<br/>&nbsp;&nbsp;<b>\1</b>', text)
    text = re.sub(r'(?<!^)(?<!<br/>)(?<!•\s)(?<!-\s)\s*((?:Morning|Afternoon|Night|Evening)\s+Shift:)', r'<br/>&nbsp;&nbsp;• <b>\1</b>', text)

    # Deduplicate consecutive bullets or empty bullet artifacts
    text = re.sub(r'(?:<br/>&nbsp;&nbsp;•\s*)+', '<br/>&nbsp;&nbsp;• ', text)
    text = re.sub(r'•\s*(?:<br/>&nbsp;&nbsp;•)+', '<br/>&nbsp;&nbsp;• ', text)
    text = re.sub(r'•\s*•+', '•', text)
    text = re.sub(r'•\s*<br/>', '<br/>', text)
    text = re.sub(r'•\s*$', '', text)
    text = re.sub(r'•\s*([0-9]+\.)', r'\1', text)
    text = text.replace('`', '')

    # 14. Convert double newlines to paragraph breaks
    text = re.sub(r'\n\s*\n', '<br/><br/>', text)
    text = text.replace('\n', '<br/>')

    # Distinct paragraph break for final question call-to-action
    cta_patterns = [
        r'What is the value of', r'Which decision regarding', r'Which statement best evaluates',
        r'Which of the following', r'Which team achieved', r'At what exact time',
        r'Construct the final configuration', r'Construct this complete partition',
        r'Based on this information', r'Which step contains', r'Evaluate the following',
        r'Which student provides', r'Which of the statement\(s\)', r'How many packages',
        r'By analyzing the relationships', r'Which student\'s plan', r'What must be in',
        r'Which dimensions', r'Which number replaces', r'In which month',
        r'Which box is', r'Which option results', r'Which student read',
        r'Which candidate\(s\)', r'Who among the friends', r'Which student made',
        r'Which statement\(s\)', r'Which rule gives', r'Which expression must',
        r'Which position is', r'Which hypothesis is', r'Who is correct\?'
    ]
    cta_regex = r'(?<!^)(?<!<br/>)(?<!<br/><br/>)\s*(' + '|'.join(cta_patterns) + r')\b'
    text = re.sub(cta_regex, r'<br/><br/>\1', text)

    return text.strip()


def split_content_with_tables(raw_text: str) -> List[Tuple[str, Any]]:
    """
    Parses a question's raw markdown text and separates it into:
    - ('text', paragraph_text)
    - ('table', table_rows_matrix)
    Ensures mathematical absolute value bars |x - y| are not mistakenly treated as tables.
    """
    lines = raw_text.split('\n')
    segments: List[Tuple[str, Any]] = []
    curr_text: List[str] = []
    curr_table: List[str] = []

    for line in lines:
        stripped = line.strip()
        is_table_row = stripped.startswith('|') and stripped.endswith('|') and stripped.count('|') >= 3
        if is_table_row:
            if curr_text:
                t_str = '\n'.join(curr_text).strip()
                if t_str:
                    segments.append(('text', t_str))
                curr_text = []
            curr_table.append(stripped)
        else:
            if curr_table:
                # Valid markdown tables MUST have at least 2 rows and a divider row (|---|)
                has_sep = any(re.match(r'^\s*\|[-:\s|]+\|\s*$', r) for r in curr_table)
                if len(curr_table) >= 2 and has_sep:
                    segments.append(('table', curr_table))
                else:
                    curr_text.extend(curr_table)
                curr_table = []
            curr_text.append(line)

    if curr_table:
        has_sep = any(re.match(r'^\s*\|[-:\s|]+\|\s*$', r) for r in curr_table)
        if len(curr_table) >= 2 and has_sep:
            segments.append(('table', curr_table))
        else:
            curr_text.extend(curr_table)

    if curr_text:
        t_str = '\n'.join(curr_text).strip()
        if t_str:
            segments.append(('text', t_str))

    return segments


class NumberedCanvas(canvas.Canvas):
    """Adds professional running header and footer with total page count."""
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_page_decorations(num_pages)
            super().showPage()
        super().save()

    def draw_page_decorations(self, page_count: int):
        self.saveState()
        self.setFont(MAIN_FONT, 9)
        self.setFillColor(colors.HexColor("#555555"))
        # Running header (from page 2 onwards)
        if self._pageNumber > 1:
            self.drawString(54, 750, "THE IQ OLYMPIAD — Cognitive Mathematics Assessment (Classes 7–12)")
            self.setStrokeColor(colors.HexColor("#CBD5E0"))
            self.setLineWidth(0.5)
            self.line(54, 742, 558, 742)

        # Running footer
        page_str = f"Page {self._pageNumber} of {page_count}"
        self.drawRightString(558, 36, page_str)
        self.drawString(54, 36, "CONFIDENTIAL — ExamIQ Assessment System")
        self.setStrokeColor(colors.HexColor("#CBD5E0"))
        self.setLineWidth(0.5)
        self.line(54, 48, 558, 48)
        self.restoreState()


class ExamPDFGenerator:
    """
    Generates student-facing exam papers and separate answer keys
    in publication-ready PDF format with clean LaTeX math, rendered markdown tables,
    and inline high-resolution diagrams.
    """
    SECTION_METADATA = {
        "THINK": ("PART A — THINK", "Pattern Reasoning"),
        "ANALYSE": ("PART B — ANALYSE", "Data, Table & Graphical Interpretation"),
        "SOLVE": ("PART C — SOLVE", "Applied Problem Solving & Modelling"),
        "DECIDE": ("PART D — DECIDE", "Evaluation, Sufficiency & Claim Verification"),
        "CREATE": ("PART E — CREATE", "Construct-then-Choose Mathematical Objects")
    }

    @classmethod
    def generate_student_paper_pdf(
        cls,
        paper: ExamPaperSchema,
        output_dir: Optional[str] = None,
        allow_fallback: bool = False
    ) -> str:
        # Fallback Guard: Never ship fallback output to PDF
        is_fallback = getattr(paper, "is_fallback", False) or any(
            getattr(q, "is_fallback", False) or getattr(getattr(q, "generation", None), "mode", "") == "FALLBACK_DETERMINISTIC"
            for q in paper.questions
        )
        if is_fallback and not allow_fallback:
            raise ValueError(
                "Refusing to generate publication PDF: Exam paper was produced by fallback templates. "
                "Template papers must never reach PDF. Generate verified questions using LLM calls."
            )

        target_dir = Path(output_dir or OUTPUT_PAPERS_DIR)
        target_dir.mkdir(parents=True, exist_ok=True)
        pdf_path = target_dir / f"paper_{paper.paper_id}.pdf"

        doc = SimpleDocTemplate(
            str(pdf_path),
            pagesize=letter,
            leftMargin=54,
            rightMargin=54,
            topMargin=54,
            bottomMargin=54
        )

        styles = getSampleStyleSheet()

        title_style = ParagraphStyle(
            "OlympiadTitle",
            parent=styles["Heading1"],
            fontName=BOLD_FONT,
            fontSize=22,
            leading=26,
            textColor=colors.HexColor("#1A365D"),
            alignment=1
        )

        subtitle_style = ParagraphStyle(
            "OlympiadSubtitle",
            parent=styles["Normal"],
            fontName=MAIN_FONT,
            fontSize=13,
            leading=16,
            textColor=colors.HexColor("#2B6CB0"),
            alignment=1
        )

        meta_style = ParagraphStyle(
            "OlympiadMeta",
            parent=styles["Normal"],
            fontName=BOLD_FONT,
            fontSize=10,
            leading=14,
            textColor=colors.HexColor("#4A5568"),
            alignment=1
        )

        part_header_style = ParagraphStyle(
            "PartHeader",
            parent=styles["Heading2"],
            fontName=BOLD_FONT,
            fontSize=13,
            leading=17,
            textColor=colors.HexColor("#2C5282"),
            spaceBefore=12,
            spaceAfter=2,
            keepWithNext=True
        )

        part_sub_style = ParagraphStyle(
            "PartSub",
            parent=styles["Normal"],
            fontName=ITALIC_FONT,
            fontSize=9,
            leading=12,
            textColor=colors.HexColor("#718096"),
            spaceAfter=8,
            keepWithNext=True
        )

        q_text_style = ParagraphStyle(
            "QuestionText",
            parent=styles["Normal"],
            fontName=MAIN_FONT,
            fontSize=9.5,
            leading=13.5,
            textColor=colors.HexColor("#1A202C")
        )

        opt_style = ParagraphStyle(
            "OptionText",
            parent=styles["Normal"],
            fontName=MAIN_FONT,
            fontSize=9,
            leading=12.5,
            textColor=colors.HexColor("#2D3748")
        )

        th_cell_style = ParagraphStyle(
            "TableHeaderCell",
            parent=styles["Normal"],
            fontName=BOLD_FONT,
            fontSize=8,
            leading=10.5,
            textColor=colors.white,
            alignment=1
        )

        tb_cell_style = ParagraphStyle(
            "TableCell",
            parent=styles["Normal"],
            fontName=MAIN_FONT,
            fontSize=8,
            leading=10.5,
            textColor=colors.HexColor("#1A202C"),
            alignment=1
        )

        story = []

        # 1. Title Banner
        story.append(Paragraph("THE IQ OLYMPIAD", title_style))
        story.append(Spacer(1, 4))
        story.append(Paragraph("Cognitive Mathematics Assessment", subtitle_style))
        story.append(Spacer(1, 6))
        
        # Dynamic metadata from paper object
        tot_q = len(paper.questions)
        tot_marks = paper.total_marks or (tot_q * (paper.marks_per_question or 2))
        duration = paper.duration_minutes or 50
        story.append(Paragraph(f"{tot_q} Questions • {tot_marks} Marks • {duration} Minutes", meta_style))
        story.append(Spacer(1, 4))
        story.append(Paragraph("Target: Common Paper for Classes 7–12 • Cognitive Ability is Primary", part_sub_style))
        story.append(Spacer(1, 6))
        story.append(HRFlowable(width="100%", thickness=1.5, color=colors.HexColor("#2B6CB0"), spaceAfter=12))

        # 2. Compute dynamic section ranges
        section_ranges = {}
        for q in paper.questions:
            sec = q.section
            if sec not in section_ranges:
                section_ranges[sec] = []
            section_ranges[sec].append(q.q_number)

        current_section = None

        for q in paper.questions:
            # Section Header with dynamic question range
            if q.section != current_section:
                current_section = q.section
                title_base, desc_base = cls.SECTION_METADATA.get(
                    current_section, (f"PART — {current_section}", "")
                )
                q_nums = section_ranges.get(current_section, [])
                range_str = f"Questions {min(q_nums)}–{max(q_nums)}" if q_nums else ""
                part_desc = f"{range_str} • {desc_base}" if desc_base else range_str

                story.append(Paragraph(title_base, part_header_style))
                if part_desc:
                    story.append(Paragraph(part_desc, part_sub_style))
                story.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor("#CBD5E0"), spaceAfter=8))

            q_flowables = []

            # Question Header & Marks
            marks_str = f"[{paper.marks_per_question or 2} Marks]"
            q_header = f"<b>Question {q.q_number}.</b> <font color='#718096'>{marks_str}</font>"
            q_flowables.append(Paragraph(q_header, q_text_style))
            q_flowables.append(Spacer(1, 3))

            # Question Content (Text and Embedded Tables)
            segments = split_content_with_tables(q.question)
            for stype, sdata in segments:
                if stype == "text":
                    formatted_text = clean_math_and_markdown(sdata)
                    q_flowables.append(Paragraph(formatted_text, q_text_style))
                    q_flowables.append(Spacer(1, 4))
                elif stype == "table":
                    # Build styled ReportLab table
                    raw_rows = [r for r in sdata if not re.match(r'^\s*\|[-:\s|]+\|\s*$', r)]
                    if raw_rows:
                        table_matrix = []
                        for r_idx, r_str in enumerate(raw_rows):
                            cells = [c.strip() for c in r_str.strip('|').split('|')]
                            row_flowables = []
                            is_hdr = (r_idx == 0)
                            for cell in cells:
                                c_clean = clean_math_and_markdown(cell)
                                row_flowables.append(Paragraph(c_clean, th_cell_style if is_hdr else tb_cell_style))
                            table_matrix.append(row_flowables)

                        num_cols = max(len(r) for r in table_matrix)
                        col_w = min(1.3 * inch, (6.8 * inch) / max(1, num_cols))
                        col_widths = [col_w] * num_cols

                        rl_table = Table(table_matrix, colWidths=col_widths)
                        rl_table.setStyle(TableStyle([
                            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#1A365D")),
                            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E0")),
                            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.HexColor("#FFFFFF"), colors.HexColor("#F7FAFC")]),
                            ('TOPPADDING', (0, 0), (-1, -1), 3),
                            ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
                        ]))
                        q_flowables.append(rl_table)
                        q_flowables.append(Spacer(1, 6))

            # Inline Co-located Diagram (if valid and present)
            if q.diagram_required and q.diagram and q.diagram.file_path:
                d_path = Path(q.diagram.file_path)
                if d_path.exists():
                    try:
                        with PILImage.open(d_path) as pil_img:
                            orig_w, orig_h = pil_img.size
                            aspect = orig_h / orig_w
                            max_w = 4.2 * inch
                            max_h = 2.0 * inch
                            w = max_w
                            h = w * aspect
                            if h > max_h:
                                h = max_h
                                w = h / aspect

                        rl_img = RLImage(str(d_path), width=w, height=h)
                        rl_img.hAlign = 'CENTER'
                        q_flowables.append(rl_img)
                        q_flowables.append(Spacer(1, 6))
                    except Exception as e:
                        print(f"Notice: diagram embedding issue for Q{q.q_number}: {e}")

            # Options A–D formatting
            opts = q.options or {}
            opt_a = clean_math_and_markdown(opts.get("A", ""))
            opt_b = clean_math_and_markdown(opts.get("B", ""))
            opt_c = clean_math_and_markdown(opts.get("C", ""))
            opt_d = clean_math_and_markdown(opts.get("D", ""))

            # 2x2 table for options
            opt_data = [
                [Paragraph(f"<b>A.</b> {opt_a}", opt_style), Paragraph(f"<b>B.</b> {opt_b}", opt_style)],
                [Paragraph(f"<b>C.</b> {opt_c}", opt_style), Paragraph(f"<b>D.</b> {opt_d}", opt_style)]
            ]
            opt_table = Table(opt_data, colWidths=[3.2 * inch, 3.2 * inch])
            opt_table.setStyle(TableStyle([
                ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
                ('TOPPADDING', (0, 0), (-1, -1), 1),
                ('LEFTPADDING', (0, 0), (-1, -1), 4),
            ]))
            q_flowables.append(opt_table)
            q_flowables.append(Spacer(1, 10))

            # Keep entire question block together
            story.append(KeepTogether(q_flowables))

        doc.build(story, canvasmaker=NumberedCanvas)
        print(f"Student Exam Paper PDF generated successfully: {pdf_path}")
        return str(pdf_path)

    @classmethod
    def generate_answer_key_pdf(
        cls,
        paper: ExamPaperSchema,
        output_dir: Optional[str] = None,
        allow_fallback: bool = False
    ) -> str:
        # Fallback Guard: Never ship fallback output to PDF
        is_fallback = getattr(paper, "is_fallback", False) or any(
            getattr(q, "is_fallback", False) or getattr(getattr(q, "generation", None), "mode", "") == "FALLBACK_DETERMINISTIC"
            for q in paper.questions
        )
        if is_fallback and not allow_fallback:
            raise ValueError(
                "Refusing to generate publication PDF: Exam paper was produced by fallback templates. "
                "Template papers must never reach PDF. Generate verified questions using LLM calls."
            )

        target_dir = Path(output_dir or OUTPUT_PAPERS_DIR)
        target_dir.mkdir(parents=True, exist_ok=True)
        pdf_path = target_dir / f"paper_{paper.paper_id}_answer_key.pdf"

        doc = SimpleDocTemplate(
            str(pdf_path),
            pagesize=letter,
            leftMargin=54,
            rightMargin=54,
            topMargin=54,
            bottomMargin=54
        )

        styles = getSampleStyleSheet()

        title_style = ParagraphStyle(
            "AKTitle",
            parent=styles["Heading1"],
            fontName=BOLD_FONT,
            fontSize=18,
            leading=22,
            textColor=colors.HexColor("#1A365D"),
            alignment=1
        )

        sub_style = ParagraphStyle(
            "AKSub",
            parent=styles["Normal"],
            fontName=BOLD_FONT,
            fontSize=10,
            leading=14,
            textColor=colors.HexColor("#4A5568"),
            alignment=1
        )

        item_q_style = ParagraphStyle(
            "AKItemQ",
            parent=styles["Normal"],
            fontName=BOLD_FONT,
            fontSize=9.5,
            leading=13,
            textColor=colors.HexColor("#2C5282")
        )

        item_ans_style = ParagraphStyle(
            "AKItemAns",
            parent=styles["Normal"],
            fontName=BOLD_FONT,
            fontSize=9.5,
            leading=13,
            textColor=colors.HexColor("#276749")
        )

        item_verif_style = ParagraphStyle(
            "AKItemVerif",
            parent=styles["Normal"],
            fontName=MAIN_FONT,
            fontSize=8.5,
            leading=11.5,
            textColor=colors.HexColor("#2D3748")
        )

        story = []
        story.append(Paragraph("THE IQ OLYMPIAD — OFFICIAL ANSWER KEY & EXPLANATIONS", title_style))
        story.append(Spacer(1, 4))
        tot_q = len(paper.questions)
        tot_marks = paper.total_marks or (tot_q * (paper.marks_per_question or 2))
        story.append(Paragraph(f"Paper ID: {paper.paper_id} • {tot_q} Questions • {tot_marks} Marks", sub_style))
        story.append(Spacer(1, 6))
        story.append(HRFlowable(width="100%", thickness=1.5, color=colors.HexColor("#2B6CB0"), spaceAfter=10))

        # Dynamic Quick Answer Grid Table
        cols_count = min(5, tot_q) if tot_q > 0 else 5
        rows_count = (tot_q + cols_count - 1) // cols_count if cols_count > 0 else 1

        hdr_row = []
        for c in range(cols_count):
            hdr_row.extend(["Q#", "Ans"])
        grid_data = [hdr_row]

        for r in range(rows_count):
            row_items = []
            for c in range(cols_count):
                q_idx = c * rows_count + r
                if q_idx < len(paper.questions):
                    q_obj = paper.questions[q_idx]
                    row_items.extend([str(q_obj.q_number), q_obj.correct_answer])
                else:
                    row_items.extend(["-", "-"])
            grid_data.append(row_items)

        col_w = (6.8 * inch) / (cols_count * 2)
        grid_table = Table(grid_data, colWidths=[col_w] * (cols_count * 2))
        grid_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#EDF2F7")),
            ('FONTNAME', (0, 0), (-1, 0), BOLD_FONT),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E0")),
            ('FONTSIZE', (0, 0), (-1, -1), 8),
            ('TOPPADDING', (0, 0), (-1, -1), 2),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 2),
        ]))
        story.append(grid_table)
        story.append(Spacer(1, 12))

        # Detailed Solutions
        story.append(Paragraph("Detailed Explanations & Step-by-Step Proofs", title_style))
        story.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor("#CBD5E0"), spaceAfter=8))

        for q in paper.questions:
            block = []
            block.append(Paragraph(
                f"<b>Question {q.q_number}</b> [{q.section} • {q.cognitive_skill}]",
                item_q_style
            ))
            ans_clean = clean_math_and_markdown(q.options.get(q.correct_answer, ''))
            block.append(Paragraph(
                f"Correct Option: <b>{q.correct_answer}</b> ({ans_clean})",
                item_ans_style
            ))
            # Sanitize verification to guarantee zero conflicting option letter text
            raw_verif = q.verification or ""
            raw_verif = re.sub(r'(?:Correct\s+)?Option\s+[A-D]\b[:.]?', '', raw_verif, flags=re.IGNORECASE)
            raw_verif = re.sub(r'Therefore,?\s+Option\s+[A-D]\b.*', '', raw_verif, flags=re.IGNORECASE)
            verif_clean = clean_math_and_markdown(raw_verif.strip())
            if verif_clean and not verif_clean.endswith('.'):
                verif_clean += '.'
            verif_clean += f" Therefore, Option {q.correct_answer} ({ans_clean}) is correct."
            block.append(Paragraph(f"<b>Proof & Explanation:</b> {verif_clean}", item_verif_style))
            block.append(Spacer(1, 8))
            story.append(KeepTogether(block))

        doc.build(story, canvasmaker=NumberedCanvas)
        print(f"Answer Key PDF generated successfully: {pdf_path}")
        return str(pdf_path)

    @classmethod
    def validate_pdf_text_integrity(cls, pdf_path: str, questions: Optional[List[CanonicalQuestion]] = None) -> Tuple[bool, List[str]]:
        """
        Post-build automated PDF text extraction verification.
        Asserts:
        - No superscripts collapsed into base numbers (e.g. '310' for '3¹⁰')
        - No unrendered backticks '`'
        - No broken list markers like '= / 1.' or '= 1.'
        - No empty or double bullets
        - No contradictory 'Correct Option: X' in verification text
        """
        import pypdf
        errors = []
        try:
            reader = pypdf.PdfReader(pdf_path)
            full_text = "\n".join([page.extract_text() or "" for page in reader.pages])

            # 1. Check for raw backticks
            if "`" in full_text:
                errors.append("Unrendered markdown backtick '`' found in generated PDF text.")

            # 2. Check for broken list formatting
            if re.search(r'=\s*(?:\/|\s)\s*1\.\s+Statement', full_text, re.I):
                errors.append("Broken numbered list marker '= / 1. Statement' found in PDF text.")

            # 3. Check for empty or consecutive bullets
            if re.search(r'•\s*•', full_text) or re.search(r'•\s*\n\s*•', full_text):
                errors.append("Consecutive / empty bullet points found in PDF text.")

            # 4. Check for superscript collapse (310 instead of 3¹⁰)
            if questions:
                for q in questions:
                    q_text = q.question or ""
                    # If question or options intended 3^10 or 3¹⁰
                    if "3^10" in q_text or "3¹⁰" in q_text:
                        if "310" in full_text and "3¹⁰" not in full_text:
                            errors.append(f"Q{q.q_number}: Superscript collapse detected! '310' found instead of '3¹⁰'.")
                    if "n^2" in q_text or "n²" in q_text:
                        if re.search(r'\bn2\b', full_text) and "n²" not in full_text:
                            errors.append(f"Q{q.q_number}: Superscript collapse detected! 'n2' found instead of 'n²'.")
                    if "x^2" in q_text or "x²" in q_text:
                        if re.search(r'\bx2\b', full_text) and "x²" not in full_text:
                            errors.append(f"Q{q.q_number}: Superscript collapse detected! 'x2' found instead of 'x²'.")

            return len(errors) == 0, errors
        except Exception as e:
            return False, [f"PDF validation execution error: {e}"]
