import json
import re
from pathlib import Path
from src.schemas.question import ExamPaperSchema, CanonicalQuestion, DiagramMetadata
from src.diagrams.generator import DiagramGenerator
from src.pdf.exam_pdf_generator import ExamPDFGenerator
from src.quality_gates.paper_validator import PaperLevelValidator

def rebalance_paper(paper: ExamPaperSchema):
    # Balanced letter targets for 15 questions: 4 A, 4 B, 4 C, 3 D
    balanced_letters = [
        "A", "B", "C", "D",
        "A", "B", "C", "D",
        "A", "B", "C", "D",
        "A", "B", "C"
    ]
    
    for i, q in enumerate(paper.questions):
        old_ans = q.correct_answer
        target_ans = balanced_letters[i]
        
        # Get correct answer text
        correct_val = q.options[old_ans]
        distractors = [val for k, val in sorted(q.options.items()) if k != old_ans]
        
        # Build new options dictionary
        new_options = {}
        for letter in ["A", "B", "C", "D"]:
            if letter == target_ans:
                new_options[letter] = correct_val
            else:
                new_options[letter] = distractors.pop(0)
        
        q.options = new_options
        q.correct_answer = target_ans
        
        # Update verification text
        if q.verification:
            # Replace references to option X with target_ans
            q.verification = re.sub(
                r'(option\s+)[A-D](\b)',
                rf'\g<1>{target_ans}\2',
                q.verification,
                flags=re.IGNORECASE
            )
            # Also catch patterns like "(Option X)" or "Option X is"
            q.verification = re.sub(
                r'(Choice\s+)[A-D](\b)',
                rf'\g<1>{target_ans}\2',
                q.verification,
                flags=re.IGNORECASE
            )

def run():
    paper_path = Path("D:/rag-model-exam-iq/output_papers/paper_61881522634a43ac82333a93.json")
    with open(paper_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    
    paper = ExamPaperSchema(**data)
    paper.duration_minutes = 35
    
    # -------------------------------------------------------------
    # 1. Fix Q4: Format as clean markdown table
    # -------------------------------------------------------------
    q4 = paper.questions[3]
    q4.question = (
        "The table below shows the number of Gold and Silver medals won by four school teams:\n\n"
        "| School Team | Gold Medals | Silver Medals |\n"
        "| :--- | :---: | :---: |\n"
        "| Team Alpha | 6 | 4 |\n"
        "| Team Beta | 3 | 8 |\n"
        "| Team Gamma | 5 | 5 |\n"
        "| Team Delta | 7 | 2 |\n\n"
        "Which team won strictly more Silver medals than Gold medals?"
    )
    q4.options = {
        "A": "Team Alpha",
        "B": "Team Beta",
        "C": "Team Gamma",
        "D": "Team Delta"
    }
    q4.correct_answer = "B"
    q4.verification = (
        "Step 1: Check each team's medals from the table:\n"
        "- Team Alpha: 6 Gold, 4 Silver (4 < 6)\n"
        "- Team Beta: 3 Gold, 8 Silver (8 > 3) -> Strictly more Silver than Gold\n"
        "- Team Gamma: 5 Gold, 5 Silver (5 = 5)\n"
        "- Team Delta: 7 Gold, 2 Silver (2 < 7)\n"
        "Step 2: Therefore, only Team Beta won strictly more Silver medals than Gold medals. Option B is correct."
    )

    # -------------------------------------------------------------
    # 2. Fix Q5: Ensure diagram generated from question's own data
    # -------------------------------------------------------------
    q5 = paper.questions[4]
    q5.question = (
        "The bar chart shows the number of books read by four students: "
        "Alice (8), Bob (12), Clara (5), and David (15).\n\n"
        "How many more books did Bob and David read combined than Alice and Clara read combined?"
    )
    q5.options = {
        "A": "12",
        "B": "14",
        "C": "16",
        "D": "27"
    }
    q5.correct_answer = "B"
    q5.verification = (
        "Step 1: Read values from the bar chart:\n"
        "Alice = 8, Bob = 12, Clara = 5, David = 15.\n"
        "Step 2: Combined total for Bob and David = 12 + 15 = 27 books.\n"
        "Step 3: Combined total for Alice and Clara = 8 + 5 = 13 books.\n"
        "Step 4: Difference = 27 - 13 = 14 books.\n"
        "Therefore, option B is correct."
    )
    if q5.diagram:
        q5.diagram.description = "A vertical bar chart showing the number of books read by four students: Alice (8), Bob (12), Clara (5), and David (15)."
        q5.diagram.labels = ["Alice", "Bob", "Clara", "David"]
        q5.diagram.spec = {
            "kind": "chart_bar",
            "data": {
                "categories": ["Alice", "Bob", "Clara", "David"],
                "values": [8, 12, 5, 15],
                "title": "Books Read by Students",
                "ylabel": "Number of Books"
            }
        }
        DiagramGenerator.generate_diagram("ANALYSE_005", q5.diagram)

    # -------------------------------------------------------------
    # 3. Fix Q6: Remove jargon and format moves in a structured table
    # -------------------------------------------------------------
    q6 = paper.questions[5]
    q6.question = (
        "A robot starts at point (1, 2) on a coordinate grid. It executes a sequence of 6 moves following the pattern shown in the table below:\n\n"
        "| Move Number | Direction | Distance Moved |\n"
        "| :---: | :---: | :---: |\n"
        "| Move 1 | Right | 2 units |\n"
        "| Move 2 | Up | 3 units |\n"
        "| Move 3 | Right | 4 units |\n"
        "| Move 4 | Up | 5 units |\n"
        "| Move 5 | Right | 6 units |\n"
        "| Move 6 | Up | 7 units |\n\n"
        "What are the coordinates (x, y) of the robot after completing all 6 moves?"
    )
    q6.options = {
        "A": "(13, 17)",
        "B": "(13, 15)",
        "C": "(11, 17)",
        "D": "(15, 17)"
    }
    q6.correct_answer = "A"
    q6.verification = (
        "Step 1: Track horizontal movements (x-coordinate):\n"
        "Initial x = 1.\n"
        "Move 1: +2 -> x = 3.\n"
        "Move 3: +4 -> x = 7.\n"
        "Move 5: +6 -> x = 13.\n"
        "Final x = 13.\n\n"
        "Step 2: Track vertical movements (y-coordinate):\n"
        "Initial y = 2.\n"
        "Move 2: +3 -> y = 5.\n"
        "Move 4: +5 -> y = 10.\n"
        "Move 6: +7 -> y = 17.\n"
        "Final y = 17.\n\n"
        "Step 3: Combine coordinates -> (13, 17). Option A is correct."
    )

    # -------------------------------------------------------------
    # 4. Fix Q10: Replace absurd distractor D with tempting wrong answer
    # -------------------------------------------------------------
    q10 = paper.questions[9]
    q10.question = (
        "A student claims: \"Multiplying any whole number by 5 always results in an even number.\"\n\n"
        "Which statement correctly evaluates this claim?"
    )
    q10.options = {
        "A": "The claim is correct because 5 is a prime number.",
        "B": "The claim is incorrect because 3 × 5 = 15, which is an odd number.",
        "C": "The claim is correct because all multiples of 5 end in 0.",
        "D": "The claim is correct because 5 × 2 = 10 is even."
    }
    q10.correct_answer = "B"
    q10.verification = (
        "Step 1: Evaluate the student's universal claim: 'Multiplying ANY whole number by 5 always results in an even number.'\n"
        "Step 2: To disprove a universal claim, a single counterexample is sufficient.\n"
        "Step 3: 3 × 5 = 15, which is an odd integer. This disproves the claim.\n"
        "Step 4: Distractor D is tempting because 5 × 2 = 10 is indeed even, but testing a single positive example does not prove a universal statement.\n"
        "Therefore, option B is correct."
    )

    # -------------------------------------------------------------
    # 5. Fix Q13: Replace custom unicode glyphs with clean [+] and [*]
    # -------------------------------------------------------------
    q13 = paper.questions[12]
    q13.question = (
        "In a custom code system, two operations are defined:\n"
        "• The symbol [+] represents addition (+)\n"
        "• The symbol [*] represents multiplication (×)\n\n"
        "Which of the following expressions evaluates to 18?"
    )
    q13.options = {
        "A": "(5 [+] 4) [*] 2",
        "B": "(5 [*] 4) [+] 2",
        "C": "(5 [+] 2) [*] 2",
        "D": "(5 [*] 2) [+] 4"
    }
    q13.correct_answer = "A"
    q13.verification = (
        "Step 1: Evaluate each option following standard order of operations inside parentheses:\n"
        "- Option A: (5 [+] 4) [*] 2 = (5 + 4) × 2 = 9 × 2 = 18.\n"
        "- Option B: (5 [*] 4) [+] 2 = (5 × 4) + 2 = 20 + 2 = 22.\n"
        "- Option C: (5 [+] 2) [*] 2 = (5 + 2) × 2 = 7 × 2 = 14.\n"
        "- Option D: (5 [*] 2) [+] 4 = (5 × 2) + 4 = 10 + 4 = 14.\n"
        "Step 2: Option A evaluates to 18. Therefore, option A is correct."
    )

    # -------------------------------------------------------------
    # 6. Fix Q14: Replace trivial question with 3x3 grid squares stretch problem
    # -------------------------------------------------------------
    q14 = paper.questions[13]
    q14.question = (
        "How many squares of any size are there in total on a standard 3-by-3 grid?"
    )
    q14.options = {
        "A": "9",
        "B": "10",
        "C": "13",
        "D": "14"
    }
    q14.correct_answer = "D"
    q14.verification = (
        "Step 1: Count 1×1 squares: There are 3 rows and 3 columns = 3 × 3 = 9 individual squares.\n"
        "Step 2: Count 2×2 squares: A 2×2 square can start at 2 possible horizontal positions and 2 vertical positions = 2 × 2 = 4 medium squares.\n"
        "Step 3: Count 3×3 squares: The entire grid forms 1 large square = 1 × 1 = 1 square.\n"
        "Step 4: Total number of squares = 9 + 4 + 1 = 14 squares.\n"
        "Therefore, option D is correct."
    )

    # -------------------------------------------------------------
    # 7. Rebalance answer choices across the paper to eliminate answer bias
    # -------------------------------------------------------------
    rebalance_paper(paper)
    
    # -------------------------------------------------------------
    # 8. Re-validate paper
    # -------------------------------------------------------------
    is_passed, report = PaperLevelValidator.validate_paper(paper)
    print("Paper Validation Status:", paper.validation_status)
    print("Answer Distribution:", report.get("answer_distribution"))
    print("Section Counts:", report.get("section_counts"))
    print("Errors:", report.get("errors"))
    
    # -------------------------------------------------------------
    # 9. Save JSON and generate PDFs
    # -------------------------------------------------------------
    with open(paper_path, "w", encoding="utf-8") as f:
        f.write(paper.model_dump_json(indent=2, by_alias=True))
    
    pdf_path = ExamPDFGenerator.generate_student_paper_pdf(paper)
    ak_path = ExamPDFGenerator.generate_answer_key_pdf(paper)
    print(f"Updated Student PDF: {pdf_path}")
    print(f"Updated Answer Key PDF: {ak_path}")

if __name__ == "__main__":
    run()
