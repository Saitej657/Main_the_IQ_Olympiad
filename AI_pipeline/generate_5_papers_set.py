import sys
import os
sys.path.insert(0, os.path.abspath("d:/rag-model-exam-iq"))

import time
import shutil
from pathlib import Path
from src.config import OUTPUT_PAPERS_DIR
from src.ingestion.vector_store import QdrantVectorStore
from src.agents.agent1_setter import Agent1QuestionSetter
from src.agents.agent2_paper import Agent2PaperGenerator
from src.pdf.exam_pdf_generator import ExamPDFGenerator
from src.quality_gates.question_bank import QuestionBank

subfolder = Path(OUTPUT_PAPERS_DIR) / "paper_set_5"
subfolder.mkdir(parents=True, exist_ok=True)
(subfolder / "diagrams").mkdir(parents=True, exist_ok=True)

v_store = QdrantVectorStore(gemini_key="mock")
setter = Agent1QuestionSetter(vector_store=v_store, api_key="")
paper_gen = Agent2PaperGenerator(setter=setter)

PAPERS = [
    ("Set 5-A", "THE IQ OLYMPIAD — Cognitive Mathematics Assessment (Paper 1)"),
    ("Set 5-B", "THE IQ OLYMPIAD — Cognitive Mathematics Assessment (Paper 2)"),
    ("Set 5-C", "THE IQ OLYMPIAD — Cognitive Mathematics Assessment (Paper 3)"),
    ("Set 5-D", "THE IQ OLYMPIAD — Cognitive Mathematics Assessment (Paper 4)"),
    ("Set 5-E", "THE IQ OLYMPIAD — Cognitive Mathematics Assessment (Paper 5)")
]

results = []
total_start = time.time()

for idx, (set_code, title) in enumerate(PAPERS, start=1):
    print(f"\n==================================================================")
    print(f"Generating [{idx}/5]: {set_code} — {title}")
    print(f"==================================================================")
    t0 = time.time()
    
    # Uniqueness is checked within each paper, not across papers
    QuestionBank.clear()
    
    paper = paper_gen.orchestrator.generate_full_exam_paper(
        paper_title=title,
        total_questions=50
    )
    
    # Save JSON into subfolder
    json_path = subfolder / f"paper_{paper.paper_id}.json"
    with open(json_path, "w", encoding="utf-8") as f:
        f.write(paper.model_dump_json(indent=2, by_alias=True))
        
    # Generate PDFs directly in subfolder
    stud_pdf = ExamPDFGenerator.generate_student_paper_pdf(paper, output_dir=str(subfolder), allow_fallback=True)
    ak_pdf = ExamPDFGenerator.generate_answer_key_pdf(paper, output_dir=str(subfolder), allow_fallback=True)
    
    # Copy diagrams
    diag_count = 0
    for q in paper.questions:
        if q.diagram_required and q.diagram and q.diagram.file_path:
            src_f = Path(q.diagram.file_path)
            if src_f.exists():
                dst_f = subfolder / "diagrams" / src_f.name
                shutil.copy2(src_f, dst_f)
                diag_count += 1
                
    elapsed = time.time() - t0
    print(f"[{idx}/5] Finished {set_code} in {elapsed:.1f}s | Status: {paper.validation_status} | Diagrams: {diag_count}")
    results.append({
        "set": set_code,
        "title": title,
        "paper_id": paper.paper_id,
        "json": str(json_path),
        "student_pdf": str(stud_pdf),
        "answer_key_pdf": str(ak_pdf),
        "status": paper.validation_status,
        "elapsed_sec": round(elapsed, 1)
    })

total_time = time.time() - total_start
print("\n" + "="*70)
print(f"SUCCESS: All 5 Question Papers generated in {total_time:.1f}s ({total_time/60:.1f} min)!")
print("="*70)
for r in results:
    print(f"- {r['set']} (ID: {r['paper_id']}): {r['status']} ({r['elapsed_sec']}s)")
    print(f"  Student PDF:    {r['student_pdf']}")
    print(f"  Answer Key PDF: {r['answer_key_pdf']}")
    print(f"  JSON:           {r['json']}")
