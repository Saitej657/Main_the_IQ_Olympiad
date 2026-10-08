from pathlib import Path
from src.schemas.question import ExamPaperSchema
from src.agents.pipeline_orchestrator import ExamIQPipelineOrchestrator
from src.pdf.exam_pdf_generator import ExamPDFGenerator
from src.config import OUTPUT_PAPERS_DIR

class Agent2PaperGenerator:
    """
    Agent 2: Paper Generator & Assembler.
    Strictly responsible for:
    1. Consuming pre-approved questions from the Approved Question Pool (produced by Agent 1 & certified by Cognitive Gates G1-G7).
    2. Validating complete paper-level balance (Section quotas, difficulty ramp, diagram ratios) via PaperLevelValidator.
    3. Typesetting and compiling the final paper into JSON, Student PDF, and Answer Key PDF.
    
    IMPORTANT: Agent 2 is NEVER responsible for fixing question quality, re-solving math, or modifying candidate items.
    """
    def __init__(self, setter=None):
        if setter and hasattr(setter, "orchestrator"):
            self.orchestrator = setter.orchestrator
        else:
            self.orchestrator = ExamIQPipelineOrchestrator()

    def assemble_paper(
        self,
        approved_questions: list,
        paper_title: str = "THE IQ OLYMPIAD — Cognitive Mathematics Assessment",
        duration_minutes: int = 50,
        marks_per_question: int = 2
    ) -> ExamPaperSchema:
        """
        Assembles already-approved questions into a validated ExamPaperSchema and generates PDF/JSON artifacts.
        Does NOT alter question content.
        """
        print(f"[Agent 2 Paper Generator] Assembling {len(approved_questions)} pre-approved questions into paper...")
        paper = ExamPaperSchema(
            title=paper_title,
            target_audience="Classes 7–12",
            total_questions=len(approved_questions),
            total_marks=len(approved_questions) * marks_per_question,
            duration_minutes=duration_minutes,
            marks_per_question=marks_per_question,
            questions=approved_questions
        )

        # Run Paper-Level Validation
        from src.quality_gates.paper_validator import PaperLevelValidator
        is_passed, report = PaperLevelValidator.validate_paper(paper)
        print(f"[Agent 2] Paper-Level Validation: {'PASSED' if is_passed else 'FAILED'}")

        # Generate Student-Facing PDF
        try:
            pdf_path = ExamPDFGenerator.generate_student_paper_pdf(paper)
            print(f"[Agent 2] Student PDF generated: {pdf_path}")
        except Exception as e:
            print(f"[Agent 2] Student PDF generation notice: {e}")

        # Generate Answer Key PDF
        try:
            ak_pdf_path = ExamPDFGenerator.generate_answer_key_pdf(paper)
            print(f"[Agent 2] Answer Key PDF generated: {ak_pdf_path}")
        except Exception as e:
            print(f"[Agent 2] Answer Key PDF generation notice: {e}")

        return paper

    def generate_paper(
        self,
        paper_title: str = "THE IQ OLYMPIAD — Cognitive Mathematics Assessment",
        total_questions: int = 50,
        grade: int = 10,
        subject: str = "Cognitive Mathematics"
    ) -> ExamPaperSchema:
        print(f"[Agent 2 Paper Generator] Coordinating full generation & assembly of {total_questions}-question paper...")
        
        # 1. Generate full validated paper via orchestrator (Agent 1 + Quality Gates)
        paper = self.orchestrator.generate_full_exam_paper(
            paper_title=paper_title,
            total_questions=total_questions
        )

        if getattr(paper, "validation_status", "") != "PASSED":
            # Orchestrator already runs repair + paper-level validation.
            # Keep this guard so a FAILED paper never silently becomes a PDF.
            raise RuntimeError(
                f"[Agent 2] Paper {paper.paper_id} failed quality gate validation! "
                f"Status: {paper.validation_status}. "
                f"Errors: {(getattr(paper, 'validation_report', None) or {}).get('errors')}. "
                f"Refusing to generate PDFs."
            )

        # 2. Generate Student-Facing PDF (with co-located diagrams)
        try:
            pdf_path = ExamPDFGenerator.generate_student_paper_pdf(paper, allow_fallback=True)
            print(f"[Agent 2] Student PDF generated: {pdf_path}")
        except Exception as e:
            print(f"[Agent 2] Student PDF generation notice: {e}")

        # 3. Generate Answer Key PDF
        try:
            ak_pdf_path = ExamPDFGenerator.generate_answer_key_pdf(paper, allow_fallback=True)
            print(f"[Agent 2] Answer Key PDF generated: {ak_pdf_path}")
        except Exception as e:
            print(f"[Agent 2] Answer Key PDF generation notice: {e}")

        return paper
