import argparse
import os
import sys
import warnings
from pathlib import Path

# Suppress SDK deprecation/AFC advice warnings
warnings.filterwarnings("ignore")

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

from src.config import PDF_DATA_DIR, EXTRACTED_ASSETS_DIR

def run_ingestion(vector_store=None, dry_run: bool = False):
    from src.ingestion.indexer import CognitiveIndexer
    indexer = CognitiveIndexer(vector_store=vector_store)
    return indexer.run_indexing(dry_run=dry_run)

def run_agent_generation(vector_store=None, deterministic: bool = False, total_questions: int = 50):
    from src.ingestion.vector_store import QdrantVectorStore
    from src.agents.agent1_setter import Agent1QuestionSetter
    from src.agents.agent2_paper import Agent2PaperGenerator

    v_store = vector_store or QdrantVectorStore(gemini_key="" if deterministic else None)

    print("\n==========================================")
    print(f"STEP C: Agentic AI Generation (Agent 1 Setter -> Quality Gates G1-G7 -> Agent 2 Paper Generator)")
    print(f"Target: {total_questions} Questions ({total_questions // 5} per section across THINK, ANALYSE, SOLVE, DECIDE, CREATE)")
    print("==========================================")
    
    api_key = "" if deterministic else None
    setter = Agent1QuestionSetter(vector_store=v_store, api_key=api_key)
    paper_gen = Agent2PaperGenerator(setter=setter)

    # Generate validated paper
    paper = paper_gen.generate_paper(
        paper_title="THE IQ OLYMPIAD — Cognitive Mathematics Assessment",
        total_questions=total_questions,
        grade=10,
        subject="Cognitive Mathematics"
    )

    print(f"\n[Generation Complete] Generated {len(paper.questions)} questions.")
    print(f"Validation Status: {paper.validation_status}")

    # Ensure paper + questions are in MongoDB (orchestrator also saves; this is a safety net)
    try:
        from src.db.question_repository import QuestionRepository

        repo = QuestionRepository()
        repo.save_paper(paper)
        print(
            f"[MongoDB] Stored {len(paper.questions)} questions "
            f"in database '{repo.db.name}' (papers + questions collections)"
        )
    except Exception as exc:
        print(f"[MongoDB] Save notice: {exc}")

    return paper

def run_agent_evaluation(paper, evaluator=None):
    from src.agents.agent3_evaluator import Agent3ResultsEvaluator
    from src.schemas.question import StudentSubmission

    eval_agent = evaluator or Agent3ResultsEvaluator()

    print("\n==========================================")
    print("STEP C3: Deterministic Scoring (Agent 3)")
    print("==========================================")

    # Simulate student answers (e.g. answering 'A' for all questions for accuracy demo)
    mock_answers = {q.q_number: "A" for q in paper.questions}
    submission = StudentSubmission(
        student_id="olympiad_class10_ui",
        paper_id=paper.paper_id,
        answers=mock_answers
    )

    result = eval_agent.evaluate(paper, submission)
    print("\n---------------- EVALUATION SUMMARY ----------------")
    print(f"Student ID:         {result.student_id}")
    print(f"Paper ID:           {result.paper_id}")
    print(f"Total Questions:    {result.total_questions}")
    print(f"Correct Count:      {result.correct_count}")
    print(f"Score Percentage:   {result.score_percentage}%")
    print(f"Section Breakdown:  {result.breakdown_by_section}")
    print("----------------------------------------------------\n")

def main():
    parser = argparse.ArgumentParser(description="RAG AI Agentic Model CLI")
    parser.add_argument("--extract", nargs="?", const="pdf1.pdf", default=None, help="Run Phase 1 PDF extraction ONLY (default: pdf1.pdf)")
    parser.add_argument("--preprocess", action="store_true", help="Run Phase 2A Data Preprocessing (Clean / Processed Corpus)")
    parser.add_argument("--chunk", action="store_true", help="Run Phase 2B Atomic & Semantic Chunking")
    parser.add_argument("--ingest", action="store_true", help="Run PDF rendering & Qdrant vector indexing")
    parser.add_argument("--generate", action="store_true", help="Run Agent 1 & Agent 2 paper generation")
    parser.add_argument("--questions", type=int, default=50, help="Total number of questions to generate (e.g. 15, 50)")
    parser.add_argument("--evaluate", action="store_true", help="Run Agent 3 deterministic evaluation")
    parser.add_argument("--deterministic", action="store_true", help="Run deterministic generation mode for fast offline testing")
    parser.add_argument("--all", action="store_true", help="Run end-to-end ingestion, generation & evaluation")

    args = parser.parse_args()

    # If --preprocess is specified, run Phase 2A clean corpus pipeline
    if args.preprocess:
        from src.preprocessing.pipeline import PreprocessingPipeline
        pipeline = PreprocessingPipeline()
        pipeline.run_pipeline()
        return

    # If --chunk is specified, run Phase 2B atomic & semantic chunking
    if args.chunk:
        from src.chunking.pipeline import ChunkingPipeline
        pipeline = ChunkingPipeline()
        pipeline.run_pipeline()
        return

    # If --extract is specified, strictly run Phase 1 extraction ONLY
    if args.extract:
        from src.ingestion.pdf_extractor_pipeline import PDFExtractionPipeline
        target_pdf = args.extract if isinstance(args.extract, str) else "pdf1.pdf"
        pipeline = PDFExtractionPipeline(pdf_name=target_pdf)
        pipeline.run_extraction()
        return

    # If no flags passed, default to --all
    if not any([args.ingest, args.generate, args.evaluate, args.all]):
        args.all = True

    from src.ingestion.vector_store import QdrantVectorStore
    from src.agents.agent3_evaluator import Agent3ResultsEvaluator

    vector_store = QdrantVectorStore()
    evaluator = Agent3ResultsEvaluator()

    if args.all or args.ingest:
        run_ingestion(vector_store, dry_run=args.deterministic)

    paper = None
    if args.all or args.generate:
        paper = run_agent_generation(vector_store, deterministic=args.deterministic, total_questions=args.questions)

    if (args.all or args.evaluate) and paper:
        run_agent_evaluation(paper, evaluator)

if __name__ == "__main__":
    main()
