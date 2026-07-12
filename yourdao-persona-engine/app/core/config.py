from __future__ import annotations

import os
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data"
UPLOADS_DIR = DATA_DIR / "uploads"
RUNTIME_DIR = DATA_DIR / "runtime"
DB_PATH = Path(os.environ.get("YOURDAO_PERSONA_DB", DATA_DIR / "persona_engine.sqlite3"))

APIFY_TOKEN = os.environ.get("APIFY_TOKEN")
APIFY_INSTAGRAM_ACTOR_ID = os.environ.get("APIFY_INSTAGRAM_ACTOR_ID", "apify/instagram-scraper")

ANALYSIS_TARGET_SECONDS = int(os.environ.get("YOURDAO_ANALYSIS_TARGET_SECONDS", "100"))


def ensure_dirs() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
    RUNTIME_DIR.mkdir(parents=True, exist_ok=True)

