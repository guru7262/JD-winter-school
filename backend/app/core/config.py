from pathlib import Path
import os

# Project root: .../JD winter school
BASE_DIR = Path(__file__).resolve().parents[3]
DATA_DIR = Path(os.getenv("RAG_DATA_DIR", BASE_DIR / "data"))
DATA_DIR.mkdir(parents=True, exist_ok=True)

DB_PATH = DATA_DIR / "app.db"
CHROMA_DIR = DATA_DIR / "chroma"
CHROMA_DIR.mkdir(parents=True, exist_ok=True)

# Centralized Gemini model identifier
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

SUPPORTED_EXTENSIONS = {".pdf", ".txt", ".docx", ".md"}
CHUNK_SIZE = 900
CHUNK_OVERLAP = 150
TOP_K_RESULTS = 6
