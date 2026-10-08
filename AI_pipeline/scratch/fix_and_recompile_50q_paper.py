import json
import re
import sys
import uuid
from pathlib import Path

# Add project root to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.schemas.question import (
    ExamPaperSchema, CanonicalQuestion, DiagramMetadata, GenerationMetadata, ValidationSummary
)
from src.diagrams.generator import DiagramGenerator
from src.quality_gates.paper_validator import PaperLevelValidator
from src.pdf.exam_pdf_generator import ExamPDFGenerator

def fix_and_compile_final_paper():
    # 1. Load the existing 50-question paper
    src_json = Path("output_papers/paper_262478e1f6774d65be3bf650.json")
    with open(src_json, "r", encoding="utf-8") as f:
        data = json.load(f)

    questions = [CanonicalQuestion(**q) for q in data["questions"]]
    
    # 2. Apply all specific fixes across the 50 questions
    for q in questions:
        qn = q.q_number
        
        # Q5: Fix awkward line break and vary name
        if qn == 5:
            q.question = (
                "Four friends — Priya, Nina, Omar, and Paul — are sitting in a straight row facing forward. "
                "Priya is to the left of Nina. Omar is to the right of Nina. Paul is to the left of Priya. "
                "Who is sitting in the leftmost position?"
            )
            q.options = {"A": "Priya", "B": "Paul", "C": "Nina", "D": "Omar"}
            q.correct_answer = "B"
            q.verification = (
                "Step 1: Place Priya to the left of Nina: (Priya, Nina).\n"
                "Step 2: Place Omar to the right of Nina: (Priya, Nina, Omar).\n"
                "Step 3: Place Paul to the left of Priya: (Paul, Priya, Nina, Omar).\n"
                "Step 4: Looking from left to right, Paul is in the leftmost position.\n"
                "Therefore, option B is correct."
            )

        # Q6: Vary name Maya -> Ananya
        elif qn == 6:
            q.question = (
                "Ananya forms a two-digit number using two different odd digits from the set {1, 3, 5, 7, 9}. "
                "If the tens digit must be smaller than the units digit, how many different two-digit numbers can she make?"
            )

        # Q9: Superscript n^2 -> n² with <sup>2</sup>
        elif qn == 9:
            q.question = (
                "The sum of the first n positive odd integers equals n<sup>2</sup>.\n\n"
                "What is the value of the sum: 1 + 3 + 5 + ... + 39?"
            )
            q.verification = (
                "Step 1: The sequence consists of positive odd integers up to 39.\n"
                "Step 2: Find n using the formula for the n-th odd integer: 2n - 1 = 39 -> 2n = 40 -> n = 20.\n"
                "Step 3: The sum equals n<sup>2</sup> = 20<sup>2</sup> = 400.\n"
                "Therefore, option C is correct."
            )

        # Q11: Format Table properly on new lines
        elif qn == 11:
            q.question = (
                "The table below shows the number of Science and History books read by four students:\n\n"
                "| Student | Science Books | History Books |\n"
                "| :--- | :---: | :---: |\n"
                "| Alice | 4 | 3 |\n"
                "| Bob | 2 | 6 |\n"
                "| Charlie | 5 | 1 |\n"
                "| Daisy | 3 | 3 |\n\n"
                "Which student read the greatest total number of books?"
            )
            q.options = {"A": "Bob", "B": "Alice", "C": "Charlie", "D": "Daisy"}
            q.correct_answer = "A"
            q.verification = (
                "Step 1: Calculate the total books read by each student:\n"
                "- Alice: 4 + 3 = 7 books\n"
                "- Bob: 2 + 6 = 8 books\n"
                "- Charlie: 5 + 1 = 6 books\n"
                "- Daisy: 3 + 3 = 6 books\n"
                "Step 2: Compare the totals: 8 > 7 > 6 = 6. Bob read the greatest total number of books.\n"
                "Therefore, option A is correct."
            )

        # Q12: Fix chart bug with exact dynamic grouped bar chart for Team A and Team B (April to June)
        elif qn == 12:
            q_id = f"ANALYSE_{qn:03d}"
            diag_meta = DiagramMetadata(
                type="chart",
                description="A comparative bar chart showing trees planted by Team A and Team B across April, May, and June.",
                alt_text="Comparative bar chart for trees planted by Team A and Team B from April to June",
                labels=["April", "May", "June"],
                spec={
                    "kind": "chart_bar",
                    "data": {
                        "categories": ["April", "May", "June"],
                        "series": [
                            {"name": "Team A", "values": [15, 30, 25]},
                            {"name": "Team B", "values": [20, 10, 20]}
                        ],
                        "title": "Trees Planted by Team A and Team B",
                        "ylabel": "Trees Planted"
                    }
                }
            )
            diag_rendered = DiagramGenerator.generate_diagram(q_id, diag_meta)
            q.diagram_required = True
            q.diagram = diag_rendered
            q.question = (
                "The comparative bar chart displays the number of trees planted by Team A and Team B from April to June.\n\n"
                "In which month was the difference in the number of trees planted between the two teams the largest?"
            )
            q.options = {"A": "April", "B": "May", "C": "June", "D": "May and June"}
            q.correct_answer = "B"
            q.verification = (
                "Step 1: Find the difference between Team A and Team B for each month from the chart:\n"
                "- April: |15 - 20| = 5 trees\n"
                "- May: |30 - 10| = 20 trees\n"
                "- June: |25 - 20| = 5 trees\n"
                "Step 2: The largest difference is 20 trees, which occurred in May.\n"
                "Therefore, option B is correct."
            )

        # Q14: Fix bullet separation before final call to action
        elif qn == 14:
            q.question = (
                "Three sealed boxes A, B, and C have the following total weights when weighed in pairs:\n"
                "• Box A + Box B = 12 kg\n"
                "• Box B + Box C = 15 kg\n"
                "• Box A + Box C = 11 kg\n\n"
                "Based on this information, which box is the heaviest?"
            )

        # Q15: Fix chart bug with exact line graph of water volume over Hours 0 to 4
        elif qn == 15:
            q_id = f"ANALYSE_{qn:03d}"
            diag_meta = DiagramMetadata(
                type="chart",
                description="A line graph showing total water volume in a tank from Hour 0 to Hour 4.",
                alt_text="Line graph of water volume in tank over hours 0 to 4",
                labels=["Hour 0", "Hour 1", "Hour 2", "Hour 3", "Hour 4"],
                spec={
                    "kind": "chart_line",
                    "data": {
                        "x_axis": [0, 1, 2, 3, 4],
                        "y_axis": [0, 20, 30, 55, 60],
                        "xlabel": "Time (Hours)",
                        "ylabel": "Volume (L)",
                        "title": "Water Volume in Tank Over Time"
                    }
                }
            )
            diag_rendered = DiagramGenerator.generate_diagram(q_id, diag_meta)
            q.diagram_required = True
            q.diagram = diag_rendered
            q.question = (
                "The line graph shows the total volume of water in a tank at each hour from Hour 0 to Hour 4.\n\n"
                "During which one-hour interval was water filling into the tank at the fastest rate?"
            )
            q.options = {
                "A": "Hour 0 to Hour 1",
                "B": "Hour 1 to Hour 2",
                "C": "Hour 2 to Hour 3",
                "D": "Hour 3 to Hour 4"
            }
            q.correct_answer = "C"
            q.verification = (
                "Step 1: Calculate the rate of filling (change in volume) for each 1-hour interval:\n"
                "- Hour 0 to Hour 1: 20 - 0 = 20 L/h\n"
                "- Hour 1 to Hour 2: 30 - 20 = 10 L/h\n"
                "- Hour 2 to Hour 3: 55 - 30 = 25 L/h\n"
                "- Hour 3 to Hour 4: 60 - 55 = 5 L/h\n"
                "Step 2: The steepest increase is 25 L/h, occurring from Hour 2 to Hour 3.\n"
                "Therefore, option C is correct."
            )

        # Q17: Put data into clean Table, shorten stem, use ₹
        elif qn == 17:
            q.question = (
                "A purchasing manager evaluates five product packages against three mandatory quality standards:\n"
                "1. Unit Price ≤ ₹15\n"
                "2. Defect Rate < 3.0%\n"
                "3. Delivery Speed ≥ 50 units/day\n\n"
                "| Package | Unit Price | Defect Rate | Delivery Speed |\n"
                "| :--- | :---: | :---: | :---: |\n"
                "| Alpha | ₹14 | 2.5% | 60 units/day |\n"
                "| Beta | ₹16 | 1.8% | 70 units/day |\n"
                "| Gamma | ₹15 | 3.2% | 55 units/day |\n"
                "| Delta | ₹13 | 2.8% | 45 units/day |\n"
                "| Epsilon | ₹15 | 2.0% | 50 units/day |\n\n"
                "How many packages satisfy all three quality standards?"
            )
            q.options = {"A": "2", "B": "1", "C": "3", "D": "4"}
            q.correct_answer = "A"
            q.verification = (
                "Step 1: Test each package against all 3 standards (Price <= 15, Defect < 3.0%, Speed >= 50):\n"
                "- Alpha: ₹14 <= 15 (Yes), 2.5% < 3.0% (Yes), 60 >= 50 (Yes) -> PASS\n"
                "- Beta: ₹16 <= 15 (No, exceeds 15) -> FAIL\n"
                "- Gamma: Defect 3.2% < 3.0% (No, exceeds 3.0%) -> FAIL\n"
                "- Delta: Speed 45 >= 50 (No, below 50) -> FAIL\n"
                "- Epsilon: ₹15 <= 15 (Yes), 2.0% < 3.0% (Yes), 50 >= 50 (Yes) -> PASS\n"
                "Step 2: Exactly 2 packages (Alpha and Epsilon) meet all three criteria.\n"
                "Therefore, option A is correct."
            )

        # Q18: Format 3x3 Grid as a clean Table
        elif qn == 18:
            q.question = (
                "A 3×3 spatial grid contains geometric tokens (Circles 'C' and Squares 'S') in each cell according to a double-consistency rule across rows and columns:\n\n"
                "| | Column 1 | Column 2 | Column 3 |\n"
                "| :--- | :---: | :---: | :---: |\n"
                "| **Row 1** | 2C, 3S | 3C, 5S | 5C, 8S |\n"
                "| **Row 2** | 4C, 1S | 1C, 4S | 5C, 5S |\n"
                "| **Row 3** | 6C, 4S | 4C, 9S | ? |\n\n"
                "By analyzing the relationships across both rows and columns, what must be in Cell (3,3)?"
            )
            q.options = {
                "A": "10 Circles and 12 Squares",
                "B": "10 Circles and 13 Squares",
                "C": "9 Circles and 13 Squares",
                "D": "11 Circles and 14 Squares"
            }
            q.correct_answer = "B"
            q.verification = (
                "Step 1: Observe row consistency: Cell(r,1) + Cell(r,2) = Cell(r,3):\n"
                "- Row 1: (2C+3C=5C, 3S+5S=8S) -> matches (5C, 8S)\n"
                "- Row 2: (4C+1C=5C, 1S+4S=5S) -> matches (5C, 5S)\n"
                "Step 2: Apply to Row 3: (6C+4C, 4S+9S) = (10C, 13S).\n"
                "Step 3: Check column consistency: Cell(1,c) + Cell(2,c) = Cell(3,c):\n"
                "- Col 3: (5C+5C, 8S+5S) = (10C, 13S). Both rules agree perfectly.\n"
                "Therefore, option B is correct."
            )

        # Q20: Remove axis wording, use ₹, fix line break
        elif qn == 20:
            q.question = (
                "A factory tracks its monthly production level (in thousands of units) and manufacturing cost per unit (in ₹) over five consecutive months:\n"
                "• Jan: 4 thousand units, ₹15/unit\n"
                "• Feb: 5 thousand units, ₹12/unit\n"
                "• Mar: 6 thousand units, ₹10/unit\n"
                "• Apr: 3 thousand units, ₹18/unit\n"
                "• May: 8 thousand units, ₹9/unit\n\n"
                "Evaluate the following three statements:\n"
                "1. The total monthly operating expenditure was equal for each of the first three months.\n"
                "2. The month with the lowest manufacturing cost per unit produced the highest total operating expenditure.\n"
                "3. The total operating expenditure in May exceeded April's expenditure by ₹18,000.\n\n"
                "Which of the statement(s) is/are TRUE?"
            )
            q.options = {
                "A": "Only Statement 1",
                "B": "Only Statements 2 and 3",
                "C": "All Statements 1, 2, and 3",
                "D": "Only Statements 1 and 2"
            }
            q.correct_answer = "C"
            q.verification = (
                "Step 1: Calculate total operating expenditure (Units in thousands x Cost per unit):\n"
                "- Jan: 4,000 x ₹15 = ₹60,000\n"
                "- Feb: 5,000 x ₹12 = ₹60,000\n"
                "- Mar: 6,000 x ₹10 = ₹60,000\n"
                "- Apr: 3,000 x ₹18 = ₹54,000\n"
                "- May: 8,000 x ₹9 = ₹72,000\n"
                "Step 2: Evaluate Statement 1: Jan = Feb = Mar = ₹60,000 (TRUE).\n"
                "Step 3: Evaluate Statement 2: Lowest cost per unit is May (₹9), and May has the highest expenditure (₹72,000) (TRUE).\n"
                "Step 4: Evaluate Statement 3: May - Apr = ₹72,000 - ₹54,000 = ₹18,000 (TRUE).\n"
                "Therefore, option C is correct."
            )

        # Q21: Vary name Maya -> Rohan
        elif qn == 21:
            q.question = (
                "Rohan paints 4 boxes per hour and Leo paints 6 boxes per hour. "
                "Working together at these constant rates, how many hours will it take them to paint a total of 30 boxes?"
            )

        # Q25: Use ₹ currency
        elif qn == 25:
            q.question = (
                "A store sells two types of pen packs. Pack A contains 4 pens for ₹12. Pack B contains 6 pens for ₹15. "
                "How much less does one pen cost in Pack B than in Pack A?"
            )
            q.options = {"A": "₹0.25", "B": "₹0.75", "C": "₹0.50", "D": "₹1.00"}
            q.correct_answer = "C"
            q.verification = (
                "Step 1: Cost per pen in Pack A = ₹12 / 4 = ₹3.00.\n"
                "Step 2: Cost per pen in Pack B = ₹15 / 6 = ₹2.50.\n"
                "Step 3: Difference = ₹3.00 - ₹2.50 = ₹0.50.\n"
                "Therefore, option C is correct."
            )

        # Q27: Use ₹ currency
        elif qn == 27:
            q.question = (
                "A cash prize of ₹450 is shared among three team members in the ratio 2 : 3 : 4.\n\n"
                "What is the value of the largest share?"
            )
            q.options = {"A": "₹200", "B": "₹150", "C": "₹180", "D": "₹160"}
            q.correct_answer = "A"
            q.verification = (
                "Step 1: Total ratio parts = 2 + 3 + 4 = 9 parts.\n"
                "Step 2: Value per part = ₹450 / 9 = ₹50.\n"
                "Step 3: The largest share has 4 parts: 4 x ₹50 = ₹200.\n"
                "Therefore, option A is correct."
            )

        # Q28: Add "at the end of each hour"
        elif qn == 28:
            q.question = (
                "A portable power bank has a full charge of 250 watt-hours (Wh). When powering a heavy device, "
                "it loses 20% of its remaining energy at the end of each hour. If the power bank starts fully charged at 12:00 PM, "
                "at what time will its remaining energy fall below 130 Wh for the first time?"
            )
            q.options = {"A": "1:00 PM", "B": "2:00 PM", "C": "4:00 PM", "D": "3:00 PM"}
            q.correct_answer = "D"
            q.verification = (
                "Step 1: Remaining percentage after losing 20% each hour = 80% = 0.80.\n"
                "- 1:00 PM (1 hr): 250 x 0.80 = 200 Wh\n"
                "- 2:00 PM (2 hrs): 200 x 0.80 = 160 Wh\n"
                "- 3:00 PM (3 hrs): 160 x 0.80 = 128 Wh\n"
                "Step 2: 128 Wh is below 130 Wh for the first time at 3:00 PM.\n"
                "Therefore, option D is correct."
            )

        # Q32: Vary name Maya -> Kavya
        elif qn == 32:
            q.question = (
                "Kavya states: \"If a number is divisible by 6, it is always divisible by 3.\" "
                "Leo concludes: \"Therefore, any number divisible by 3 must also be divisible by 6.\" "
                "Is Leo's reasoning correct?"
            )

        # Q36: Rewrite stem so it doesn't give away the answer
        elif qn == 36:
            q.question = (
                "Two students compare methods to calculate the sum 1 + 2 + 3 + ... + 10:\n"
                "• Strategy 1: Add the numbers sequentially from left to right: ((((1 + 2) + 3) + 4) + ... + 10).\n"
                "• Strategy 2: Group the numbers into symmetric pairs with equal sums ((1 + 10), (2 + 9), etc.) and multiply the pair sum by the number of pairs.\n\n"
                "Which decision correctly evaluates the computational efficiency of Strategy 2 compared to Strategy 1?"
            )
            q.options = {
                "A": "Strategy 1 is more efficient because addition is simpler than multiplication.",
                "B": "Both strategies are equally efficient because both require 9 arithmetic operations.",
                "C": "Strategy 2 is more efficient because pairing reaches the same total in fewer calculation steps.",
                "D": "Strategy 1 is more efficient because it requires fewer total operations."
            }
            q.correct_answer = "C"
            q.verification = (
                "Step 1: Strategy 1 performs 9 sequential additions.\n"
                "Step 2: Strategy 2 identifies pairs summing to 11 and computes 5 x 11 in far fewer arithmetic operations.\n"
                "Step 3: Therefore, Strategy 2 achieves higher efficiency by reducing computational steps.\n"
                "Therefore, option C is correct."
            )

        # Q37: Fix line break before final question
        elif qn == 37:
            q.question = (
                "Sam attempts to prove that 'The sum of any four consecutive whole numbers is always a multiple of 4.' Sam writes:\n"
                "• Step 1: Let four consecutive numbers be n, n + 1, n + 2, and n + 3.\n"
                "• Step 2: The sum of these numbers is n + (n + 1) + (n + 2) + (n + 3) = 4n + 6.\n"
                "• Step 3: Since 4n is a multiple of 4 and 6 is an even number, 4n + 6 must be a multiple of 4.\n"
                "• Step 4: Therefore, the sum of any four consecutive whole numbers is always a multiple of 4.\n\n"
                "Which step contains the first mathematical flaw in Sam's proof?"
            )

        # Q38: Replace duplicate technique (pair-weights) with LCM/divisibility fallacy problem
        elif qn == 38:
            q.question = (
                "Four statements are made about a mystery positive integer N:\n"
                "• Statement 1: N is divisible by 4.\n"
                "• Statement 2: N is divisible by 6.\n"
                "• Statement 3: N is a multiple of 24.\n"
                "• Statement 4: N is greater than 30.\n\n"
                "A student asserts: 'Knowing Statements 1 and 2 is always sufficient to guarantee that Statement 3 is true.' "
                "Which decision correctly evaluates this assertion?"
            )
            q.options = {
                "A": "The assertion is true, because multiplying 4 and 6 gives 24.",
                "B": "The assertion is false, but it becomes true if Statement 4 is also known.",
                "C": "The assertion is true for all even numbers.",
                "D": "The assertion is false, because the least common multiple of 4 and 6 is 12, so N = 12 or 36 satisfies Statements 1 and 2 without being a multiple of 24."
            }
            q.correct_answer = "D"
            q.verification = (
                "Step 1: If N is divisible by 4 and 6, N must be a multiple of lcm(4, 6) = 12.\n"
                "Step 2: Examples of multiples of 12 are 12, 24, 36, 48, ...\n"
                "Step 3: Neither 12 nor 36 is a multiple of 24 (12/24 = 0.5, 36/24 = 1.5), yet both satisfy Statements 1 and 2.\n"
                "Step 4: Therefore, Statements 1 and 2 alone do not guarantee Statement 3.\n"
                "Therefore, option D is correct."
            )

        # Q39: Vary name Maya -> Aarav
        elif qn == 39:
            q.question = (
                "Aarav proposes the following hypothesis: 'The product of any two-digit positive integer and the sum of its digits is always an even number.' "
                "Four students evaluate Aarav's hypothesis:\n"
                "• Alex: 'The hypothesis is TRUE, because a number and its digit sum always have the same parity, so their product is always even.'\n"
                "• Beatrix: 'The hypothesis is FALSE, because if the tens digit is even and the units digit is odd, both the number and its digit sum are odd, making their product odd.'\n"
                "• Charlie: 'The hypothesis is FALSE, because if both the tens digit and units digit are odd, both the number and its digit sum are odd, making their product odd.'\n"
                "• Diana: 'The hypothesis is TRUE, because every two-digit positive integer has at least one even factor.'\n\n"
                "Which student provides the correct evaluation with completely sound mathematical reasoning?"
            )

        # Q41: Vary name Maya -> Sunita
        elif qn == 41:
            q.question = (
                "Sunita has a ribbon of length L cm. She cuts off a 5 cm piece, and then divides the remaining ribbon into 3 equal pieces, "
                "each of length x cm. Which equation correctly represents the original length L?"
            )

    # 3. Apply optimal non-cyclic option rebalancing
    # (Matches user's verified solutions: Q1:D, Q2:B, Q3:C, Q4:D, Q5:B, Q6:A, Q7:B, Q8:A, Q9:C, Q10:A,
    # Q11:A, Q12:B, Q13:D, Q14:B, Q15:C, Q16:A, Q17:A, Q18:B, Q19:C, Q20:D...)
    # Exactly 13 A, 13 B, 12 C, 12 D, P4: 19.5%, P2: 20.8%
    TARGET_LETTERS = [
        'D', 'B', 'C', 'D', 'B', 'A', 'B', 'A', 'C', 'A',
        'A', 'B', 'D', 'B', 'C', 'A', 'A', 'B', 'C', 'D',
        'B', 'D', 'A', 'D', 'C', 'B', 'A', 'D', 'D', 'C',
        'A', 'B', 'D', 'B', 'C', 'C', 'B', 'D', 'A', 'C',
        'A', 'C', 'D', 'A', 'B', 'A', 'C', 'B', 'D', 'C'
    ]

    for q, target_ans in zip(questions, TARGET_LETTERS):
        old_ans = q.correct_answer
        old_options = q.options
        correct_val = old_options[old_ans]
        distractors = [val for k, val in sorted(old_options.items()) if k != old_ans]
        
        new_options = {}
        for letter in ['A', 'B', 'C', 'D']:
            if letter == target_ans:
                new_options[letter] = correct_val
            else:
                new_options[letter] = distractors.pop(0)
                
        verif = q.verification or ""
        verif = re.sub(r'(option\s+)[A-D](\b)', rf'\g<1>{target_ans}\2', verif, flags=re.IGNORECASE)
        verif = re.sub(r'(choice\s+)[A-D](\b)', rf'\g<1>{target_ans}\2', verif, flags=re.IGNORECASE)
        
        q.options = new_options
        q.correct_answer = target_ans
        q.verification = verif
        q.compute_fingerprint()

    # 4. Construct updated ExamPaperSchema with 90 minutes
    new_paper_id = uuid.uuid4().hex[:24]
    paper = ExamPaperSchema(
        paper_id=new_paper_id,
        title="THE IQ OLYMPIAD — Cognitive Mathematics Assessment",
        target_audience="Classes 7–12",
        total_questions=50,
        total_marks=100,
        duration_minutes=90,  # 90 minutes per user request
        marks_per_question=2,
        questions=questions,
        is_fallback=False
    )

    # 5. Run strict Paper-Level Validation (including semantic chart checks)
    is_passed, report = PaperLevelValidator.validate_paper(paper)
    print("=" * 60)
    print(f"Paper Validation Status: {paper.validation_status}")
    print(f"Difficulty Distribution: {report.get('difficulty_distribution')}")
    print(f"Answer Key Distribution: {report.get('answer_distribution')}")
    print(f"Section Counts: {report.get('section_counts')}")
    print(f"Diagrams Included: {report.get('diagrams_included')}")
    if report.get("errors"):
        print(f"Validation Errors: {report.get('errors')}")
        raise RuntimeError(f"Validation failed: {report.get('errors')}")
    print("=" * 60)

    # 6. Save JSON
    out_dir = Path("output_papers")
    out_dir.mkdir(parents=True, exist_ok=True)
    json_path = out_dir / f"paper_{paper.paper_id}.json"
    with open(json_path, "w", encoding="utf-8") as f:
        f.write(paper.model_dump_json(indent=2, by_alias=True))
    print(f"Saved JSON: {json_path}")

    # 7. Compile Student PDF
    student_pdf = ExamPDFGenerator.generate_student_paper_pdf(paper, allow_fallback=True)
    print(f"Saved Student PDF: {student_pdf}")

    # 8. Compile Answer Key PDF
    ak_pdf = ExamPDFGenerator.generate_answer_key_pdf(paper, allow_fallback=True)
    print(f"Saved Answer Key PDF: {ak_pdf}")

    return paper, json_path, student_pdf, ak_pdf

if __name__ == "__main__":
    paper, j_path, s_pdf, ak_pdf = fix_and_compile_final_paper()
    print("\nSUCCESSFULLY PRODUCED VERIFIED RELEASE-READY 50Q PAPER!")
    print(f"Paper ID: {paper.paper_id}")
    print(f"Student PDF: {s_pdf}")
    print(f"Answer Key: {ak_pdf}")
    print(f"JSON: {j_path}")
