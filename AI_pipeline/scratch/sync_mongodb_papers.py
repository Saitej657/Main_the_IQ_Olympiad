import json
from pathlib import Path
from src.config import MONGODB_DB_NAME, MONGODB_URI
from src.db.mongo import get_client, get_db
from src.db.question_repository import QuestionRepository
from src.schemas.question import ExamPaperSchema

def sync():
    db = get_db()
    repo = QuestionRepository(db)
    
    print(f"Connected to MongoDB database: {db.name}")
    print(f"Existing papers count: {repo.papers.count_documents({})}")
    print(f"Existing questions count: {repo.questions.count_documents({})}")
    
    # 1. Clear previously stored questions and papers
    res_q = repo.questions.delete_many({})
    res_p = repo.papers.delete_many({})
    print(f"Deleted {res_q.deleted_count} previous questions and {res_p.deleted_count} previous papers.")
    
    # 2. Identify the 2 most recently generated papers
    papers_dir = Path("output_papers")
    json_files = sorted(
        [p for p in papers_dir.glob("paper_*.json") if not p.name.endswith("_answer_key.json")],
        key=lambda p: p.stat().st_mtime,
        reverse=True
    )
    
    target_files = json_files[:2]
    print(f"\nTarget 2 recently generated paper files:")
    for f in target_files:
        print(f"  - {f.name} (modified: {f.stat().st_mtime})")
        
    # 3. Load and save into MongoDB
    saved_paper_ids = []
    total_q_saved = 0
    for fpath in target_files:
        with open(fpath, "r", encoding="utf-8") as f:
            data = json.load(f)
        paper = ExamPaperSchema.model_validate(data)
        pid = repo.save_paper(paper)
        saved_paper_ids.append(pid)
        total_q_saved += len(paper.questions)
        print(f"Saved paper {pid} with {len(paper.questions)} questions to MongoDB.")
        
    # 4. Verify MongoDB state
    db_papers_count = repo.papers.count_documents({})
    db_questions_count = repo.questions.count_documents({})
    
    print(f"\n--- Verification ---")
    print(f"Papers in MongoDB: {db_papers_count}")
    print(f"Questions in MongoDB: {db_questions_count}")
    
    # Check section breakdown
    pipeline = [
        {"$group": {"_id": "$section", "count": {"$sum": 1}}}
    ]
    sections = list(repo.questions.aggregate(pipeline))
    print(f"Questions by Section: {sections}")
    
    # Check difficulty breakdown
    pipeline_diff = [
        {"$group": {"_id": "$difficulty", "count": {"$sum": 1}}}
    ]
    diffs = list(repo.questions.aggregate(pipeline_diff))
    print(f"Questions by Difficulty: {diffs}")

if __name__ == "__main__":
    sync()
