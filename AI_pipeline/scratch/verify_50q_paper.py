import pymupdf
import re

doc = pymupdf.open("D:/rag-model-exam-iq/output_papers/paper_45abbee930b545e6bfe035da.pdf")
print("Total pages in 50Q paper:", len(doc))

full_text = ""
for page in doc:
    full_text += page.get_text() + "\n"

# 1. Metadata leaks
leaks = re.findall(r'\b(?:trial \d+|simulation \d+|assessment case \d+|For topic)\b', full_text, re.IGNORECASE)
print("Metadata leaks found:", leaks)
assert len(leaks) == 0, f"Failed: Metadata leaks found: {leaks}"

# 2. Programmer syntax
prog_syntax = re.findall(r'\b\d+\s*\*\s*[a-zA-Z]\b', full_text)
print("Programmer syntax found:", prog_syntax)
assert len(prog_syntax) == 0, f"Failed: Programmer syntax found: {prog_syntax}"

# 3. Check sample questions
assert "A number pattern starts with 5 and increases by 7" in full_text
assert "Five cards show integers: three cards have odd numbers" in full_text
assert "A standard water pump can fill a reservoir in 6 hours" in full_text
assert "A rectangular garden has an integer perimeter of 24 meters" in full_text
assert "In a custom code system, two operations are defined" in full_text

print("\nALL 50-QUESTION PDF CHECKS PASSED PERFECTLY!")
