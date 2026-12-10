from pathlib import Path
import os
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent
DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{BASE_DIR / 'telemetry.db'}")
EDGE_LOG_DIR = Path(os.getenv("EDGE_LOG_DIR", BASE_DIR / "edge_logs"))
DEAD_LETTER_PATH = Path(os.getenv("DEAD_LETTER_PATH", BASE_DIR / "dead_letter.jsonl"))
CHECKPOINT_PATH = Path(os.getenv("CHECKPOINT_PATH", BASE_DIR / "watcher_checkpoints.json"))
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.0-flash")
