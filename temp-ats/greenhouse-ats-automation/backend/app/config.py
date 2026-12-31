"""Application configuration and filesystem path constants."""
from __future__ import annotations

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
PROJECT_ROOT = BASE_DIR.parent
DATA_DIR = Path(os.getenv("GH_DATA_DIR", str(BASE_DIR / "data")))
STORAGE_DIR = Path(os.getenv("GH_STORAGE_DIR", str(BASE_DIR / "storage")))
RESUME_DIR = STORAGE_DIR / "resumes"
SCREENSHOT_DIR = STORAGE_DIR / "screenshots"
LOG_DIR = STORAGE_DIR / "logs"
DB_PATH = Path(os.getenv("GH_DB_PATH", str(DATA_DIR / "app.db")))
PORTAL_AUDIT_PATH = DATA_DIR / "portal_audit.json"

ALLOWED_RESUME_EXTENSIONS = {".pdf", ".doc", ".docx"}
MAX_RESUME_BYTES = 10 * 1024 * 1024  # 10 MB

HTTP_TIMEOUT_SECONDS = float(os.getenv("GH_HTTP_TIMEOUT", "20.0"))
HTTP_MAX_RETRIES = int(os.getenv("GH_HTTP_MAX_RETRIES", "3"))
DISCOVERY_CONCURRENCY = int(os.getenv("GH_DISCOVERY_CONCURRENCY", "5"))
RATE_LIMIT_DELAY_SECONDS = float(os.getenv("GH_RATE_LIMIT_DELAY", "0.25"))

PLAYWRIGHT_HEADLESS = os.getenv("GH_PLAYWRIGHT_HEADLESS", "true").lower() != "false"
PLAYWRIGHT_TIMEOUT_MS = int(os.getenv("GH_PLAYWRIGHT_TIMEOUT_MS", "30000"))

CORS_ORIGINS = [
    origin.strip()
    for origin in os.getenv(
        "GH_CORS_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000,http://127.0.0.1:3000",
    ).split(",")
    if origin.strip()
]

USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
)


def ensure_directories() -> None:
    for d in (DATA_DIR, STORAGE_DIR, RESUME_DIR, SCREENSHOT_DIR, LOG_DIR):
        d.mkdir(parents=True, exist_ok=True)
