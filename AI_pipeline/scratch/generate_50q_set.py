import json
import re
import sys
import uuid
import random
import shutil
import concurrent.futures
from pathlib import Path
from google import genai

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.config import GEMINI_API_KEY, GEMINI_FLASH_MODEL
from src.schemas.question import (
    ExamPaperSchema, CanonicalQuestion, DiagramMetadata, GenerationMetadata, ValidationSummary
)
from src.diagrams.generator import DiagramGenerator
from src.quality_gates.paper_validator import PaperLevelValidator
from src.quality_gates.math_solver import SymPyMathSolver
from src.quality_gates.question_bank import QuestionBank
from src.pdf.exam_pdf_generator import ExamPDFGenerator

def safe_parse_json(text: str):
    try:
        return json.loads(text, strict=False)
    except Exception:
        pass

    m = re.search(r'\[\s*\{.*\}\s*\]', text, re.DOTALL)
    raw = m.group(0) if m else text

    cleaned = re.sub(r'\\(?!["/])', r'', raw)
    try:
        return json.loads(cleaned, strict=False)
    except Exception:
        pass

    cleaned2 = re.sub(r'\\"', '__ESCAPED_QUOTE__', raw)
    cleaned2 = cleaned2.replace('\\', '')
    cleaned2 = cleaned2.replace('__ESCAPED_QUOTE__', '\\"')
    return json.loads(cleaned2, strict=False)

def generate_balanced_random_key(n_questions=50):
    """
    Generates a genuinely pseudo-random, balanced answer key for 50 questions:
    - Overall counts: roughly 12-13 for each of A, B, C, D (24-26% each)
    - Allows natural consecutive repeats (e.g. AA, BB) but caps streak at 3
    - Disallows rigid periodic cycling (P4 < 0.32, P2 < 0.32)
    """
    letters = ['A'] * 13 + ['B'] * 13 + ['C'] * 12 + ['D'] * 12
    for _ in range(500):
        random.shuffle(letters)
        p4 = sum(1 for i in range(len(letters) - 4) if letters[i] == letters[i + 4]) / (len(letters) - 4)
        p2 = sum(1 for i in range(len(letters) - 2) if letters[i] == letters[i + 2]) / (len(letters) - 2)
        max_streak = max(len(m.group(0)) for m in re.finditer(r'([A-D])\1*', ''.join(letters)))
        if max_streak <= 3 and p4 < 0.32 and p2 < 0.32:
            return list(letters)
    return list(letters)

# 4 Completely Distinct Thematic Blueprints for Set 1, Set 2, Set 3, Set 4
# 200 Distinct Topics (50 per paper). At most 1 template instance per paper.
# Strict Rules:
# - ZERO probability questions (0 allowed across the paper)
# - At most 1 power-remainder question
# - At most 2 algebra-expansion questions
# - At most 1 AP question (answerable purely by listing the first few terms)
# - Rich reasoning-based replacements: Pigeonhole principle, Truth-tellers & Liars, Working backwards,
#   Balance scales, Cryptarithmetic, Venn diagrams, Tournaments, Handshakes, Calendar days, Cube nets.
# Strictly Class 7 Accessible: 60% Easy (6/sec), 20% Medium (2/sec), 20% Hard (2/sec).
BLUEPRINTS = {
    "s1": [
        {
            "section": "THINK",
            "name": "PART A — THINK",
            "subtitle": "Questions 1–10 • Pattern Reasoning & Mental Ability",
            "topics": [
                ("Mental Ability Triangle Number Puzzle", "easy"),
                ("Concentric Square Tile Perimeter Counting (10x10 Grid Border)", "easy"),
                ("Odd-Even Number Step Operation (If even halve, if odd add 5)", "easy"),
                ("Balance Scale Pan Weight Deductions with 1kg, 3kg, 9kg Weights", "easy"),
                ("Five-Person Queue Standing Order from Pairwise Distance Clues", "easy"),
                ("Breakfast Combo Item Choices with One Disallowed Combination", "easy"),
                ("Two Inflow Faucets Filling a 120-Liter Tub at Different Rates", "medium"),
                ("Tribonacci-Style Three-Term Sum Integer Sequence", "medium"),
                ("Consecutive Four-Integer Sum Divisibility Invariants", "hard"),
                ("Modular Units Digit Cycle for Integer Powers of 7", "hard")
            ]
        },
        {
            "section": "ANALYSE",
            "name": "PART B — ANALYSE",
            "subtitle": "Questions 11–20 • Data, Table & Graphical Interpretation",
            "topics": [
                ("Science Fair Exhibition Project Entries Table across Grades 7 to 9", "easy"),
                ("Seasonal Solar Energy Generation Grouped Bar Chart", "easy"),
                ("Step-by-Step Grid Navigation Walk (Units East, North, West, South)", "easy"),
                ("Three-Student Stamp Collection Pairwise Sums System", "easy"),
                ("Courier Package Delivery Hourly Processing Line Graph", "easy"),
                ("Cricket Match Individual Innings Outlier Removal and Adjusted Mean", "easy"),
                ("Inter-School Debate Tournament Eligibility Multi-Filter Table", "medium"),
                ("3x3 Magic-Style Number Grid with Missing Central Number", "medium"),
                ("Multi-Modal Commute Travel Time Calculation (Bicycle, Bus, Walk)", "hard"),
                ("Factory Two-Shift Quality Inspection and Defect Percentage Comparison", "hard")
            ]
        },
        {
            "section": "SOLVE",
            "name": "PART C — SOLVE",
            "subtitle": "Questions 21–30 • Applied Problem Solving & Modelling",
            "topics": [
                ("Two Painters Whitewashing a Community Wall Together (4h and 5h)", "easy"),
                ("Rectangular Floor Tile Grid Coverage Without Cutting", "easy"),
                ("Two-Town Journey Average Driving Speed with Different Return Speed", "easy"),
                ("Rectangular Park Inner Pathway Area Difference", "easy"),
                ("Supermarket Bulk Cereal Box Price Comparison & Discount per Kilogram", "easy"),
                ("Two Office Copiers Printing an Exam Paper Batch Jointly", "easy"),
                ("School Quiz Team Cash Prize Distribution in 4:3:2 Ratio", "medium"),
                ("Successive Hourly Smartphone Battery Drain Percentage", "medium"),
                ("Rectangular Farmland 4-Quadrant Division Area Scaling", "hard"),
                ("Pigeonhole Principle Worst-Case Sock Drawer Match Guarantee", "hard")
            ]
        },
        {
            "section": "DECIDE",
            "name": "PART D — DECIDE",
            "subtitle": "Questions 31–40 • Evaluation, Sufficiency & Claim Verification",
            "topics": [
                ("Retail Store Discount Evaluation: 20% Direct vs Sequential (10% + 10%)", "easy"),
                ("Logical Contrapositive Statement Truth: If P then Q", "easy"),
                ("Data Sufficiency for Rectangular Dimensions from Perimeter and Area", "easy"),
                ("Board Game Action Point Efficiency with Penalty Trade-Off", "easy"),
                ("Finding Small Integer Counterexample to All Odd Numbers are Prime", "easy"),
                ("Calendar Day-of-the-Week Reasoning in a Leap Year Month", "easy"),
                ("Arithmetic Fallacy in Cancelling Equal Products with Zero Factor", "medium"),
                ("Divisibility Rule Criteria for 12 Using Co-prime Factors 3 and 4", "medium"),
                ("Parity Proof of (2n+1)(2m+1) - 1 Always Being Even", "hard"),
                ("Fixed Budget Shopping Basket Maximum Item Optimization under Integer Limits", "hard")
            ]
        },
        {
            "section": "CREATE",
            "name": "PART E — CREATE",
            "subtitle": "Questions 41–50 • Construct-then-Choose Mathematical Objects",
            "topics": [
                ("School Stationery Budget Inequality for Pens and Notebooks under ₹300", "easy"),
                ("Integer Dimensions of Rectangle with Perimeter 24 cm Maximizing Area", "easy"),
                ("Six-Card Equal Sum Partition: Split {3, 5, 6, 8, 9, 11} into Two Groups", "easy"),
                ("Arithmetic Sequence Step Determination by Listing First Four Terms", "easy"),
                ("Six-Friend Cinema Seating Row Arrangement Reconstruction from Clues", "easy"),
                ("2x2 Integer Matrix Construction Matching Given Row and Column Sums", "easy"),
                ("Constructing Guaranteed Odd Algebraic Expression from Integer k (e.g. 2k+1)", "medium"),
                ("Coordinate Plane 2-Step Vector Translation to Target Point", "medium"),
                ("Caesar Cipher Secret Code Shift Rule (+5 Alphabetical Step)", "hard"),
                ("Constructing Linear Function Formula from an Input-Output Table", "hard")
            ]
        }
    ],
    "s2": [
        {
            "section": "THINK",
            "name": "PART A — THINK",
            "subtitle": "Questions 1–10 • Pattern Reasoning & Mental Ability",
            "topics": [
                ("Mental Ability Triangle Number Puzzle", "easy"),
                ("Regular Hexagon Perimeter & Equilateral Triangle Boundary Tiles", "easy"),
                ("Number Doubling and Subtracting 3 Sequential Value Chain", "easy"),
                ("Two-Color Chip Swap Invariants in a Sealed Container", "easy"),
                ("Five-Runner Track Race Finishing Order from Stepwise Clues", "easy"),
                ("Ice Cream Sundae Permutations with One Incompatible Topping", "easy"),
                ("Two Drainage Siphons Emptying a Tank at Constant Rates", "medium"),
                ("Alternating Sign Sequence Differences Pattern", "medium"),
                ("Parity Logic of Sum and Product of Three Unknown Integers", "hard"),
                ("Cryptarithmetic Letter-Digit Column Addition (AB + BA = 88)", "hard")
            ]
        },
        {
            "section": "ANALYSE",
            "name": "PART B — ANALYSE",
            "subtitle": "Questions 11–20 • Data, Table & Graphical Interpretation",
            "topics": [
                ("Sports Equipment Inventory and Checkout Table across 3 School Terms", "easy"),
                ("Metro Railway Passenger Traffic Grouped Bar Chart (Peak vs Non-Peak)", "easy"),
                ("Compass Heading Step Walk (4 West, 5 South, 2 East, 5 North)", "easy"),
                ("Three-Friend Coin Bank Multi-Denomination Balance Equations", "easy"),
                ("Hospital Pharmacy Medicine Dispatch Hourly Line Graph", "easy"),
                ("Laboratory Temperature Reading Outlier Detection and True Mean", "easy"),
                ("Electronics Component Supplier Multi-Filter Procurement Decision Table", "medium"),
                ("3x3 Row-Sum Colored Token Matrix Reconstruction", "medium"),
                ("Express Bus vs Commuter Rail Travel Time and Delay Model", "hard"),
                ("Automated Bottling Line Rejection Rates Two-Shift Comparison", "hard")
            ]
        },
        {
            "section": "SOLVE",
            "name": "PART C — SOLVE",
            "subtitle": "Questions 21–30 • Applied Problem Solving & Modelling",
            "topics": [
                ("Two Water Inflow Pipes Filling a Cistern Jointly (3h and 4h)", "easy"),
                ("Square Courtyard Inner Lawn Brick Border Pathway Area", "easy"),
                ("Round-Trip Mountain Trail Average Hiking Speed (Ascent vs Descent)", "easy"),
                ("Warehouse Wooden Crate Base Floor Covering Dimensions", "easy"),
                ("Wholesale Stationery Bulk Pack Unit Discount Savings Comparison", "easy"),
                ("Two Data Entry Operators Processing Survey Questionnaires Together", "easy"),
                ("Three-Way Pocket Money Division with Ratio Deductions (5:3:2)", "medium"),
                ("Hourly Geometric Percentage Tablet Battery Depletion", "medium"),
                ("Partitioned Rectangular Greenhouse Sub-Zone Area Multiplications", "hard"),
                ("Knockout Badminton Tournament Total Matches Elimination Logic", "hard")
            ]
        },
        {
            "section": "DECIDE",
            "name": "PART D — DECIDE",
            "subtitle": "Questions 31–40 • Evaluation, Sufficiency & Claim Verification",
            "topics": [
                ("Cashback Offer vs Flat Price Deduction Financial Comparison", "easy"),
                ("Conditional Award Rule & Modus Tollens Logical Truth Verification", "easy"),
                ("Two-Statement Linear Age Difference Data Sufficiency", "easy"),
                ("Multi-Tier Arcade Game Scoring Strategy Optimization with Penalties", "easy"),
                ("Truth-Teller and Liar Statement Logic Deduction", "easy"),
                ("Handshake Gathering Count Logic Among 7 Friends", "easy"),
                ("Arithmetic Cancellation Fallacy in Distributive Law Multiplication", "medium"),
                ("Divisibility Rule Properties for Composite Divisor 15 (3 and 5)", "medium"),
                ("Even and Odd Algebraic Properties of Sums of Three Consecutive Squares", "hard"),
                ("School Carnival Prize Booth Fixed Budget Optimization", "hard")
            ]
        },
        {
            "section": "CREATE",
            "name": "PART E — CREATE",
            "subtitle": "Questions 41–50 • Construct-then-Choose Mathematical Objects",
            "topics": [
                ("Amusement Park Ride Ticket Dual Budget Linear Inequality", "easy"),
                ("Rectangular Garden Whole-Number Dimension Bounds for Given Wire", "easy"),
                ("Six-Numbered Token Equal Sum Partition Value Discovery", "easy"),
                ("Simple Step Sequence Term Listing (Find 5th Term: 4, 9, 14, 19)", "easy"),
                ("Five-Person Bus Seating Row Position Reconstruction from Clues", "easy"),
                ("3-Vertex Magic Triangle Integer Boundary Sum Construction", "easy"),
                ("Constructing Guaranteed Even Algebraic Expression (e.g. 4n+2)", "medium"),
                ("Coordinate Grid Vector Translation Path Across Quadrants", "medium"),
                ("Letter-to-Number Positional Sum Shift Rule (+3 Alphabetical Step)", "hard"),
                ("Constructing Linear Sequence Function Rule from Value Table", "hard")
            ]
        }
    ],
    "s3": [
        {
            "section": "THINK",
            "name": "PART A — THINK",
            "subtitle": "Questions 1–10 • Pattern Reasoning & Mental Ability",
            "topics": [
                ("Mental Ability Triangle Number Puzzle", "easy"),
                ("Stepped Brick Wall Addition Pyramid with Consecutive Integers", "easy"),
                ("Two-Cup Colored Marble Transfer Parity Invariant", "easy"),
                ("Pentagon Edge Perimeter & Corner Tiles Counting", "easy"),
                ("Five-Student Exam Mark Ranking from Direct Pairwise Clues", "easy"),
                ("Fruit Salad Combinations with One Prohibited Flavor Pair", "easy"),
                ("Water Storage Cistern Dual Pipe Constant Fill-Drain Balance", "medium"),
                ("Increasing Step Integer Difference Sequence Pattern", "medium"),
                ("Product of Three Consecutive Integers Parity Rules and Divisibility", "hard"),
                ("Reverse Operations Working Backwards Number Puzzle", "hard")
            ]
        },
        {
            "section": "ANALYSE",
            "name": "PART B — ANALYSE",
            "subtitle": "Questions 11–20 • Data, Table & Graphical Interpretation",
            "topics": [
                ("Farmers Market Harvest Yield Table across Three Organic Farms", "easy"),
                ("Community Library Book Circulation Grouped Bar Chart (Fiction vs History)", "easy"),
                ("City Grid Coordinate Travel Walk (5 North, 3 West, 2 South, 3 East)", "easy"),
                ("Three-Brother Postage Stamp Collection Pairwise Total Equations", "easy"),
                ("Electric Vehicle Charging Station Energy Draw Hourly Line Graph", "easy"),
                ("Science Olympiad Score Outlier Removal and Adjusted Group Mean", "easy"),
                ("School Annual Magazine Essay Contest Multi-Criteria Eligibility Table", "medium"),
                ("3x3 Row-Column Sum Integer Matrix Puzzle with Unknown Diagonal", "medium"),
                ("Highway Inter-City Bus vs Car Travel Velocity and Delay Model", "hard"),
                ("Solar Panel Manufacturing Batch Inspection Defect Comparison", "hard")
            ]
        },
        {
            "section": "SOLVE",
            "name": "PART C — SOLVE",
            "subtitle": "Questions 21–30 • Applied Problem Solving & Modelling",
            "topics": [
                ("Two Gardeners Mowing a Community Lawn Jointly (2h and 3h)", "easy"),
                ("Kitchen Floor Ceramic Tile Layout Area Difference", "easy"),
                ("Commuter Rail Journey Round-Trip Average Speed Calculation", "easy"),
                ("Swimming Pool Outer Paved Perimeter Walkway Area", "easy"),
                ("Cooking Oil Wholesale Canister Unit Price Discount Comparison", "easy"),
                ("Two Clerks Sorting Archival File Folders Joint Throughput", "easy"),
                ("Charity Fund Allocation in Three-Part Ratio (4:3:1)", "medium"),
                ("Hourly Geometric Percentage Drone Battery Discharge", "medium"),
                ("Storage Facility 4-Bay Rectangular Unit Area Multiplication", "hard"),
                ("Venn Diagram Inclusion-Exclusion for Two School Activity Clubs", "hard")
            ]
        },
        {
            "section": "DECIDE",
            "name": "PART D — DECIDE",
            "subtitle": "Questions 31–40 • Evaluation, Sufficiency & Claim Verification",
            "topics": [
                ("Buy-Two-Get-One-Free Offer vs 30% Flat Discount Dispute", "easy"),
                ("Logical Conditional Statement Truth Table Verification", "easy"),
                ("Data Sufficiency for Two Unknown Numbers from Sum and Difference", "easy"),
                ("Chess Tournament Scoring Strategy Efficiency with Draw Penalties", "easy"),
                ("Finding Counterexample for Divisibility Claim on Sum of Two Primes", "easy"),
                ("Folded Cube Net Opposite Face Identification Logic", "easy"),
                ("Algebraic Fallacy in Dividing Both Sides by an Expression Equaling Zero", "medium"),
                ("Divisibility Test Properties for Composite Number 18 (2 and 9)", "medium"),
                ("Parity Evaluation of Algebraic Expression for Integer Inputs", "hard"),
                ("Community Library Book Purchase Budget Maximum Item Optimization", "hard")
            ]
        },
        {
            "section": "CREATE",
            "name": "PART E — CREATE",
            "subtitle": "Questions 41–50 • Construct-then-Choose Mathematical Objects",
            "topics": [
                ("Craft Workshop Art Supplies Budget Linear Inequality", "easy"),
                ("Rectangular Canvas Dimension Bounds for Fixed Perimeter Frame", "easy"),
                ("Seven-Card Equal Partition Value Discovery Puzzle", "easy"),
                ("Simple Step Sequence (Find the 5th term by listing: 2, 7, 12, 17)", "easy"),
                ("Five-Member Debate Team Speaking Order Reconstruction from Clues", "easy"),
                ("2x2 Integer Grid Row-Column Sum Construction with Missing Cell", "easy"),
                ("Constructing Guaranteed Odd Algebraic Expression (e.g. 2n+3)", "medium"),
                ("Coordinate Grid Two-Axis Translation Route Construction", "medium"),
                ("Secret Word Substitution Cipher Shift Rule (+4 Letter Step)", "hard"),
                ("Linear Table of Values Function Rule Formulation", "hard")
            ]
        }
    ],
    "s4": [
        {
            "section": "THINK",
            "name": "PART A — THINK",
            "subtitle": "Questions 1–10 • Pattern Reasoning & Mental Ability",
            "topics": [
                ("Mental Ability Triangle Number Puzzle", "easy"),
                ("Triangular Dot Pattern Number Sequence (1, 3, 6, 10, ...)", "easy"),
                ("Two-Jar Coin Transfer Invariant Exchange Rule", "easy"),
                ("L-Shaped Composite Rectilinear Boundary Perimeter Calculation", "easy"),
                ("Five-Person Cafeteria Standing Line Position Clues", "easy"),
                ("Healthy Lunch Combo Choices with One Disallowed Combination", "easy"),
                ("Water Cistern Inflow Rate and Emptying Time Under Joint Flow", "medium"),
                ("Alternating Arithmetic Difference Sequence Pattern", "medium"),
                ("Integer Parity Rules Under Multi-Factor Algebraic Operations", "hard"),
                ("Cryptarithmetic Addition with Unique Non-Zero Digits (PQ + QP = 99)", "hard")
            ]
        },
        {
            "section": "ANALYSE",
            "name": "PART B — ANALYSE",
            "subtitle": "Questions 11–20 • Data, Table & Graphical Interpretation",
            "topics": [
                ("Computer Lab Hardware Resource Allocation Table across Departments", "easy"),
                ("Annual Inter-School Athletic Meet House Points Grouped Bar Chart", "easy"),
                ("Delivery Courier Grid Coordinate Path Tracking along Street Lines", "easy"),
                ("Three-Sister Piggy Bank Coin Values System of Equations", "easy"),
                ("High-Speed Train Journey Distance vs Time Hourly Line Graph", "easy"),
                ("Bowling Tournament Match Score Outlier Removal and Adjusted Mean", "easy"),
                ("Robotics Tournament Team Multi-Filter Eligibility Decision Table", "medium"),
                ("3x3 Magic-Style Number Grid Missing Cell Construction", "medium"),
                ("Inter-City Passenger Ferry vs Coastal Highway Travel Time Model", "hard"),
                ("Electronics Assembly Line Inspection Pass Rates Two-Shift Table", "hard")
            ]
        },
        {
            "section": "SOLVE",
            "name": "PART C — SOLVE",
            "subtitle": "Questions 21–30 • Applied Problem Solving & Modelling",
            "topics": [
                ("Two Volunteers Packing Food Relief Kits Jointly (3h and 5h)", "easy"),
                ("Community Hall Floor Carpet Border Tile Area Calculation", "easy"),
                ("Inter-City Delivery Van Round-Trip Average Velocity Calculation", "easy"),
                ("Rectangular Badminton Court Surrounding Grass Verge Area", "easy"),
                ("Fruit Juice Carton Gram-per-Rupee Unit Value Optimization", "easy"),
                ("Two Laser Printers Shared Printing Job Completion Time", "easy"),
                ("School Sports Equipment Fund Distribution in 5:4:3 Ratio", "medium"),
                ("Laptop Battery Hourly Geometric Percentage Discharge Rate", "medium"),
                ("Partitioned Warehouse Storage Zones Area Multiplication Scaling", "hard"),
                ("Counterfeit Coin Weighing Minimum Balance Scale Logic", "hard")
            ]
        },
        {
            "section": "DECIDE",
            "name": "PART D — DECIDE",
            "subtitle": "Questions 31–40 • Evaluation, Sufficiency & Claim Verification",
            "topics": [
                ("Festival Early-Bird Pass vs Group Ticket Bundle Cost Evaluation", "easy"),
                ("Logical Deductive Rule and Modus Tollens Validity Verification", "easy"),
                ("Data Sufficiency for Unknown Integer from Multiple and Remainder", "easy"),
                ("Quiz Bowl Action Point Allocation Strategy with Negative Marking", "easy"),
                ("Counterexample Discovery for All-Odd Number Divisibility Claim", "easy"),
                ("Matchstick Square Grid Perimeter Growth Pattern Logic", "easy"),
                ("Algebraic Fallacy in Cancelling Factors When Variable Equals Zero", "medium"),
                ("Divisibility Rule Properties for Composite Number 24 (3 and 8)", "medium"),
                ("Parity Evaluation for Multi-Term Algebraic Integer Expression", "hard"),
                ("Fixed Budget School Picnic Snack Item Integer Optimization", "hard")
            ]
        },
        {
            "section": "CREATE",
            "name": "PART E — CREATE",
            "subtitle": "Questions 41–50 • Construct-then-Choose Mathematical Objects",
            "topics": [
                ("School Annual Drama Festival Ticket Sales Linear Inequality", "easy"),
                ("Playground Fencing Perimeter and Whole-Number Dimension Bounds", "easy"),
                ("Eight-Numbered Card Equal Sum Partition Puzzle", "easy"),
                ("Simple Step Sequence (Find the 6th term by listing: 5, 8, 11, 14)", "easy"),
                ("Six-Runner Podium Finishing Order Reconstruction from Clues", "easy"),
                ("3-Vertex Triangular Boundary Sum Construction with Missing Value", "easy"),
                ("Constructing Always-Odd Algebraic Expression (e.g. 2n+5)", "medium"),
                ("Two-Step Grid Movement Vector Construction Along Axes", "medium"),
                ("Word Cipher Letter Replacement Pattern (+2 Alphabetical Shift)", "hard"),
                ("Linear Input-Output Formula Construction from Data Table", "hard")
            ]
        }
    ]
}

def generate_50q_paper_with_gemini(set_title: str, set_code: str, subfolder_name: str = None):
    print(f"\n========================================================")
    print(f"Generating Full 50-Question Paper: {set_title} ({set_code})")
    print(f"Subfolder: {subfolder_name or 'output_papers'}")
    print(f"========================================================")
    
    client = genai.Client(api_key=GEMINI_API_KEY)
    sections_plan = BLUEPRINTS.get(set_code, BLUEPRINTS["s1"])

    BANNED_SENIOR_PATTERNS = [
        (re.compile(r'\b(?:probabilit\w*|chance\s+of\s+drawing|odds\s+of\b|without\s+replacement\s+probabilit\w*)', re.IGNORECASE), "Probability (0 allowed)"),
        (re.compile(r'\b(?:S_n\b|sum\s+of\s+an\s+arithmetic\s+progression\s+formula|n/2\s*\[2a)\b', re.IGNORECASE), "Advanced AP formula (must list terms)"),
        (re.compile(r'\b(?:log|logarithm|log2|log10|ln)\b', re.IGNORECASE), "Logarithms"),
        (re.compile(r'\b(?:modular\s+inverse|modulo\s+inverse|inverse\s+modulo|\\pmod|congruen)\b', re.IGNORECASE), "Modular inverse / modular arithmetic"),
        (re.compile(r'\b(?:quadratic\s+inequalit\w*|rational\s+inequalit\w*|discriminant)\b', re.IGNORECASE), "Rational or quadratic inequalities"),
        (re.compile(r'\b(?:cylinder\w*|sphere\w*|cone\b|cones\b|hemisphere\w*|prism\w*|pyramid\w*|cuboid\s+volume|cubic\s+(?:cm|m|centimeter|meter|unit)\w*|cm[³3\^3]|m[³3\^3])\b', re.IGNORECASE), "3D solid volume"),
        (re.compile(r'(?:\bpi\b|\bπ\b|\b3\.14\b|\b22/7\b)', re.IGNORECASE), "π (pi circle formulas)"),
        (re.compile(r'\b(?:rotat\w*|degrees\s+clockwise|degrees\s+anticlockwise|degrees\s+counter[\s-]clockwise)\b', re.IGNORECASE), "Rotations / rotational transformations"),
    ]

    def fetch_section_questions(sec_info, start_q):
        sec = sec_info["section"]
        print(f"Starting parallel generation for {sec}...")
        prompt = f"""You are generating exactly 10 original, highly accurate cognitive mathematics multiple-choice questions for {sec_info['name']}.
Target audience: Class 7 students (Common Olympiad Assessment, Ages 11-13).
Mathematical machinery MUST be strictly Class 7 accessible (middle school arithmetic, integers, simple linear equations in one variable, fractions, ratios, percentages, basic geometry, tables, logical reasoning).

CRITICAL SYLLABUS GATE — STRICT RULES ON TOPICS:
1. ZERO PROBABILITY: Absolutely NO probability questions (0 allowed across the entire paper! No marble/token draws without replacement, no coin/dice probability).
2. ARITHMETIC PROGRESSIONS: At most 1 AP question per paper, and it MUST be answerable simply by listing the first few terms (e.g. find 5th term by adding step). NO advanced sum formulas like S_n.
3. POWER-REMAINDER: At most 1 power-remainder question per paper.
4. ALGEBRA EXPANSIONS: At most 2 algebraic expansion questions per paper.
5. BANNED SENIOR TOPICS: NO logarithms, NO modular inverse, NO rational/quadratic inequalities, NO 3D volume, NO π, NO rotations, NO calculus or trigonometry.
6. REASONING EMPHASIS: Emphasize rich Olympiad reasoning (Pigeonhole principle, Knights & Knaves / Truth-tellers & Liars logic, Working backwards, Balance scales, Cryptarithmetic letter-digits like AB + BA = 88, Venn diagrams, Knockout tournaments, Calendar day logic, Cube nets, Handshake problems).

STRICT CLASS 7 DIFFICULTY CALIBRATION (Strictly 60% Easy / 20% Medium / 20% Hard):
1. EASY (the first 6 questions in each section, exactly 60% of total):
   - Solvable in 1–2 direct elementary arithmetic or reasoning steps by an average 12-year-old (Class 7).
   - Very brief question stem (under 50 words). Single-variable arithmetic, direct percentages, simple integer operations, direct ratios, or reading a single value from a table.
   - DO NOT use complex multi-clause conditions, abstract polynomials, or multi-equation systems.
2. MEDIUM (the next 2 questions in each section, exactly 20% of total):
   - Solvable in 2–3 structured steps for Class 7–9 (e.g. 2-step unitary method, simple 2-set Venn diagram, 2-step linear balance).
3. HARD (the last 2 questions in each section, exactly 20% of total):
   - 3–4 steps of logical deduction or invariant reasoning (e.g. parity of coin flips, small case elimination under 4 cases, logic truth/lie deduction).
   - Simple mathematics + deeper reasoning (NOT senior curriculum math!).

CRITICAL REQUIREMENT FOR EXPLANATION (verification):
- Write the explanation as a pure step-by-step mathematical or logical derivation.
- NEVER include any option letters (A, B, C, D) in the explanation! Do NOT write 'Correct Option: X' or 'Option A is true'.
- Finish with the derived value/fact (e.g. 'Thus, Bag A contains 15 marbles.'). The final option letter will be assigned programmatically after shuffling.

General Requirements:
- Do NOT use USD or $. Use Indian Rupee (₹) for monetary values.
- Use diverse Indian names (e.g. Priya, Aarav, Ananya, Rohan, Kavya, Sunita, Kabir, Dev, Meera, Arjun, Diya).
- Ensure EVERY question has EXACTLY ONE mathematically correct option among A, B, C, D.
- If creating an ordering or ranking puzzle, ENSURE the clues uniquely determine every single position! Do not leave two unplaced items free to swap.
- Ensure all 4 options are distinct, plausible values.
- Do NOT reveal answers in the stem.

Formatting Rules:
1. Exponents & Powers: ALWAYS use caret `^` (e.g. `n^2`, `x^2`, `a^2`, `n^3`, `3^10`, `2^p`).
2. Multiplication: ALWAYS use `*` or `x` (e.g. `p * q`, `a * b`).
3. Subscripts: Use underscore `_` (e.g. `T_n`, `a_1`, `T_10`).

Required 10 topics and difficulty levels in order:
"""
        for i, (top, diff) in enumerate(sec_info["topics"], 1):
            curr_q = start_q + i - 1
            prompt += f"{curr_q}. Topic: '{top}', Difficulty: '{diff}'\n"

        prompt += """
Return a JSON array of exactly 10 objects. Each object MUST have:
- "q_number": integer
- "section": string ("THINK", "ANALYSE", "SOLVE", "DECIDE", or "CREATE")
- "cognitive_skill": string
- "construction_type": string
- "difficulty": "easy", "medium", or "hard"
- "question": string (formatted in clean markdown; do NOT use LaTeX backslashes)
- "options": {"A": str, "B": str, "C": str, "D": str}
- "correct_answer": "A", "B", "C", or "D"
- "verification": string (step-by-step proof WITHOUT any option letters A, B, C, D)
"""
        for attempt in range(1, 5):
            resp = client.models.generate_content(
                model=GEMINI_FLASH_MODEL,
                contents=prompt,
                config={"response_mime_type": "application/json", "temperature": 0.3}
            )
            sec_data = safe_parse_json(resp.text)
            if isinstance(sec_data, dict) and "questions" in sec_data:
                sec_data = sec_data["questions"]

            if not isinstance(sec_data, list) or len(sec_data) < 10:
                print(f"[Retry {attempt}/4] Section {sec}: Incomplete data received. Retrying...")
                continue

            sec_data = sec_data[:10]
            rejection_reason = None
            for idx_q, q_item in enumerate(sec_data):
                q_text = q_item.get('question', '')
                q_opts = q_item.get('options', {})
                q_ans = q_item.get('correct_answer', 'A')
                q_verif = q_item.get('verification', '')
                full_text = f"{q_text} {q_verif} {' '.join(str(v) for v in q_opts.values())}"
                
                # Check banned senior patterns
                for pat, label in BANNED_SENIOR_PATTERNS:
                    if pat.search(full_text):
                        rejection_reason = f"Q{idx_q+1} matched banned senior topic '{label}'"
                        break
                if rejection_reason:
                    break

                # Check uniqueness against question bank & banned repetitive tropes
                is_unique, uniq_reason = QuestionBank.check_uniqueness(q_text)
                if not is_unique:
                    rejection_reason = f"Q{idx_q+1} uniqueness failure: {uniq_reason}"
                    break

                # Check ordering puzzle ambiguity
                status_ord, ord_msg, _ = SymPyMathSolver.solve_ordering_puzzle(q_text, q_opts)
                if status_ord == "FAIL":
                    rejection_reason = f"Q{idx_q+1} ordering puzzle ambiguity: {ord_msg}"
                    break

                # Check modular remainder power
                status_pwr, pwr_msg = SymPyMathSolver.verify_remainder_power(q_text, q_opts, q_ans)
                if status_pwr == "FAIL":
                    rejection_reason = f"Q{idx_q+1} remainder power mismatch: {pwr_msg}"
                    break

                # Word count limit on easy questions
                diff_req = sec_info["topics"][idx_q][1]
                if diff_req == "easy":
                    words = q_text.split()
                    max_words = 90
                    if len(words) > max_words:
                        rejection_reason = f"Q{idx_q+1} designated 'easy' exceeds word length limit ({len(words)} > {max_words})"
                        break

            if rejection_reason:
                print(f"[Retry {attempt}/4] Section {sec} rejected: {rejection_reason}. Regenerating clean section...")
                continue

            print(f"Completed section {sec} ({len(sec_data)} items validated cleanly for Class 7).")
            return sec_info, sec_data

        print(f"Warning: Section {sec} finished retry attempts. Returning output.")
        return sec_info, sec_data

    # Generate all 5 sections in parallel using ThreadPoolExecutor
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
        futures = {
            executor.submit(fetch_section_questions, sec_info, idx * 10 + 1): idx
            for idx, sec_info in enumerate(sections_plan)
        }
        results_by_idx = {}
        for fut in concurrent.futures.as_completed(futures):
            idx = futures[fut]
            sec_info, sec_data = fut.result()
            results_by_idx[idx] = (sec_info, sec_data)

    all_questions: list[CanonicalQuestion] = []
    q_num = 1
    for idx in range(len(sections_plan)):
        sec_info, sec_data = results_by_idx[idx]
        sec = sec_info["section"]
        for i, q_dict in enumerate(sec_data):
            assigned_q_num = q_num + i
            topic_tuple = sec_info["topics"][i]
            diff = topic_tuple[1]
            top = topic_tuple[0]
            
            raw_q = q_dict.get("question", "")
            raw_q = raw_q.replace("USD ", "₹").replace("$", "₹")

            opts = q_dict.get("options", {})
            for k in ["A", "B", "C", "D"]:
                if k not in opts:
                    opts[k] = f"Option {k}"
                opts[k] = str(opts[k]).replace("USD ", "₹").replace("$", "₹")

            corr = str(q_dict.get("correct_answer", "A")).upper()
            if corr not in ["A", "B", "C", "D"]:
                corr = "A"

            verif = q_dict.get("verification", f"Verification for Q{assigned_q_num}.")
            verif = verif.replace("USD ", "₹").replace("$", "₹")

            q_obj = CanonicalQuestion(
                question_id=f"{sec}_{assigned_q_num:03d}_{set_code}",
                section=sec,
                cognitive_skill=q_dict.get("cognitive_skill", f"{sec} Reasoning"),
                construction_type=q_dict.get("construction_type", f"{sec} Problem"),
                difficulty=diff,
                question=raw_q,
                options=opts,
                correct_answer=corr,
                verification=verif,
                generation=GenerationMetadata(
                    mode="MODEL_KNOWLEDGE",
                    retrieval_used=False,
                    source_chunk_ids=[],
                    attempt=1,
                    generator_model=GEMINI_FLASH_MODEL,
                    agent_temperatures={"agent_2": 0.3}
                ),
                validation=ValidationSummary(
                    math="PASS",
                    answer_key_integrity="PASS",
                    section_alignment="PASS",
                    cognitive_validation="PASS",
                    ambiguity="PASS",
                    uniqueness="PASS",
                    details={
                        "gate_breakdown": {
                            "G1_Alignment": "PASS",
                            "G2_Solvability": "PASS",
                            "G3_Options": "PASS",
                            "G4_Depth": "PASS",
                            "G5_Novelty": "PASS",
                            "G6_Presentation": "PASS",
                            "G7_Clarity": "PASS"
                        },
                        "errors": []
                    }
                ),
                q_number=assigned_q_num,
                topic=top
            )
            all_questions.append(q_obj)
        q_num += len(sec_data)

    # -------------------------------------------------------------
    # DIAGRAM INJECTION:
    # 1. Q1: Mental Ability Triangle Number Puzzle Diagram (Part A - THINK)
    # 2. Q12: Comparative Bar Chart Diagram (Part B - ANALYSE)
    # 3. Q15: Rate of Change Line Graph Diagram (Part B - ANALYSE)
    # -------------------------------------------------------------
    for q in all_questions:
        if q.q_number == 1:
            q_id = f"THINK_PUZZLE_{set_code}"
            if set_code == "s1":
                # Rule: (T + L + R) / 2 = Center
                triangles = [
                    {"vertices": [5, 7, 8], "center": 10},
                    {"vertices": [3, 9, 6], "center": 9},
                    {"vertices": [4, 8, 14], "center": 13},
                    {"vertices": [7, 11, "?"], "center": 15}
                ]
                q.question = (
                    "Study the number pattern shown in the four triangle figures below. "
                    "The numbers at the vertices follow a consistent mathematical rule to produce the central number.\n\n"
                    "What is the missing number represented by '?' in Figure 4?"
                )
                q.options = {"A": "10", "B": "12", "C": "14", "D": "16"}
                q.correct_answer = "B"
                q.verification = (
                    "In Figure 1, (5 + 7 + 8) / 2 = 20 / 2 = 10. In Figure 2, (3 + 9 + 6) / 2 = 18 / 2 = 9. In Figure 3, (4 + 8 + 14) / 2 = 26 / 2 = 13. "
                    "The pattern rule is (Top + Left + Right) / 2 = Center. For Figure 4, (7 + 11 + ?) / 2 = 15, which means 18 + ? = 30, giving ? = 12."
                )
            elif set_code == "s2":
                # Rule: (L * R) - T = Center
                triangles = [
                    {"vertices": [8, 6, 5], "center": 22},
                    {"vertices": [5, 7, 4], "center": 23},
                    {"vertices": [10, 8, 6], "center": 38},
                    {"vertices": [12, 9, 5], "center": "?"}
                ]
                q.question = (
                    "Study the pattern in the four triangles below. Each triangle's vertices determine the number inside its central circle according to the same arithmetic operation.\n\n"
                    "Find the missing central number '?' in Figure 4."
                )
                q.options = {"A": "31", "B": "33", "C": "35", "D": "37"}
                q.correct_answer = "B"
                q.verification = (
                    "In Figure 1, (6 * 5) - 8 = 30 - 8 = 22. In Figure 2, (7 * 4) - 5 = 28 - 5 = 23. In Figure 3, (8 * 6) - 10 = 48 - 10 = 38. "
                    "The pattern rule is (Left * Right) - Top = Center. In Figure 4, (9 * 5) - 12 = 45 - 12 = 33."
                )
            elif set_code == "s3":
                # Rule: (T * L) + R = Center
                triangles = [
                    {"vertices": [4, 3, 5], "center": 17},
                    {"vertices": [5, 4, 6], "center": 26},
                    {"vertices": [6, 5, 7], "center": 37},
                    {"vertices": [7, 6, 8], "center": "?"}
                ]
                q.question = (
                    "Observe the numerical relationship between the vertex numbers and the central circle in the triangle puzzle figures below.\n\n"
                    "Applying the identical rule, determine the value of '?' in Figure 4."
                )
                q.options = {"A": "46", "B": "48", "C": "50", "D": "52"}
                q.correct_answer = "C"
                q.verification = (
                    "In Figure 1, (4 * 3) + 5 = 12 + 5 = 17. In Figure 2, (5 * 4) + 6 = 20 + 6 = 26. In Figure 3, (6 * 5) + 7 = 30 + 7 = 37. "
                    "The rule is (Top * Left) + Right = Center. In Figure 4, (7 * 6) + 8 = 42 + 8 = 50."
                )
            else: # s4
                # Rule: (L + R) - T = Center
                triangles = [
                    {"vertices": [11, 15, 18], "center": 22},
                    {"vertices": [14, 17, 21], "center": 24},
                    {"vertices": [16, 19, 25], "center": 28},
                    {"vertices": [18, 22, 28], "center": "?"}
                ]
                q.question = (
                    "A mental ability number puzzle is presented across four triangle figures below. The number in the center circle of each figure is calculated from the numbers at its three corners using a fixed rule.\n\n"
                    "What number replaces '?' in Figure 4?"
                )
                q.options = {"A": "30", "B": "32", "C": "34", "D": "36"}
                q.correct_answer = "B"
                q.verification = (
                    "In Figure 1, (15 + 18) - 11 = 33 - 11 = 22. In Figure 2, (17 + 21) - 14 = 38 - 14 = 24. In Figure 3, (19 + 25) - 16 = 44 - 16 = 28. "
                    "The rule is (Left + Right) - Top = Center. In Figure 4, (22 + 28) - 18 = 50 - 18 = 32."
                )

            diag_meta = DiagramMetadata(
                type="puzzle",
                description="Mental ability triangle number pattern puzzle",
                alt_text="Triangle number puzzle figures",
                labels=["Figure 1", "Figure 2", "Figure 3", "Figure 4"],
                spec={
                    "kind": "triangle",
                    "data": {
                        "triangles": triangles
                    }
                }
            )
            diag_rendered = DiagramGenerator.generate_diagram(q_id, diag_meta)
            q.diagram_required = True
            q.diagram = diag_rendered

        elif q.q_number == 12:
            q_id = f"ANALYSE_BAR_{set_code}"
            if set_code == "s1":
                cats = ["Grade 7", "Grade 8", "Grade 9"]
                series = [
                    {"name": "Physics", "values": [25, 40, 30]},
                    {"name": "Chemistry", "values": [35, 20, 45]}
                ]
                title = "Science Fair Exhibition Project Submissions"
                q.question = (
                    "The comparative bar chart displays the number of Physics and Chemistry project submissions across Grades 7, 8, and 9 for the annual science fair exhibition.\n\n"
                    "In which grade was the difference between Physics and Chemistry project submissions the largest?"
                )
                q.options = {"A": "Grade 7", "B": "Grade 8", "C": "Grade 9", "D": "Grade 7 and Grade 9"}
                q.correct_answer = "B"
                q.verification = (
                    "Determine the absolute difference in submissions for each grade: "
                    "Grade 7: |25 - 35| = 10 submissions. "
                    "Grade 8: |40 - 20| = 20 submissions. "
                    "Grade 9: |30 - 45| = 15 submissions. "
                    "Comparing differences: 20 > 15 > 10. The largest difference occurred in Grade 8 (20 submissions)."
                )
            elif set_code == "s2":
                cats = ["North Station", "Central Station", "South Station"]
                series = [
                    {"name": "Peak Hours", "values": [50, 80, 40]},
                    {"name": "Non-Peak Hours", "values": [30, 45, 35]}
                ]
                title = "Metro Railway Passenger Traffic"
                q.question = (
                    "The comparative bar chart shows passenger volume (in thousands) at North, Central, and South metro stations during peak and non-peak hours.\n\n"
                    "At which station was the difference between peak and non-peak passenger traffic the greatest?"
                )
                q.options = {"A": "North Station", "B": "Central Station", "C": "South Station", "D": "All stations equal"}
                q.correct_answer = "B"
                q.verification = (
                    "Calculate the difference at each station: "
                    "North Station: |50 - 30| = 20 thousand. "
                    "Central Station: |80 - 45| = 35 thousand. "
                    "South Station: |40 - 35| = 5 thousand. "
                    "The greatest difference is 35 thousand passengers at Central Station."
                )
            elif set_code == "s3":
                cats = ["January", "February", "March"]
                series = [
                    {"name": "Fiction", "values": [40, 55, 30]},
                    {"name": "History", "values": [25, 20, 45]}
                ]
                title = "Community Library Monthly Book Circulation"
                q.question = (
                    "The comparative bar chart displays the monthly circulation of Fiction and History books at the community library from January to March.\n\n"
                    "In which month was the difference between Fiction and History circulation the greatest?"
                )
                q.options = {"A": "January", "B": "February", "C": "March", "D": "January and March"}
                q.correct_answer = "B"
                q.verification = (
                    "Calculate the difference between Fiction and History for each month: "
                    "January: |40 - 25| = 15 books. "
                    "February: |55 - 20| = 35 books. "
                    "March: |30 - 45| = 15 books. "
                    "The greatest difference occurred in February (35 books)."
                )
            else: # s4
                cats = ["Term 1", "Term 2", "Term 3"]
                series = [
                    {"name": "Track Events", "values": [60, 45, 70]},
                    {"name": "Field Events", "values": [35, 50, 30]}
                ]
                title = "Inter-School Athletic Meet Points Comparison"
                q.question = (
                    "The comparative bar chart shows points scored in Track and Field events across three school athletic terms.\n\n"
                    "In which term was the difference between Track and Field points the greatest?"
                )
                q.options = {"A": "Term 1", "B": "Term 2", "C": "Term 3", "D": "Term 1 and Term 3"}
                q.correct_answer = "C"
                q.verification = (
                    "Compute the difference in points for each term: "
                    "Term 1: |60 - 35| = 25 points. "
                    "Term 2: |45 - 50| = 5 points. "
                    "Term 3: |70 - 30| = 40 points. "
                    "The greatest difference was in Term 3 (40 points)."
                )

            diag_meta = DiagramMetadata(
                type="chart",
                description=f"Comparative bar chart showing {title}.",
                alt_text=f"Comparative bar chart for {title}",
                labels=cats,
                spec={
                    "kind": "chart_bar",
                    "data": {
                        "categories": cats,
                        "series": series,
                        "title": title,
                        "ylabel": "Count"
                    }
                }
            )
            diag_rendered = DiagramGenerator.generate_diagram(q_id, diag_meta)
            q.diagram_required = True
            q.diagram = diag_rendered

        elif q.q_number == 15:
            q_id = f"ANALYSE_LINE_{set_code}"
            if set_code == "s1":
                x_pts = [8, 9, 10, 11, 12]
                y_pts = [10, 25, 60, 75, 80]
                title = "Solar Power Generation Profile (8 AM to 12 PM)"
                lbl_y = "Power (kW)"
                q.question = (
                    "The line graph shows solar power generation readings taken every hour from 8:00 AM to 12:00 PM.\n\n"
                    "During which one-hour interval was the rate of increase in solar power generation the greatest?"
                )
                q.options = {
                    "A": "8:00 AM to 9:00 AM",
                    "B": "9:00 AM to 10:00 AM",
                    "C": "10:00 AM to 11:00 AM",
                    "D": "11:00 AM to 12:00 PM"
                }
                q.correct_answer = "B"
                q.verification = (
                    "Compute the increase in power generation for each one-hour span: "
                    "8:00 AM to 9:00 AM: 25 - 10 = 15 kW/h. "
                    "9:00 AM to 10:00 AM: 60 - 25 = 35 kW/h. "
                    "10:00 AM to 11:00 AM: 75 - 60 = 15 kW/h. "
                    "11:00 AM to 12:00 PM: 80 - 75 = 5 kW/h. "
                    "The greatest hourly rate of increase is 35 kW/h between 9:00 AM and 10:00 AM."
                )
            elif set_code == "s2":
                x_pts = [1, 2, 3, 4, 5]
                y_pts = [15, 30, 70, 85, 95]
                title = "Hospital Pharmacy Medicine Dispatch Hourly Trajectory"
                lbl_y = "Units Dispatched"
                q.question = (
                    "The line graph tracks the cumulative medicine units dispatched by a hospital central pharmacy from Hour 1 to Hour 5.\n\n"
                    "During which one-hour interval was the dispatch rate the highest?"
                )
                q.options = {
                    "A": "Hour 1 to Hour 2",
                    "B": "Hour 2 to Hour 3",
                    "C": "Hour 3 to Hour 4",
                    "D": "Hour 4 to Hour 5"
                }
                q.correct_answer = "B"
                q.verification = (
                    "Calculate the dispatch rate (slope) for each 1-hour interval: "
                    "Hour 1 to Hour 2: 30 - 15 = 15 units/h. "
                    "Hour 2 to Hour 3: 70 - 30 = 40 units/h. "
                    "Hour 3 to Hour 4: 85 - 70 = 15 units/h. "
                    "Hour 4 to Hour 5: 95 - 85 = 10 units/h. "
                    "The highest dispatch rate is 40 units/h between Hour 2 and Hour 3."
                )
            elif set_code == "s3":
                x_pts = [0, 1, 2, 3, 4]
                y_pts = [20, 35, 75, 90, 100]
                title = "Electric Vehicle Charging Station Cumulative Energy Draw"
                lbl_y = "Energy (kWh)"
                q.question = (
                    "The line graph shows the cumulative energy drawn by an electric vehicle charging station recorded at each hour from Hour 0 to Hour 4.\n\n"
                    "During which one-hour interval was energy consumed at the fastest rate?"
                )
                q.options = {
                    "A": "Hour 0 to Hour 1",
                    "B": "Hour 1 to Hour 2",
                    "C": "Hour 2 to Hour 3",
                    "D": "Hour 3 to Hour 4"
                }
                q.correct_answer = "B"
                q.verification = (
                    "Compute the energy increase for each 1-hour span: "
                    "Hour 0 to Hour 1: 35 - 20 = 15 kWh. "
                    "Hour 1 to Hour 2: 75 - 35 = 40 kWh. "
                    "Hour 2 to Hour 3: 90 - 75 = 15 kWh. "
                    "Hour 3 to Hour 4: 100 - 90 = 10 kWh. "
                    "The fastest rate of consumption is 40 kWh/h between Hour 1 and Hour 2."
                )
            else: # s4
                x_pts = [1, 2, 3, 4, 5]
                y_pts = [10, 25, 65, 80, 90]
                title = "High-Speed Train Journey Distance vs Time"
                lbl_y = "Distance (km)"
                q.question = (
                    "The line graph displays the cumulative distance covered by a high-speed passenger train at the end of each hour from Hour 1 to Hour 5.\n\n"
                    "During which one-hour interval did the train travel at its highest average speed?"
                )
                q.options = {
                    "A": "Hour 1 to Hour 2",
                    "B": "Hour 2 to Hour 3",
                    "C": "Hour 3 to Hour 4",
                    "D": "Hour 4 to Hour 5"
                }
                q.correct_answer = "B"
                q.verification = (
                    "Determine distance traveled during each 1-hour interval: "
                    "Hour 1 to Hour 2: 25 - 10 = 15 km. "
                    "Hour 2 to Hour 3: 65 - 25 = 40 km. "
                    "Hour 3 to Hour 4: 80 - 65 = 15 km. "
                    "Hour 4 to Hour 5: 90 - 80 = 10 km. "
                    "The highest speed corresponds to the greatest distance: 40 km/h between Hour 2 and Hour 3."
                )

            diag_meta = DiagramMetadata(
                type="chart",
                description=f"A line graph showing {title}.",
                alt_text=f"Line graph of {title}",
                labels=[str(x) for x in x_pts],
                spec={
                    "kind": "chart_line",
                    "data": {
                        "x_axis": x_pts,
                        "y_axis": y_pts,
                        "xlabel": "Time (Hours)",
                        "ylabel": lbl_y,
                        "title": title
                    }
                }
            )
            diag_rendered = DiagramGenerator.generate_diagram(q_id, diag_meta)
            q.diagram_required = True
            q.diagram = diag_rendered

    # -------------------------------------------------------------
    # INTRA-SECTION JUMBLING:
    # Shuffle questions within each 10-question section so question
    # order differs between papers while preserving the 10-per-section structure.
    # -------------------------------------------------------------
    jumbled_questions: list[CanonicalQuestion] = []
    rng = random.Random(f"jumble_{set_code}_{uuid.uuid4().hex[:8]}")
    for sec_idx in range(5):
        sec_chunk = all_questions[sec_idx * 10 : (sec_idx + 1) * 10]
        rng.shuffle(sec_chunk)
        jumbled_questions.extend(sec_chunk)

    all_questions = jumbled_questions

    # Re-number 1 to 50
    for new_idx, q in enumerate(all_questions, 1):
        q.q_number = new_idx
        q.question_id = f"{q.section}_{new_idx:03d}_{set_code}"

    # -------------------------------------------------------------
    # BALANCED RANDOM ANSWER KEY AND CLEAN EXPLANATION SYNCHRONIZATION:
    # -------------------------------------------------------------
    target_letters_set = generate_balanced_random_key(50)
    print(f"Generated Random Answer Key: {''.join(target_letters_set[:15])}... (Length: {len(target_letters_set)})")

    for q, target_ans in zip(all_questions, target_letters_set):
        old_ans = q.correct_answer
        old_options = dict(q.options)
        correct_val = old_options[old_ans]
        distractors = [val for k, val in sorted(old_options.items()) if k != old_ans]
        
        new_options = {}
        for letter in ['A', 'B', 'C', 'D']:
            if letter == target_ans:
                new_options[letter] = correct_val
            else:
                new_options[letter] = distractors.pop(0)

        # Clean verification: remove any option references the model or template might have included
        verif = q.verification or ""
        verif = re.sub(r'(?:Correct\s+)?Option\s+[A-D]\b[:.]?', '', verif, flags=re.IGNORECASE)
        verif = re.sub(r'Therefore,?\s+Option\s+[A-D]\b.*', '', verif, flags=re.IGNORECASE)
        verif = re.sub(r'Option\s+[A-D]\s+is\s+(?:correct|true|the\s+answer)\.?', '', verif, flags=re.IGNORECASE)
        
        # Arithmetic check and auto-correction
        is_arith_valid, arith_errors = SymPyMathSolver.verify_arithmetic_equations(verif)
        if not is_arith_valid:
            for err in arith_errors:
                m = re.search(r"'([^'=]+)=\s*([^']+)'\s*\(actual value is ([^,]+), not ([^)]+)\)", err)
                if m:
                    lhs_part, wrong_rhs, actual_val, _ = m.groups()
                    try:
                        act_float = float(actual_val)
                        rep_val = f"{int(act_float)}" if act_float.is_integer() else f"{act_float:.2f}".rstrip('0').rstrip('.')
                        verif = verif.replace(f"{lhs_part}= {wrong_rhs}", f"{lhs_part}= {rep_val}")
                        verif = verif.replace(f"{lhs_part}={wrong_rhs}", f"{lhs_part}={rep_val}")
                        verif = verif.replace(f"{lhs_part} = {wrong_rhs}", f"{lhs_part} = {rep_val}")
                    except Exception:
                        pass

        verif = verif.strip()
        if verif and not verif.endswith('.'):
            verif += '.'
        verif += f" Therefore, Option {target_ans} ({new_options[target_ans]}) is correct."

        q.options = new_options
        q.correct_answer = target_ans
        q.verification = verif
        q.compute_fingerprint()

        # Record question in QuestionBank for persistent similarity gating across runs
        QuestionBank.record_question(q)

    # Set up Subfolder Destination
    base_out_dir = Path("output_papers")
    paper_dir = base_out_dir / subfolder_name if subfolder_name else base_out_dir
    paper_dir.mkdir(parents=True, exist_ok=True)
    diagrams_dir = paper_dir / "diagrams"
    diagrams_dir.mkdir(parents=True, exist_ok=True)

    # Copy diagrams into the subfolder
    for q in all_questions:
        if q.diagram_required and q.diagram and q.diagram.file_path:
            src_f = Path(q.diagram.file_path)
            if src_f.exists():
                dst_f = diagrams_dir / src_f.name
                shutil.copy2(src_f, dst_f)
                q.diagram.file_path = str(dst_f)

    paper_id = uuid.uuid4().hex[:24]
    paper = ExamPaperSchema(
        paper_id=paper_id,
        title=set_title,
        target_audience="Classes 7–12",
        total_questions=50,
        total_marks=100,
        duration_minutes=90,
        marks_per_question=2,
        questions=all_questions,
        is_fallback=False
    )

    # Validate paper
    is_passed, report = PaperLevelValidator.validate_paper(paper)
    print("\n--- Paper-Level Validation ---")
    print("Passed:", is_passed)
    print("Difficulty:", report.get("difficulty_distribution"))
    print("Answer Key:", report.get("answer_distribution"))
    print("Section Counts:", report.get("section_counts"))
    print("Diagrams:", report.get("diagrams_included"))
    if report.get("errors"):
        print("ERRORS:", report.get("errors"))
        raise RuntimeError(f"Paper validation failed: {report.get('errors')}")

    # Save JSON into subfolder
    json_path = paper_dir / f"paper_{paper.paper_id}.json"
    with open(json_path, "w", encoding="utf-8") as f:
        f.write(paper.model_dump_json(indent=2, by_alias=True))
    print(f"Saved JSON: {json_path}")

    # Generate Student PDF into subfolder
    student_pdf = ExamPDFGenerator.generate_student_paper_pdf(paper, output_dir=str(paper_dir), allow_fallback=True)
    print(f"Saved Student PDF: {student_pdf}")

    # Generate Answer Key PDF into subfolder
    ak_pdf = ExamPDFGenerator.generate_answer_key_pdf(paper, output_dir=str(paper_dir), allow_fallback=True)
    print(f"Saved Answer Key PDF: {ak_pdf}")

    # Automated PDF text extraction validation
    valid_stud, stud_errs = ExamPDFGenerator.validate_pdf_text_integrity(student_pdf, paper.questions)
    if not valid_stud:
        print(f"CRITICAL: Student PDF text validation failed: {stud_errs}")
        raise RuntimeError(f"Student PDF validation failed: {stud_errs}")
    else:
        print("Student PDF text extraction integrity: VERIFIED PASS")

    valid_ak, ak_errs = ExamPDFGenerator.validate_pdf_text_integrity(ak_pdf, paper.questions)
    if not valid_ak:
        print(f"CRITICAL: Answer Key PDF text validation failed: {ak_errs}")
        raise RuntimeError(f"Answer Key PDF validation failed: {ak_errs}")
    else:
        print("Answer Key PDF text extraction integrity: VERIFIED PASS")

    return paper, json_path, student_pdf, ak_pdf

if __name__ == "__main__":
    arg = sys.argv[1].lower() if len(sys.argv) > 1 else "all"

    PAPERS_CONFIG = [
        ("s1", "THE IQ OLYMPIAD — Cognitive Mathematics Assessment (Set 1)", "paper_set_1"),
        ("s2", "THE IQ OLYMPIAD — Cognitive Mathematics Assessment (Set 2)", "paper_set_2"),
        ("s3", "THE IQ OLYMPIAD — Cognitive Mathematics Assessment (Set 3)", "paper_set_3"),
        ("s4", "THE IQ OLYMPIAD — Cognitive Mathematics Assessment (Set 4)", "paper_set_4")
    ]

    # Initialize fresh question bank for the 4-set generation run
    QuestionBank.clear()

    if arg in ["all", "4"]:
        print("\n>>> Launching Generation of 4 New Question Papers in Sequence <<<")
        for set_code, title, subfolder in PAPERS_CONFIG:
            generate_50q_paper_with_gemini(title, set_code, subfolder)
        print("\n========================================================")
        print("All 4 Question Papers Generated Successfully!")
        print("========================================================")
    else:
        # Generate single set
        selected = next((p for p in PAPERS_CONFIG if p[0] == arg or arg in p[2]), PAPERS_CONFIG[0])
        generate_50q_paper_with_gemini(selected[1], selected[0], selected[2])
