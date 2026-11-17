from typing import Any, Dict, Optional, Tuple

from src.schemas.question import DiagramMetadata
from src.diagrams.generator import DiagramGenerator

# 50 Distinct Cognitive Questions for Classes 7-12
# 10 questions per section, each with:
# - question: clean text with no internal metadata leaks and no programmer syntax
# - options: Dict[str, str] with 4 distinct plausible choices
# - correct_answer: exactly one letter ("A", "B", "C", "D")
# - verification: clear step-by-step mathematical proof
# - diag_meta: Optional DiagramMetadata
# - diag_required: bool

COGNITIVE_BANK = {
    "THINK": [
        # Q1: Figure series — arrow rotation (visual, no number arithmetic)
        {
            "question": "An arrow turns 45° clockwise in each step of the figure series below. Which way does the 5th figure point?",
            "options": {"A": "Left", "B": "Up", "C": "Right", "D": "Down"},
            "correct_answer": "A",
            "verification": "Step 1: Figure 1 points Up (0°). Each step adds 45° clockwise.\nStep 2: After 4 steps the 5th figure is at 4 × 45° = 180° from the start, which is Left.\nTherefore, option A is correct.",
            "diag": {
                "kind": "arrow_series",
                "desc": "Figure series of an arrow turning 45 degrees clockwise each step; fifth figure marked as question",
                "data": {"start_angle": 90, "step_deg": -45, "shown": 4, "ask": 5}
            }
        },
        # Q2: Counting figures — square with both diagonals
        {
            "question": "Look at the figure: a square with both diagonals drawn. How many triangles are there in the figure?",
            "options": {"A": "4", "B": "6", "C": "8", "D": "10"},
            "correct_answer": "C",
            "verification": "Step 1: The two diagonals divide the square into 4 small triangles that meet at the centre.\nStep 2: Each pair of adjacent small triangles forms a larger triangle, giving 4 more triangles.\nStep 3: Total triangles = 4 + 4 = 8.\nTherefore, option C is correct.",
            "diag": {
                "kind": "counting_figures",
                "desc": "A square with both diagonals drawn for triangle counting",
                "data": {"style": "square_diagonals"}
            }
        },
        # Q3: Matchstick pattern — 4 squares in a row
        {
            "question": "How many matchsticks are needed to make 4 equal squares placed side by side in a single row (as shown)?",
            "options": {"A": "12", "B": "13", "C": "16", "D": "15"},
            "correct_answer": "B",
            "verification": "Step 1: The first square needs 4 matchsticks.\nStep 2: Each extra square shares one side and needs 3 more matchsticks.\nStep 3: For 4 squares: 4 + 3 × 3 = 13.\nTherefore, option B is correct.",
            "diag": {
                "kind": "matchstick",
                "desc": "Four equal squares in a row made of matchsticks",
                "data": {"squares": 4}
            }
        },
        # Q4: Paper folding — hole punch
        {
            "question": "A square sheet of paper is folded in half twice (first vertically, then horizontally). One hole is punched through all layers near a corner of the folded packet. How many holes appear when the sheet is fully unfolded?",
            "options": {"A": "1", "B": "2", "C": "4", "D": "8"},
            "correct_answer": "C",
            "verification": "Step 1: Each fold doubles the number of layers. Two folds give 2 × 2 = 4 layers.\nStep 2: One punch through all 4 layers creates 4 holes when unfolded.\nTherefore, option C is correct.",
            "diag": {
                "kind": "paper_fold",
                "desc": "Paper folding sequence with a single hole punched in the folded packet",
                "data": {"folds": 2}
            }
        },
        # Q5: Mirror image — clock
        {
            "question": "A clock shows 3:40. What time does its mirror image show?",
            "options": {"A": "8:20", "B": "9:20", "C": "8:40", "D": "7:20"},
            "correct_answer": "A",
            "verification": "Step 1: A vertical mirror maps clock time T to (11:60 − T).\nStep 2: 11:60 − 3:40 = 8:20.\nTherefore, option A is correct.",
            "diag": {
                "kind": "mirror_clock",
                "desc": "A clock face showing 3:40 beside a vertical mirror plane",
                "data": {"hour": 3, "minute": 40}
            }
        },
        # Q6: Painted cube
        {
            "question": "A 3×3×3 cube is painted on all outer faces and then cut into 27 unit cubes. How many small cubes have exactly 2 faces painted?",
            "options": {"A": "8", "B": "12", "C": "6", "D": "24"},
            "correct_answer": "B",
            "verification": "Step 1: Cubes with exactly 2 painted faces sit on the middle of each edge of the large cube.\nStep 2: A cube has 12 edges, and each edge midpoint contributes 1 such unit cube.\nStep 3: Total = 12.\nTherefore, option B is correct.",
            "diag": {
                "kind": "painted_cube",
                "desc": "A 3 by 3 by 3 cube with outer faces painted, shown as a lattice of unit cubes",
                "data": {"n": 3}
            }
        },
        # Q7: Dice — opposite faces sum to 7
        {
            "question": "On a standard die, opposite faces add to 7. Two views of the same die are shown. Which face is opposite to 2?",
            "options": {"A": "3", "B": "4", "C": "5", "D": "6"},
            "correct_answer": "C",
            "verification": "Step 1: Opposite faces of a standard die sum to 7, so 2 is opposite 5.\nStep 2: The two views are consistent with faces 1, 2, 3, 4, 6 visible around the die and 5 never adjacent to 2.\nTherefore, option C is correct.",
            "diag": {
                "kind": "dice_views",
                "desc": "Two orthographic views of the same standard die",
                "data": {
                    "view1": {"front": 2, "top": 1, "right": 3},
                    "view2": {"front": 4, "top": 1, "right": 2}
                }
            }
        },
        # Q8: Odd one out — line of symmetry
        {
            "question": "Four figures are shown. Three of them have at least one line of symmetry. Which figure is the odd one out?",
            "options": {"A": "Figure 1", "B": "Figure 2", "C": "Figure 3", "D": "Figure 4"},
            "correct_answer": "C",
            "verification": "Step 1: Figure 1 (square), Figure 2 (equilateral triangle), and Figure 4 (circle) each have a line of symmetry.\nStep 2: Figure 3 (scalene triangle / irregular quadrilateral mark) has no line of symmetry.\nTherefore, option C is correct.",
            "diag": {
                "kind": "odd_one_out",
                "desc": "Four shapes where three have a line of symmetry and one does not",
                "data": {"odd_index": 2}
            }
        },
        # Q9: Embedded figure counting (visual)
        {
            "question": "In the figure of a large equilateral triangle divided into 4 smaller equilateral triangles of equal size (by joining the midpoints), how many equilateral triangles are there in total?",
            "options": {"A": "4", "B": "5", "C": "6", "D": "3"},
            "correct_answer": "B",
            "verification": "Step 1: Joining the midpoints divides the large equilateral triangle into 4 smaller congruent equilateral triangles.\nStep 2: Adding the outer large triangle gives 4 + 1 = 5 equilateral triangles in total.\nTherefore, option B is correct.",
            "diag": {
                "kind": "counting_figures",
                "desc": "Large equilateral triangle divided by joining midpoints into four smaller equilateral triangles",
                "data": {"style": "triangle_midpoints"}
            }
        },
        # Q10: Mirror / water image of an arrow figure
        {
            "question": "Which option shows the correct mirror image of the arrow figure when the mirror is placed vertically to the right of the figure?",
            "options": {"A": "Arrow pointing up-left", "B": "Arrow pointing up-right", "C": "Arrow pointing down-left", "D": "Arrow pointing down-right"},
            "correct_answer": "B",
            "verification": "Step 1: A vertical mirror on the right reverses left and right but keeps up and down.\nStep 2: An arrow that points up-left becomes an arrow that points up-right.\nTherefore, option B is correct.",
            "diag": {
                "kind": "mirror_arrow",
                "desc": "An arrow figure with a vertical mirror plane on its right",
                "data": {"source_angle": 135}
            }
        }
    ],

    "ANALYSE": [
        # Q11: Bar chart comparison (Books read)
        {
            "question": "The bar chart shows the number of books read by four students: Alice (8), Bob (12), Clara (5), and David (15).\n\nHow many more books did Bob and David read combined than Alice and Clara read combined?",
            "options": {"A": "12", "B": "27", "C": "14", "D": "16"},
            "correct_answer": "C",
            "verification": "Step 1: Read values from chart: Alice = 8, Bob = 12, Clara = 5, David = 15.\nStep 2: Combined total for Bob and David = 12 + 15 = 27.\nStep 3: Combined total for Alice and Clara = 8 + 5 = 13.\nStep 4: Difference = 27 - 13 = 14 books.\nTherefore, option C is correct.",
            "diag": {
                "kind": "chart_bar",
                "categories": ["Alice", "Bob", "Clara", "David"],
                "values": [8, 12, 5, 15],
                "title": "Books Read by Students",
                "ylabel": "Number of Books",
                "desc": "A vertical bar chart showing books read: Alice (8), Bob (12), Clara (5), David (15)"
            }
        },
        # Q12: 4-team medal table
        {
            "question": "The table below shows the number of Gold and Silver medals won by four school teams:\n\n| School Team | Gold Medals | Silver Medals |\n| :--- | :---: | :---: |\n| Team Alpha | 6 | 4 |\n| Team Beta | 3 | 8 |\n| Team Gamma | 5 | 5 |\n| Team Delta | 7 | 2 |\n\nWhich team won strictly more Silver medals than Gold medals?",
            "options": {"A": "Team Alpha", "B": "Team Gamma", "C": "Team Delta", "D": "Team Beta"},
            "correct_answer": "D",
            "verification": "Step 1: Inspect medals for each team:\n- Team Alpha: 6 Gold, 4 Silver (Silver < Gold)\n- Team Beta: 3 Gold, 8 Silver (8 > 3: Silver > Gold)\n- Team Gamma: 5 Gold, 5 Silver (Silver = Gold)\n- Team Delta: 7 Gold, 2 Silver (Silver < Gold)\nStep 2: Only Team Beta won strictly more Silver than Gold.\nTherefore, option D is correct."
        },
        # Q13: Robot Coordinate Grid
        {
            "question": "A robot starts at point (1, 2) on a coordinate grid. It executes a sequence of 6 moves following the pattern shown below:\n\n| Move Number | Direction | Distance Moved |\n| :---: | :---: | :---: |\n| Move 1 | Right | 2 units |\n| Move 2 | Up | 3 units |\n| Move 3 | Right | 4 units |\n| Move 4 | Up | 5 units |\n| Move 5 | Right | 6 units |\n| Move 6 | Up | 7 units |\n\nWhat are the coordinates (x, y) of the robot after completing all 6 moves?",
            "options": {"A": "(13, 17)", "B": "(13, 15)", "C": "(11, 17)", "D": "(15, 17)"},
            "correct_answer": "A",
            "verification": "Step 1: Track horizontal movements: Initial x = 1. Moves 1, 3, 5 move right: 1 + 2 + 4 + 6 = 13.\nStep 2: Track vertical movements: Initial y = 2. Moves 2, 4, 6 move up: 2 + 3 + 5 + 7 = 17.\nStep 3: Final coordinates are (13, 17).\nTherefore, option A is correct."
        },
        # Q14: Department Bar Chart (Strictly unique values)
        {
            "question": "Refer to the figure displaying department performance counts. Which department recorded a metric value of exactly 76?",
            "options": {"A": "Department P", "B": "Department Q", "C": "Department R", "D": "Department S"},
            "correct_answer": "B",
            "verification": "Step 1: Inspect the bar heights for each department: Dept P = 45, Dept Q = 76, Dept R = 62, Dept S = 90.\nStep 2: Target metric 76 corresponds to Department Q.\nTherefore, option B is correct.",
            "diag": {
                "kind": "chart_bar",
                "categories": ["Dept P", "Dept Q", "Dept R", "Dept S"],
                "values": [45, 76, 62, 90],
                "title": "Department Performance Counts",
                "ylabel": "Performance Score",
                "desc": "Bar chart showing performance scores: Dept P (45), Dept Q (76), Dept R (62), Dept S (90)"
            }
        },
        # Q15: Temperature time interval table
        {
            "question": "The table below records ambient temperatures at different times of day:\n\n| Time of Day | Temperature (°C) |\n| :--- | :---: |\n| 6:00 AM | 12 |\n| 9:00 AM | 18 |\n| 12:00 PM | 25 |\n| 3:00 PM | 22 |\n| 6:00 PM | 16 |\n\nDuring which 3-hour interval was the increase in temperature the greatest?",
            "options": {"A": "6:00 AM to 9:00 AM", "B": "12:00 PM to 3:00 PM", "C": "3:00 PM to 6:00 PM", "D": "9:00 AM to 12:00 PM"},
            "correct_answer": "D",
            "verification": "Step 1: Calculate temperature changes across each 3-hour interval:\n- 6:00 AM to 9:00 AM: 18 - 12 = +6°C\n- 9:00 AM to 12:00 PM: 25 - 18 = +7°C (greatest increase)\n- 12:00 PM to 3:00 PM: 22 - 25 = -3°C (decrease)\n- 3:00 PM to 6:00 PM: 16 - 22 = -6°C (decrease)\nStep 2: The largest increase (+7°C) occurred from 9:00 AM to 12:00 PM.\nTherefore, option D is correct."
        },
        # Q16: Survey / Overlap
        {
            "question": "In a school group of 30 students, 18 play chess, 15 play badminton, and 4 play neither sport. How many students play both chess and badminton?",
            "options": {"A": "7", "B": "5", "C": "9", "D": "11"},
            "correct_answer": "A",
            "verification": "Step 1: Total students playing at least one sport = 30 - 4 = 26.\nStep 2: Using the principle of inclusion-exclusion: n(Chess or Badminton) = n(Chess) + n(Badminton) - n(Both).\nStep 3: 26 = 18 + 15 - n(Both) = 33 - n(Both) -> n(Both) = 33 - 26 = 7.\nTherefore, option A is correct."
        },
        # Q17: Frequency Distribution (Mean)
        {
            "question": "The table shows the score distribution of 20 students in a 5-question math challenge:\n\n| Score | Number of Students |\n| :---: | :---: |\n| 2 | 4 |\n| 3 | 6 |\n| 4 | 8 |\n| 5 | 2 |\n\nWhat is the mean score of the 20 students?",
            "options": {"A": "3.2", "B": "3.4", "C": "3.6", "D": "3.8"},
            "correct_answer": "B",
            "verification": "Step 1: Compute total marks: (2 × 4) + (3 × 6) + (4 × 8) + (5 × 2) = 8 + 18 + 32 + 10 = 68.\nStep 2: Divide by total students: 68 / 20 = 3.4.\nTherefore, option B is correct."
        },
        # Q18: Weekly electricity step chart
        {
            "question": "A household recorded its electricity consumption over four consecutive weeks: Week 1 (120 kWh), Week 2 (150 kWh), Week 3 (110 kWh), and Week 4 (180 kWh). What was the average weekly consumption over the 4-week period?",
            "options": {"A": "130 kWh", "B": "135 kWh", "C": "140 kWh", "D": "145 kWh"},
            "correct_answer": "C",
            "verification": "Step 1: Sum the weekly consumption: 120 + 150 + 110 + 180 = 560 kWh.\nStep 2: Divide by 4 weeks: 560 / 4 = 140 kWh.\nTherefore, option C is correct."
        },
        # Q19: Multi-stage travel table
        {
            "question": "A delivery vehicle completes a trip in three stages:\n- Stage 1: Travels at 40 km/h for 2 hours\n- Stage 2: Travels at 60 km/h for 3 hours\n- Stage 3: Stops for a 1-hour rest\nWhat is the total distance traveled during the trip?",
            "options": {"A": "240 km", "B": "260 km", "C": "280 km", "D": "300 km"},
            "correct_answer": "B",
            "verification": "Step 1: Distance for Stage 1 = 40 × 2 = 80 km.\nStep 2: Distance for Stage 2 = 60 × 3 = 180 km.\nStep 3: Distance for Stage 3 = 0 km.\nStep 4: Total distance = 80 + 180 = 260 km.\nTherefore, option B is correct."
        },
        # Q20: Two-way contingency table
        {
            "question": "A library contains 100 books classified by type and language:\n\n| Category | English | Regional Language |\n| :--- | :---: | :---: |\n| Fiction | 40 | 20 |\n| Non-Fiction | 30 | 10 |\n\nWhat percentage of all books in the library are Non-Fiction?",
            "options": {"A": "40%", "B": "30%", "C": "50%", "D": "60%"},
            "correct_answer": "A",
            "verification": "Step 1: Total Non-Fiction books = 30 + 10 = 40.\nStep 2: Total books in library = 40 + 20 + 30 + 10 = 100.\nStep 3: Percentage = (40 / 100) × 100% = 40%.\nTherefore, option A is correct."
        }
    ],

    "SOLVE": [
        # Q21: Work rate problem
        {
            "question": "A standard water pump can fill a reservoir in 6 hours, while a high-speed pump can fill the same reservoir in 3 hours. If both pumps operate together, how many hours will it take to fill the reservoir?",
            "options": {"A": "2 hours", "B": "3 hours", "C": "4.5 hours", "D": "1.5 hours"},
            "correct_answer": "A",
            "verification": "Step 1: Standard pump rate = 1/6 reservoir/hour. High-speed pump rate = 1/3 = 2/6 reservoir/hour.\nStep 2: Combined rate = 1/6 + 2/6 = 3/6 = 1/2 reservoir/hour.\nStep 3: Total time required = 1 / (1/2) = 2 hours.\nTherefore, option A is correct."
        },
        # Q22: Layover train travel
        {
            "question": "A train departs from Station A at 8:30 AM heading toward Station B. The journey consists of three stages:\n1. Travels 60 km at an average speed of 40 km/h\n2. Stops at an intermediate station for 30 minutes\n3. Travels the remaining 90 km at 90 km/h\nAt what time does the train arrive at Station B?",
            "options": {"A": "11:15 AM", "B": "12:00 PM", "C": "11:30 AM", "D": "11:45 AM"},
            "correct_answer": "C",
            "verification": "Step 1: Stage 1 time = 60 / 40 = 1.5 hours (1 hour 30 min).\nStep 2: Stage 2 stop = 30 minutes (0.5 hours).\nStep 3: Stage 3 time = 90 / 90 = 1.0 hour (1 hour).\nStep 4: Total duration = 1.5 + 0.5 + 1.0 = 3.0 hours.\nStep 5: Arrival time = 8:30 AM + 3 hours = 11:30 AM.\nTherefore, option C is correct."
        },
        # Q23: Cost optimization
        {
            "question": "A carpenter needs 10 identical wooden boards for a project. A bundle of 4 boards costs $12, while single boards cost $4 each. What is the lowest total cost to purchase all 10 boards?",
            "options": {"A": "$30", "B": "$36", "C": "$34", "D": "$32"},
            "correct_answer": "D",
            "verification": "Step 1: Bundle price per board = 12 / 4 = $3, which is cheaper than the single board price ($4).\nStep 2: Buy 2 bundles to obtain 8 boards: 2 × $12 = $24.\nStep 3: Buy remaining 2 boards individually: 2 × $4 = $8.\nStep 4: Total minimum cost = $24 + $8 = $32.\nTherefore, option D is correct."
        },
        # Q24: Perimeter vs area integer rectangle
        {
            "question": "A rectangular garden has an integer perimeter of 24 meters. What is the maximum possible area of the garden in square meters?",
            "options": {"A": "32 square meters", "B": "36 square meters", "C": "35 square meters", "D": "40 square meters"},
            "correct_answer": "B",
            "verification": "Step 1: Perimeter formula: 2(length + width) = 24 -> length + width = 12 meters.\nStep 2: For fixed sum, product is maximized when dimensions are equal: length = width = 6 meters.\nStep 3: Maximum area = 6 × 6 = 36 square meters.\nTherefore, option B is correct."
        },
        # Q25: Age word problem
        {
            "question": "A mother is currently 4 times as old as her son. In 12 years, she will be twice as old as her son. How old is the son now?",
            "options": {"A": "6 years", "B": "8 years", "C": "10 years", "D": "12 years"},
            "correct_answer": "A",
            "verification": "Step 1: Let the son's current age be S. The mother's current age is 4S.\nStep 2: In 12 years: 4S + 12 = 2(S + 12).\nStep 3: 4S + 12 = 2S + 24 -> 2S = 12 -> S = 6 years.\nTherefore, option A is correct."
        },
        # Q26: Mixture dilution
        {
            "question": "A container holds 40 liters of a solution that is 20% acid by volume. How many liters of pure water must be added to dilute the solution to 10% acid?",
            "options": {"A": "30 liters", "B": "40 liters", "C": "50 liters", "D": "20 liters"},
            "correct_answer": "B",
            "verification": "Step 1: Amount of pure acid = 20% of 40 = 0.20 × 40 = 8 liters.\nStep 2: Let total new volume be V. For 10% concentration: 8 / V = 0.10 -> V = 80 liters.\nStep 3: Volume of water to add = 80 - 40 = 40 liters.\nTherefore, option B is correct."
        },
        # Q27: Proportional division
        {
            "question": "A cash prize of $450 is shared among three team members in the ratio 2 : 3 : 4. What is the value of the largest share?",
            "options": {"A": "$150", "B": "$180", "C": "$160", "D": "$200"},
            "correct_answer": "D",
            "verification": "Step 1: Total ratio parts = 2 + 3 + 4 = 9 parts.\nStep 2: Value per part = $450 / 9 = $50.\nStep 3: Largest share corresponds to 4 parts: 4 × $50 = $200.\nTherefore, option D is correct."
        },
        # Q28: Upstream vs Downstream
        {
            "question": "A motorboat travels at 15 km/h in still water. If the river current flows at 3 km/h, how long will the boat take to travel 36 km downstream?",
            "options": {"A": "1.5 hours", "B": "2.5 hours", "C": "2.0 hours", "D": "3.0 hours"},
            "correct_answer": "C",
            "verification": "Step 1: Downstream speed = boat speed + current speed = 15 + 3 = 18 km/h.\nStep 2: Time = distance / speed = 36 / 18 = 2.0 hours.\nTherefore, option C is correct."
        },
        # Q29: Tiered pricing
        {
            "question": "A delivery service charges a flat fee of $5 for the first 2 kilometers and $1.50 for each additional kilometer. What is the total delivery cost for a distance of 8 kilometers?",
            "options": {"A": "$12.00", "B": "$13.50", "C": "$15.00", "D": "$14.00"},
            "correct_answer": "D",
            "verification": "Step 1: First 2 kilometers cost $5.00.\nStep 2: Remaining distance = 8 - 2 = 6 kilometers.\nStep 3: Additional cost = 6 × $1.50 = $9.00.\nStep 4: Total cost = $5.00 + $9.00 = $14.00.\nTherefore, option D is correct."
        },
        # Q30: Combinatorial handshake
        {
            "question": "At a science fair, 8 participants meet and each participant shakes hands exactly once with every other participant. How many handshakes occur in total?",
            "options": {"A": "16", "B": "24", "C": "28", "D": "32"},
            "correct_answer": "C",
            "verification": "Step 1: The number of distinct pairs from 8 people is given by 8 × 7 / 2.\nStep 2: 8 × 7 / 2 = 56 / 2 = 28 handshakes.\nTherefore, option C is correct."
        }
    ],

    "DECIDE": [
        # Q31: Parity counterexample
        {
            "question": "A student claims: \"Multiplying any whole number by 5 always results in an even number.\"\n\nWhich statement correctly evaluates this claim?",
            "options": {
                "A": "The claim is correct because 5 is a prime number.",
                "B": "The claim is correct because 5 × 2 = 10 is even.",
                "C": "The claim is correct because all multiples of 5 end in 0.",
                "D": "The claim is incorrect because 3 × 5 = 15, which is an odd number."
            },
            "correct_answer": "D",
            "verification": "Step 1: A universal claim that all multiples are even requires only a single counterexample to disprove.\nStep 2: 3 × 5 = 15 is an odd number, disproving the claim.\nStep 3: Testing single positive examples like 5 × 2 = 10 does not prove a universal assertion.\nTherefore, option D is correct."
        },
        # Q32: Divisibility counterexample
        {
            "question": "Maya wants to disprove the claim: \"Every integer divisible by 4 is also divisible by 8.\" Which number provides a valid counterexample?",
            "options": {"A": "16", "B": "12", "C": "24", "D": "32"},
            "correct_answer": "B",
            "verification": "Step 1: A valid counterexample must satisfy the premise (divisible by 4) but violate the conclusion (not divisible by 8).\nStep 2: 12 is divisible by 4 (12 / 4 = 3) but is NOT divisible by 8 (12 / 8 = 1.5).\nStep 3: 16, 24, and 32 are all divisible by both 4 and 8, so they cannot disprove the statement.\nTherefore, option B is correct."
        },
        # Q33: Data sufficiency (Highest quiz score)
        {
            "question": "Four students—Alex, Ben, Chloe, and Dana—scored different marks in a quiz. We want to determine who scored the highest.\nStatement 1: Alex scored higher than Ben and Chloe.\nStatement 2: Dana scored lower than Chloe.\nWhich statement(s) are sufficient to answer who scored highest?",
            "options": {
                "A": "Both statements together are sufficient, but neither statement alone is sufficient.",
                "B": "Statement 1 alone is sufficient, but Statement 2 alone is not.",
                "C": "Statement 2 alone is sufficient, but Statement 1 alone is not.",
                "D": "Both statements together are NOT sufficient to determine who scored highest."
            },
            "correct_answer": "A",
            "verification": "Step 1: Statement 1 tells us Alex > Ben and Alex > Chloe, but does not compare Alex with Dana. Insufficient alone.\nStep 2: Statement 2 tells us Chloe > Dana, but gives no information about Alex or Ben. Insufficient alone.\nStep 3: Combining both: Alex > Chloe and Chloe > Dana, so Alex > Dana. Since Alex is also greater than Ben and Chloe, Alex has the highest score.\nTherefore, option A is correct."
        },
        # Q34: Geometric converse
        {
            "question": "Consider the statement: \"If a quadrilateral is a square, then all four of its interior angles are right angles.\"\n\nWhich of the following statements represents the logical converse of this statement?",
            "options": {
                "A": "If a quadrilateral is not a square, then its angles are not right angles.",
                "B": "If a quadrilateral has four right angles, then it is a rectangle.",
                "C": "If all four interior angles of a quadrilateral are right angles, then it is a square.",
                "D": "If the angles of a quadrilateral are not right angles, then it is not a square."
            },
            "correct_answer": "C",
            "verification": "Step 1: The converse of an implication 'If P, then Q' is 'If Q, then P'.\nStep 2: Here P is 'quadrilateral is a square' and Q is 'all four angles are right angles'.\nStep 3: The converse is: 'If all four interior angles are right angles, then the quadrilateral is a square.'\nTherefore, option C is correct."
        },
        # Q35: Statistical reasoning
        {
            "question": "In a class of 20 students, the mean test score increased by exactly 2 marks after a recalculation. Which deduction must be mathematically true?",
            "options": {
                "A": "Every student in the class had their score increased by 2 marks.",
                "B": "The sum of the scores of all 20 students increased by 40 marks.",
                "C": "Exactly one student received 40 extra marks.",
                "D": "The median score of the class must also increase by 2 marks."
            },
            "correct_answer": "B",
            "verification": "Step 1: Mean = Total Marks / Number of Students.\nStep 2: New Mean - Old Mean = (New Total - Old Total) / 20 = 2 marks.\nStep 3: Increase in Total Marks = 20 × 2 = 40 marks.\nTherefore, option B is correct."
        },
        # Q36: Triangle inequality
        {
            "question": "Can a valid triangle be constructed with side lengths 4 cm, 7 cm, and 12 cm?",
            "options": {
                "A": "Yes, because all three side lengths are positive integers.",
                "B": "Yes, because 12 is greater than both 4 and 7.",
                "C": "No, because 12 is an even number while 7 is odd.",
                "D": "No, because the sum of 4 and 7 is strictly less than 12."
            },
            "correct_answer": "D",
            "verification": "Step 1: The Triangle Inequality Theorem requires the sum of any two sides to be strictly greater than the third side.\nStep 2: Here, 4 + 7 = 11, which is strictly less than 12 (11 < 12).\nStep 3: Therefore, the two shorter sides cannot meet to close the triangle.\nTherefore, option D is correct."
        },
        # Q37: Integer product parity sufficiency
        {
            "question": "Given that x and y are positive integers, is the product xy an even number?\nStatement 1: x is an even number.\nStatement 2: y is an odd number.\nWhich statement(s) are sufficient to determine whether xy is even?",
            "options": {
                "A": "Statement 2 alone is sufficient, but Statement 1 alone is not.",
                "B": "Both statements together are NOT sufficient.",
                "C": "Statement 1 alone is sufficient, but Statement 2 alone is not.",
                "D": "Both statements together are needed."
            },
            "correct_answer": "C",
            "verification": "Step 1: Statement 1 states x is even (x = 2k). The product xy = 2ky is a multiple of 2, so xy is definitely even regardless of y. Statement 1 is sufficient alone.\nStep 2: Statement 2 states y is odd. If x is even, xy is even; if x is odd, xy is odd. Statement 2 is insufficient alone.\nTherefore, option C is correct."
        },
        # Q38: Logical syllogism
        {
            "question": "Consider two verified rules:\n1. All items in Section A are multiple-choice questions.\n2. Some multiple-choice questions contain visual diagrams.\nWhich conclusion is logically guaranteed to be true?",
            "options": {
                "A": "Some questions in the assessment are multiple-choice questions.",
                "B": "All multiple-choice questions belong to Section A.",
                "C": "All items in Section A contain visual diagrams.",
                "D": "No items outside Section A contain visual diagrams."
            },
            "correct_answer": "A",
            "verification": "Step 1: From Rule 1, every item in Section A is a multiple-choice question. Since Section A exists, there are multiple-choice questions.\nStep 2: Options B, C, and D assert unwarranted universal or negative statements.\nTherefore, option A is correct."
        },
        # Q39: Perimeter vs Area sufficiency
        {
            "question": "Is knowing the perimeter of a rectangle sufficient to determine its area?",
            "options": {
                "A": "Yes, because area always equals (perimeter / 4)^2.",
                "B": "Yes, because perimeter directly fixes both length and width.",
                "C": "No, because different rectangles with the same perimeter can have different areas.",
                "D": "No, because area requires knowing at least one interior angle measure."
            },
            "correct_answer": "C",
            "verification": "Step 1: Consider perimeter P = 20. Possible integer rectangles: 9 × 1 has area 9; 6 × 4 has area 24; 5 × 5 has area 25.\nStep 2: Different rectangles with identical perimeter produce distinct areas.\nStep 3: Perimeter alone is insufficient to fix the area.\nTherefore, option C is correct."
        },
        # Q40: Prime conjecture disproof
        {
            "question": "Euler's formula f(n) = n^2 + n + 41 produces prime numbers for many positive integers n. For which of the following values of n does this formula fail to produce a prime number?",
            "options": {"A": "n = 1", "B": "n = 2", "C": "n = 3", "D": "n = 41"},
            "correct_answer": "D",
            "verification": "Step 1: For n = 41: f(41) = 41^2 + 41 + 41 = 41 × (41 + 1 + 1) = 41 × 43.\nStep 2: Since 41 × 43 is composite (divisible by 41 and 43), f(41) is not prime.\nStep 3: For n = 1 (43), n = 2 (47), n = 3 (53), the outputs are all prime.\nTherefore, option D is correct."
        }
    ],

    "CREATE": [
        # Q41: Custom operator construction
        {
            "question": "Construct an expression in a custom code system where two operations are defined:\n• The symbol [+] represents addition (+)\n• The symbol [*] represents multiplication (×)\nWhich of the following expressions evaluates to 18?",
            "options": {
                "A": "(5 [*] 4) [+] 2",
                "B": "(5 [+] 4) [*] 2",
                "C": "(5 [+] 2) [*] 2",
                "D": "(5 [*] 2) [+] 4"
            },
            "correct_answer": "B",
            "verification": "Step 1: Evaluate option B: (5 [+] 4) [*] 2 = (5 + 4) × 2 = 9 × 2 = 18.\nStep 2: Evaluate option A: (5 × 4) + 2 = 22.\nStep 3: Evaluate option C: (5 + 2) × 2 = 14.\nStep 4: Evaluate option D: (5 × 2) + 4 = 14.\nTherefore, option B is correct."
        },
        # Q42: Total squares on 3x3 grid
        {
            "question": "In constructing a square grid pattern, how many squares of any size are there in total on a standard 3-by-3 grid?",
            "options": {"A": "14", "B": "9", "C": "10", "D": "13"},
            "correct_answer": "A",
            "verification": "Step 1: 1×1 squares = 3 × 3 = 9.\nStep 2: 2×2 squares = 2 × 2 = 4.\nStep 3: 3×3 squares = 1 × 1 = 1.\nStep 4: Total squares = 9 + 4 + 1 = 14.\nTherefore, option A is correct."
        },
        # Q43: Set partitioning
        {
            "question": "The set S = {1, 2, 3, 4, 5, 6, 7, 8, 9} has a total sum of 45 and is partitioned into three disjoint subsets with equal sum 15. If one subset contains {1, 9}, which remaining integer must be chosen to complete this partition?",
            "options": {"A": "3", "B": "4", "C": "6", "D": "5"},
            "correct_answer": "D",
            "verification": "Step 1: The target sum for each subset is 15.\nStep 2: The given subset already has elements 1 and 9, which sum to 1 + 9 = 10.\nStep 3: The remaining element must be 15 - 10 = 5.\nTherefore, option D is correct."
        },
        # Q44: Magic square completion
        {
            "question": "Construct a 3-by-3 magic square using integers 1 to 9 where every row, column, and diagonal sums to 15. The center cell contains 5. If the top-left corner contains 8, what number must be placed in the bottom-right corner to complete the arrangement?",
            "options": {"A": "4", "B": "6", "C": "2", "D": "3"},
            "correct_answer": "C",
            "verification": "Step 1: The main diagonal consists of top-left (8), center (5), and bottom-right (x).\nStep 2: The sum of this diagonal must equal 15: 8 + 5 + x = 15.\nStep 3: 13 + x = 15 -> x = 2.\nTherefore, option C is correct."
        },
        # Q45: Hexagon diagonals
        {
            "question": "A regular hexagon has 6 vertices. How many straight diagonals can be constructed between its vertices?",
            "options": {"A": "9", "B": "6", "C": "12", "D": "15"},
            "correct_answer": "A",
            "verification": "Step 1: The formula for diagonals in an n-sided polygon is D = n(n - 3) / 2.\nStep 2: For a hexagon, n = 6: D = 6 × (6 - 3) / 2 = 6 × 3 / 2 = 9.\nTherefore, option A is correct."
        },
        # Q46: Digit permutations
        {
            "question": "Construct distinct 3-digit numbers using the digits 2, 5, and 8, where each digit is used exactly once. How many such numbers can be arranged?",
            "options": {"A": "9", "B": "3", "C": "6", "D": "8"},
            "correct_answer": "C",
            "verification": "Step 1: The number of distinct permutations of 3 unique non-zero digits is 3! (3 factorial).\nStep 2: 3! = 3 × 2 × 1 = 6 numbers (258, 285, 528, 582, 825, 852).\nTherefore, option C is correct."
        },
        # Q47: Right triangle hypotenuse
        {
            "question": "Construct a right triangle whose two perpendicular legs have lengths 5 cm and 12 cm. What is the length of the hypotenuse?",
            "options": {"A": "15 cm", "B": "13 cm", "C": "17 cm", "D": "14 cm"},
            "correct_answer": "B",
            "verification": "Step 1: By the Pythagorean theorem: c^2 = a^2 + b^2 = 5^2 + 12^2 = 25 + 144 = 169.\nStep 2: Hypotenuse c = sqrt(169) = 13 cm.\nTherefore, option B is correct."
        },
        # Q48: Balance scale counterfeit coin
        {
            "question": "Design an arrangement using an equal-arm balance scale to find a counterfeit coin among 9 identical-looking coins, where the fake coin is lighter. What is the minimum number of weighings needed to guarantee finding the fake coin?",
            "options": {"A": "1 weighing", "B": "3 weighings", "C": "4 weighings", "D": "2 weighings"},
            "correct_answer": "D",
            "verification": "Step 1: Divide 9 coins into 3 groups of 3 (A, B, C). Weigh group A against group B.\n- If balance tilts, the fake coin is in the lighter group.\n- If balance is level, the fake coin is in group C.\nStep 2: From the 3 suspect coins, weigh one against another. In 1 further weighing, the lighter coin is identified.\nStep 3: Total weighings = 2.\nTherefore, option D is correct."
        },
        # Q49: Substitution cipher
        {
            "question": "Construct an encrypted codeword in a Caesar cipher where each letter is replaced by the letter 3 positions ahead in the English alphabet (A -> D, B -> E, ..., X -> A). Which codeword is the encrypted form of \"MATH\"?",
            "options": {"A": "PDWK", "B": "NCVJ", "C": "QEXL", "D": "OBUI"},
            "correct_answer": "A",
            "verification": "Step 1: Shift each letter forward by 3:\n- M (13) + 3 = P (16)\n- A (1) + 3 = D (4)\n- T (20) + 3 = W (23)\n- H (8) + 3 = K (11)\nStep 2: The encrypted word is PDWK.\nTherefore, option A is correct."
        },
        # Q50: Grid domino tiling
        {
            "question": "Construct a complete domino arrangement covering an 8-by-8 checkerboard with 1-by-2 domino tiles with no gaps and no overlapping. How many domino tiles are required?",
            "options": {"A": "16 tiles", "B": "32 tiles", "C": "64 tiles", "D": "24 tiles"},
            "correct_answer": "B",
            "verification": "Step 1: Total area of the 8-by-8 board = 8 × 8 = 64 unit squares.\nStep 2: Area of each 1-by-2 domino tile = 1 × 2 = 2 unit squares.\nStep 3: Total tiles needed = 64 / 2 = 32 tiles.\nTherefore, option B is correct."
        }
    ]
}

def get_deterministic_question_spec(
    section: str,
    q_number: int,
    attempt: int = 1,
    force_difficulty: Optional[str] = None,
) -> Dict[str, Any]:
    """Returns a distinct, fully validated cognitive question spec for the given section and index.

    force_difficulty: rebuild at this tier (used by quota repair). Without it, banks keep
    the original plan difficulty and Easy→Medium repairs never land on Medium content.
    """
    sec = section.upper()
    if sec == "THINK":
        from src.agents.part_a_blueprint import get_part_a_spec_for_index, reroll_part_a_index
        idx = (q_number - 1) % 10
        if force_difficulty or attempt > 1:
            return reroll_part_a_index(idx, max(attempt, 2), force_difficulty=force_difficulty)
        return get_part_a_spec_for_index(idx)

    if sec in ("ANALYSE", "SOLVE", "DECIDE", "CREATE"):
        from src.agents.section_banks import get_section_spec
        idx = (q_number - 1) % 10
        return get_section_spec(sec, idx, attempt=attempt, force_difficulty=force_difficulty)

    sec_list = COGNITIVE_BANK.get(sec, COGNITIVE_BANK["THINK"])
    idx = (q_number - 1) % len(sec_list)
    return sec_list[idx]
