import re
import unicodedata
from typing import Tuple, List

class TextNormalizer:
    """
    Performs Step 2 (Text/Noise Cleaning) and Step 3 (Unicode & Formatting Normalization).
    Strict constraint: NEVER rewrite, paraphrase, simplify, or regenerate content.
    Only strips non-content exam boilerplate/watermarks and normalizes Unicode characters.
    """

    # Boilerplate patterns to strip (headers, footers, exam codes, roll numbers)
    BOILERPLATE_PATTERNS = [
        # Page numbers like "Page 14 of 45", "Page - 12", "- 15 -"
        re.compile(r'^\s*[-—–]?\s*Page\s*\d+\s*(?:of\s*\d+)?\s*[-—–]?\s*$', re.IGNORECASE | re.MULTILINE),
        re.compile(r'^\s*[-—–]\s*\d+\s*[-—–]\s*$', re.MULTILINE),
        # Test booklet codes and roll number blanks
        re.compile(r'Test\s*Booklet\s*Code\s*[:\-]?\s*[A-Z0-9]+', re.IGNORECASE),
        re.compile(r'Roll\s*No\.?\s*[:\-]?\s*(?:\[\s*\]|_|\s)+', re.IGNORECASE),
        re.compile(r'OMR\s*Sheet\s*No\.?\s*[:\-]?\s*(?:\[\s*\]|_|\s)+', re.IGNORECASE),
        re.compile(r'Name\s*of\s*the\s*Candidate\s*[:\-]?\s*(?:\[\s*\]|_)+', re.IGNORECASE),
        re.compile(r'Signature\s*of\s*the\s*Candidate\s*[:\-]?\s*(?:\[\s*\]|_)+', re.IGNORECASE),
        re.compile(r'Signature\s*of\s*Invigilator\s*[:\-]?\s*(?:\[\s*\]|_)+', re.IGNORECASE),
        # Recurring header watermarks
        re.compile(r'^\s*JAWAHAR\s+NAVODAYA\s+VIDYALAYA\s+ENTRANCE\s+(?:EXAM|TEST)\s*[-–—]?\s*\d*\s*$', re.IGNORECASE | re.MULTILINE),
        re.compile(r'^\s*NAVODAYA\s+VIDYALAYA\s+SAMITI\s*$', re.IGNORECASE | re.MULTILINE),
        re.compile(r'^\s*ENTRANCE\s+EXAM\s+SOLVED\s+PAPER\s*[-–—]?\s*\d*\s*$', re.IGNORECASE | re.MULTILINE),
        re.compile(r'^\s*SECTION\s*[-–—]\s*[I|V|X\d]+\s*$', re.IGNORECASE | re.MULTILINE),
    ]

    # Directional quotes and special characters mapping
    CHAR_REPLACEMENTS = {
        '\u201c': '"',  # Left double quotation mark
        '\u201d': '"',  # Right double quotation mark
        '\u2018': "'",  # Left single quotation mark
        '\u2019': "'",  # Right single quotation mark
        '\u201a': "'",  # Single low-9 quotation mark
        '\u201e': '"',  # Double low-9 quotation mark
        '\u00a0': ' ',  # Non-breaking space
        '\u200b': '',   # Zero-width space
        '\u200e': '',   # Left-to-right mark
        '\u200f': '',   # Right-to-left mark
        '\ufeff': '',   # Byte order mark
        '\r\n': '\n',   # Carriage return line feed
        '\r': '\n',     # Bare carriage return
    }

    def clean_and_normalize(self, text: str) -> Tuple[str, List[str]]:
        """
        Applies Unicode NFKC normalization, char standardization, and boilerplate stripping.
        Returns: (cleaned_text, list_of_applied_changes)
        """
        if not text or not isinstance(text, str):
            return "", []

        notes = []

        # 1. Unicode NFKC Normalization
        normalized = unicodedata.normalize('NFKC', text)

        # 2. Character replacements (straight quotes, zero-width chars, spaces)
        for old_char, new_char in self.CHAR_REPLACEMENTS.items():
            if old_char in normalized:
                normalized = normalized.replace(old_char, new_char)
                notes.append(f"Standardized char U+{ord(old_char):04X}")

        # 3. Strip non-printable control characters (preserving \n, \t)
        cleaned_chars = []
        for ch in normalized:
            if ch in ('\n', '\t') or not unicodedata.category(ch).startswith('C'):
                cleaned_chars.append(ch)
        normalized = "".join(cleaned_chars)

        # 4. Strip boilerplate headers/footers
        initial_len = len(normalized)
        for pattern in self.BOILERPLATE_PATTERNS:
            normalized = pattern.sub('', normalized)
        if len(normalized) < initial_len:
            notes.append("Stripped exam header/footer boilerplate")

        # 5. Collapse excessive empty newlines (more than 2 consecutive newlines)
        normalized = re.sub(r'\n{3,}', '\n\n', normalized).strip()

        return normalized, list(set(notes))
