import sys
import json
from pathlib import Path
from google import genai
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.config import GEMINI_API_KEY, GEMINI_FLASH_MODEL

def test_batch():
    client = genai.Client(api_key=GEMINI_API_KEY)
    prompt = """Generate 5 distinct original multiple-choice questions for cognitive mathematics olympiad (Classes 7-12).
Section: THINK (Pattern Reasoning).
Difficulty: Easy.
Format as JSON list with fields:
question (str), options (dict with A,B,C,D), correct_answer (str: A,B,C,D), verification (str with step-by-step math proof).
No programmer syntax, use simple everyday contexts, no USD (use ₹ if money)."""

    resp = client.models.generate_content(
        model=GEMINI_FLASH_MODEL,
        contents=prompt,
        config={"response_mime_type": "application/json", "temperature": 0.2}
    )
    items = json.loads(resp.text)
    print(f"Generated {len(items)} questions in one call!")
    for i, it in enumerate(items):
        q_txt = it.get("question", "")[:60]
        ans = it.get("correct_answer", "")
        print(f"Q{i+1}: {q_txt}... Ans: {ans}")

if __name__ == "__main__":
    test_batch()
