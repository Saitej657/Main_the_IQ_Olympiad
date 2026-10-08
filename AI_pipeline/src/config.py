import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env file if available
load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent
PDF_DATA_DIR = BASE_DIR / "pdf_data"
EXTRACTED_ASSETS_DIR = BASE_DIR / "extracted_assets"
OUTPUT_PAPERS_DIR = BASE_DIR / "output_papers"
QDRANT_STORAGE_DIR = BASE_DIR / "qdrant_storage"
PROCESSED_CORPUS_DIR = BASE_DIR / "processed_corpus"
CHUNKED_CORPUS_DIR = BASE_DIR / "chunked_corpus"

# Ensure runtime directories exist
PDF_DATA_DIR.mkdir(parents=True, exist_ok=True)
EXTRACTED_ASSETS_DIR.mkdir(parents=True, exist_ok=True)
OUTPUT_PAPERS_DIR.mkdir(parents=True, exist_ok=True)
QDRANT_STORAGE_DIR.mkdir(parents=True, exist_ok=True)
PROCESSED_CORPUS_DIR.mkdir(parents=True, exist_ok=True)
CHUNKED_CORPUS_DIR.mkdir(parents=True, exist_ok=True)

# API Keys & DB Config
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
QDRANT_PATH = os.getenv("QDRANT_PATH", str(QDRANT_STORAGE_DIR))
QDRANT_URL = os.getenv("QDRANT_URL", None)

MONGODB_URI = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
# Single shared product + AI database. AI staging uses ai_papers / ai_questions
# so it never collides with NestJS product collection `questions`.
MONGODB_DB_NAME = os.getenv("MONGODB_DB_NAME", "the_iq_olympiad")
MONGODB_DB_DISPLAY_NAME = os.getenv(
    "MONGODB_DB_DISPLAY_NAME", "The IQ Olympiad"
)
MONGODB_AI_PAPERS_COLLECTION = os.getenv(
    "MONGODB_AI_PAPERS_COLLECTION", "ai_papers"
)
MONGODB_AI_QUESTIONS_COLLECTION = os.getenv(
    "MONGODB_AI_QUESTIONS_COLLECTION", "ai_questions"
)

# Shared secret for NestJS ↔ FastAPI admin calls (generate / export).
# Empty = open (local only). Nest should always send X-AI-Engine-Secret.
AI_ENGINE_SECRET = os.getenv("AI_ENGINE_SECRET", "").strip()

# Models & Temperatures
GEMINI_FLASH_MODEL = os.getenv("GEMINI_FLASH_MODEL", "gemini-3.6-flash")
GEMINI_EMBEDDING_MODEL = os.getenv("GEMINI_EMBEDDING_MODEL", "gemini-embedding-2")
GEMINI_EMBED_MODEL = GEMINI_EMBEDDING_MODEL
EMBEDDING_DIMENSION = int(os.getenv("EMBEDDING_DIMENSION", "768"))

# Hard ceiling for LLM Agent temperatures (requirement: temperature <= 0.3)
MAX_AGENT_TEMPERATURE = 0.3

def get_agent_temperature(env_var: str, default: float) -> float:
    raw_val = float(os.getenv(env_var, str(default)))
    if raw_val > MAX_AGENT_TEMPERATURE:
        # Strictly enforce maximum ceiling of 0.3
        return MAX_AGENT_TEMPERATURE
    return max(0.0, raw_val)

AGENT_1_TEMPERATURE = get_agent_temperature("AGENT_1_TEMPERATURE", 0.1)
AGENT_2_TEMPERATURE = get_agent_temperature("AGENT_2_TEMPERATURE", 0.3)
AGENT_3_TEMPERATURE = get_agent_temperature("AGENT_3_TEMPERATURE", 0.1)

# Generation Retry Limit
MAX_GENERATION_RETRIES = int(os.getenv("MAX_GENERATION_RETRIES", "3"))

# Fast generation: fewer LLM round-trips + parallel workers (default ON)
FAST_GENERATION = os.getenv("FAST_GENERATION", "1").strip().lower() in ("1", "true", "yes", "on")
FAST_MAX_RETRIES = int(os.getenv("FAST_MAX_RETRIES", "2"))
FAST_PARALLEL_WORKERS = int(os.getenv("FAST_PARALLEL_WORKERS", "5"))

# Fast generation: fewer LLM round-trips + parallel question workers
# Default ON — full strict mode via FAST_GENERATION=0 or --strict
FAST_GENERATION = os.getenv("FAST_GENERATION", "1").strip().lower() not in {"0", "false", "no", "off"}
FAST_MAX_RETRIES = int(os.getenv("FAST_MAX_RETRIES", "2"))
GENERATION_WORKERS = int(os.getenv("GENERATION_WORKERS", "5"))

# Diagrams Output Directory
DIAGRAMS_OUTPUT_DIR = OUTPUT_PAPERS_DIR / "diagrams"
DIAGRAMS_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# Qdrant Collections
EXAMIQ_COLLECTION_NAME = "examiq_cognitive_knowledge"
DEFAULT_COLLECTION = EXAMIQ_COLLECTION_NAME

COLLECTIONS = {
    "EXAMIQ_COGNITIVE": EXAMIQ_COLLECTION_NAME,
    "SYLLABUS": "syllabus",
    "PAST_PAPERS": "past_papers",
    "CONSTRUCTIONS": "constructions"
}

