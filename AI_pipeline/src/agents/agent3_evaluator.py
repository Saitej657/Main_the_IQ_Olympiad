from typing import Dict
from src.schemas.question import ExamPaperSchema, StudentSubmission, EvaluationResult

class Agent3ResultsEvaluator:
    """
    Agent 3 — Results Evaluator
    Deterministic result scorer. Compares student answers against correctOption directly from
    the exam paper schema without LLM latency or non-deterministic generation at score time.
    """
    def evaluate(self, paper: ExamPaperSchema, submission: StudentSubmission) -> EvaluationResult:
        print(f"[Agent 3] Deterministically scoring submission for student: {submission.student_id} on paper: {paper.paper_id}...")

        correct_count = 0
        total_marks = 0
        section_breakdown: Dict[str, Dict[str, int]] = {}
        details = []

        q_map = {q.q_number: q for q in paper.questions}

        for q_num, question in q_map.items():
            sec = question.section
            if sec not in section_breakdown:
                section_breakdown[sec] = {"correct": 0, "total": 0}

            section_breakdown[sec]["total"] += 1
            student_ans = submission.answers.get(q_num, None)
            is_correct = (student_ans == question.correctOption)

            if is_correct:
                correct_count += 1
                total_marks += question.marks
                section_breakdown[sec]["correct"] += 1

            details.append({
                "q_number": q_num,
                "section": question.section,
                "topic": question.topic,
                "student_answer": student_ans,
                "correct_answer": question.correctOption,
                "is_correct": is_correct,
                "marks_awarded": question.marks if is_correct else 0
            })

        score_percentage = (correct_count / paper.total_questions * 100.0) if paper.total_questions > 0 else 0.0

        result = EvaluationResult(
            student_id=submission.student_id,
            paper_id=paper.paper_id,
            total_questions=paper.total_questions,
            correct_count=correct_count,
            total_marks=total_marks,
            score_percentage=round(score_percentage, 2),
            breakdown_by_section=section_breakdown,
            details=details
        )

        print(f"[Agent 3] Scoring complete: {correct_count}/{paper.total_questions} ({score_percentage:.1f}%)")
        return result
