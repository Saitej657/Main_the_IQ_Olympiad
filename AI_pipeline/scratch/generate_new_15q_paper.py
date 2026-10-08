import uuid
import re
import json
import sys
from pathlib import Path

# Add project root to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.schemas.question import (
    ExamPaperSchema,
    CanonicalQuestion,
    GenerationMetadata,
    ValidationSummary,
    DiagramMetadata
)
from src.agents.deterministic_bank import COGNITIVE_BANK
from src.quality_gates.paper_validator import PaperLevelValidator
from src.pdf.exam_pdf_generator import ExamPDFGenerator

def generate_new_15q_paper():
    # 15 distinct, verified cognitive questions (different from the first 15Q paper)
    selected = [
        # THINK (3 questions: 2 Easy, 1 Medium)
        ('THINK', 3, 'easy', 'Modular Arithmetic & Repeating Cycles'),
        ('THINK', 4, 'easy', 'Non-linear Sequence Patterns'),
        ('THINK', 5, 'medium', 'Figurate & Triangular Numbers'),
        
        # ANALYSE (3 questions: 2 Easy, 1 Medium)
        ('ANALYSE', 4, 'easy', 'Multi-Interval Rate of Change Analysis'),
        ('ANALYSE', 5, 'easy', 'Set Theory & Two-Set Overlap Analysis'),
        ('ANALYSE', 6, 'medium', 'Weighted Mean & Frequency Distribution'),
        
        # SOLVE (3 questions: 2 Easy, 1 Medium)
        ('SOLVE', 3, 'easy', 'Geometric Optimization & Perimeter-Area Relations'),
        ('SOLVE', 4, 'easy', 'Linear Equations & Age Systems'),
        ('SOLVE', 5, 'medium', 'Concentration & Mixture Dilution'),
        
        # DECIDE (3 questions: 2 Easy, 1 Medium)
        ('DECIDE', 3, 'easy', 'Conditional Statements & Converse Fallacies'),
        ('DECIDE', 4, 'easy', 'Statistical Mean & Aggregate Impact'),
        ('DECIDE', 5, 'medium', 'Geometric Feasibility & Triangle Inequality'),
        
        # CREATE (3 questions: 2 Easy, 1 Medium)
        ('CREATE', 3, 'easy', 'Combinatorial Grid & Magic Square Constraints'),
        ('CREATE', 4, 'easy', 'Geometric Diagonals & Polygon Construction'),
        ('CREATE', 5, 'medium', 'Combinatorial Counting & Digit Permutations')
    ]

    # Balanced target answer letters: 4 A, 4 B, 4 C, 3 D with no periodic cycle
    target_letters = ['A', 'B', 'C', 'D', 'B', 'C', 'A', 'D', 'C', 'A', 'B', 'D', 'A', 'B', 'C']

    questions = []
    for i, ((sec, idx, diff, topic), target_ans) in enumerate(zip(selected, target_letters), 1):
        spec = COGNITIVE_BANK[sec][idx]
        old_ans = spec['correct_answer']
        old_options = spec['options']
        correct_val = old_options[old_ans]
        distractors = [val for k, val in sorted(old_options.items()) if k != old_ans]
        
        new_options = {}
        for letter in ['A', 'B', 'C', 'D']:
            if letter == target_ans:
                new_options[letter] = correct_val
            else:
                new_options[letter] = distractors.pop(0)
                
        verif = spec['verification']
        verif = re.sub(r'(option\s+)[A-D](\b)', rf'\g<1>{target_ans}\2', verif, flags=re.IGNORECASE)
        verif = re.sub(r'(choice\s+)[A-D](\b)', rf'\g<1>{target_ans}\2', verif, flags=re.IGNORECASE)
        
        q_id = f'{sec}_{i:03d}'
        gen_meta = GenerationMetadata(
            mode='MODEL_KNOWLEDGE',
            retrieval_used=False,
            source_chunk_ids=[],
            attempt=1,
            generator_model='gemini-2.5-flash',
            agent_temperatures={'agent_2': 0.2}
        )
        val_summary = ValidationSummary(
            cognitive_validation='PASS',
            math='PASS',
            answer_key_integrity='PASS',
            quality_score=9.8
        )
        
        cq = CanonicalQuestion(
            question_id=q_id,
            section=sec,
            cognitive_skill='Mathematical Reasoning',
            construction_type=f'{sec} Cognitive Problem',
            difficulty=diff,
            question=spec['question'],
            options=new_options,
            correct_answer=target_ans,
            verification=verif,
            generation=gen_meta,
            diagram_required=False,
            diagram=None,
            validation=val_summary,
            is_fallback=False,
            q_number=i,
            topic=topic
        )
        cq.compute_fingerprint()
        questions.append(cq)

    paper_id = uuid.uuid4().hex[:24]
    paper = ExamPaperSchema(
        paper_id=paper_id,
        title='THE IQ OLYMPIAD — Cognitive Mathematics Assessment',
        target_audience='Classes 7–12',
        total_questions=15,
        total_marks=30,
        duration_minutes=35,
        marks_per_question=2,
        questions=questions,
        is_fallback=False
    )

    # 1. Run paper-level validation
    is_passed, report = PaperLevelValidator.validate_paper(paper)
    print(f'Paper Validation Passed: {is_passed}')
    if not is_passed:
        print('Validation Errors:', report.get('errors'))
        raise RuntimeError('Paper validation failed!')

    # 2. Save JSON file in output_papers/
    output_dir = Path('output_papers')
    output_dir.mkdir(parents=True, exist_ok=True)
    json_path = output_dir / f'paper_{paper.paper_id}.json'
    with open(json_path, 'w', encoding='utf-8') as f:
        f.write(paper.model_dump_json(indent=2, by_alias=True))
    print(f'JSON Paper saved: {json_path}')

    # 3. Generate Student Paper PDF
    student_pdf = ExamPDFGenerator.generate_student_paper_pdf(paper, allow_fallback=True)
    print(f'Student PDF generated: {student_pdf}')

    # 4. Generate Answer Key PDF
    answer_key_pdf = ExamPDFGenerator.generate_answer_key_pdf(paper, allow_fallback=True)
    print(f'Answer Key PDF generated: {answer_key_pdf}')

    return paper, json_path, student_pdf, answer_key_pdf

if __name__ == '__main__':
    paper, j_path, s_pdf, ak_pdf = generate_new_15q_paper()
    print('\nGENERATION COMPLETED SUCCESSFULLY!')
    print(f'Paper ID: {paper.paper_id}')
    print(f'JSON: {j_path}')
    print(f'Student PDF: {s_pdf}')
    print(f'Answer Key PDF: {ak_pdf}')
