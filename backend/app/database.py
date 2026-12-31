"""SQLite database initialization, schema, and connection helpers."""
from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from typing import Any, Dict, Iterator, Optional

from .config import DB_PATH, ensure_directories


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS candidate_profile (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    full_name TEXT NOT NULL DEFAULT '',
    email TEXT NOT NULL DEFAULT '',
    phone TEXT NOT NULL DEFAULT '',
    current_location TEXT NOT NULL DEFAULT '',
    current_company TEXT NOT NULL DEFAULT '',
    total_experience TEXT NOT NULL DEFAULT '',
    relevant_experience TEXT NOT NULL DEFAULT '',
    current_salary TEXT NOT NULL DEFAULT '',
    expected_salary TEXT NOT NULL DEFAULT '',
    notice_period TEXT NOT NULL DEFAULT '',
    linkedin_url TEXT NOT NULL DEFAULT '',
    github_url TEXT NOT NULL DEFAULT '',
    portfolio_url TEXT NOT NULL DEFAULT '',
    education_json TEXT NOT NULL DEFAULT '[]',
    skills_json TEXT NOT NULL DEFAULT '[]',
    preferred_locations_json TEXT NOT NULL DEFAULT '[]',
    preferred_work_modes_json TEXT NOT NULL DEFAULT '["remote","hybrid","onsite"]',
    work_authorization TEXT NOT NULL DEFAULT '',
    requires_sponsorship TEXT NOT NULL DEFAULT '',
    willing_to_relocate TEXT NOT NULL DEFAULT '',
    summary TEXT NOT NULL DEFAULT '',
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS resumes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    original_filename TEXT NOT NULL,
    stored_filename TEXT NOT NULL UNIQUE,
    content_type TEXT NOT NULL,
    extension TEXT NOT NULL,
    size_bytes INTEGER NOT NULL,
    sha256 TEXT NOT NULL,
    is_active INTEGER NOT NULL DEFAULT 0,
    parsed_text_preview TEXT NOT NULL DEFAULT '',
    uploaded_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS companies (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    board_slug TEXT NOT NULL UNIQUE,
    careers_url TEXT NOT NULL,
    job_listing_url TEXT NOT NULL,
    api_board_url TEXT NOT NULL,
    api_jobs_url TEXT NOT NULL,
    hosted_type TEXT NOT NULL DEFAULT 'unknown',
    classification TEXT NOT NULL DEFAULT 'UNPROBED',
    public_listings_accessible INTEGER NOT NULL DEFAULT 0,
    form_accessible_without_login INTEGER NOT NULL DEFAULT 0,
    resume_upload_supported INTEGER NOT NULL DEFAULT 0,
    custom_questions_present INTEGER NOT NULL DEFAULT 0,
    custom_question_count INTEGER NOT NULL DEFAULT 0,
    sample_custom_questions_json TEXT NOT NULL DEFAULT '[]',
    captcha_signals_json TEXT NOT NULL DEFAULT '[]',
    requires_login INTEGER NOT NULL DEFAULT 0,
    submission_method_verified TEXT NOT NULL DEFAULT 'unverified',
    api_status INTEGER,
    live_job_count INTEGER NOT NULL DEFAULT 0,
    last_error TEXT,
    notes_json TEXT NOT NULL DEFAULT '[]',
    adapter_enabled INTEGER NOT NULL DEFAULT 1,
    last_probed_at TEXT,
    last_synced_at TEXT
);

CREATE TABLE IF NOT EXISTS jobs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    company_id TEXT NOT NULL,
    external_job_id TEXT NOT NULL,
    title TEXT NOT NULL,
    department TEXT NOT NULL DEFAULT '',
    location TEXT NOT NULL DEFAULT '',
    work_mode TEXT NOT NULL DEFAULT 'unspecified',
    description_html TEXT NOT NULL DEFAULT '',
    description_text TEXT NOT NULL DEFAULT '',
    absolute_url TEXT NOT NULL,
    form_url TEXT NOT NULL,
    questions_json TEXT,
    skills_matched_json TEXT NOT NULL DEFAULT '[]',
    experience_required_years REAL,
    match_score REAL NOT NULL DEFAULT 0.0,
    match_reasons_json TEXT NOT NULL DEFAULT '[]',
    status TEXT NOT NULL DEFAULT 'discovered',
    first_seen_at TEXT NOT NULL,
    last_seen_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    UNIQUE (company_id, external_job_id),
    FOREIGN KEY (company_id) REFERENCES companies(id)
);

CREATE TABLE IF NOT EXISTS question_bank (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    category TEXT NOT NULL,
    question_pattern TEXT NOT NULL,
    approved_answer TEXT NOT NULL,
    enabled INTEGER NOT NULL DEFAULT 1,
    notes TEXT NOT NULL DEFAULT '',
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS applications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    job_id INTEGER NOT NULL,
    company_id TEXT NOT NULL,
    mode TEXT NOT NULL DEFAULT 'autofill',
    status TEXT NOT NULL DEFAULT 'queued',
    form_variant TEXT NOT NULL DEFAULT 'unknown',
    resume_id INTEGER,
    filled_fields_json TEXT NOT NULL DEFAULT '[]',
    flagged_questions_json TEXT NOT NULL DEFAULT '[]',
    validation_errors_json TEXT NOT NULL DEFAULT '[]',
    verification_signals_json TEXT NOT NULL DEFAULT '[]',
    screenshot_path TEXT,
    submit_screenshot_path TEXT,
    confirmation_text TEXT,
    confirmation_url TEXT,
    error_category TEXT,
    error_message TEXT,
    retry_count INTEGER NOT NULL DEFAULT 0,
    user_approved INTEGER NOT NULL DEFAULT 0,
    approved_at TEXT,
    submitted_at TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (job_id) REFERENCES jobs(id),
    FOREIGN KEY (company_id) REFERENCES companies(id),
    FOREIGN KEY (resume_id) REFERENCES resumes(id)
);

CREATE TABLE IF NOT EXISTS application_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    application_id INTEGER NOT NULL,
    event_type TEXT NOT NULL,
    status TEXT NOT NULL,
    message TEXT NOT NULL,
    metadata_json TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL,
    FOREIGN KEY (application_id) REFERENCES applications(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_jobs_company ON jobs(company_id);
CREATE INDEX IF NOT EXISTS idx_jobs_status ON jobs(status);
CREATE INDEX IF NOT EXISTS idx_jobs_match_score ON jobs(match_score DESC);
CREATE INDEX IF NOT EXISTS idx_apps_status ON applications(status);
CREATE INDEX IF NOT EXISTS idx_apps_job ON applications(job_id);
CREATE INDEX IF NOT EXISTS idx_events_app ON application_events(application_id);
"""


@contextmanager
def get_conn() -> Iterator[sqlite3.Connection]:
    ensure_directories()
    conn = sqlite3.connect(str(DB_PATH), timeout=30.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("PRAGMA journal_mode = WAL;")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db() -> None:
    now = utc_now()
    with get_conn() as conn:
        conn.executescript(SCHEMA_SQL)
        # Ensure singleton empty candidate profile exists (never invent personal data!)
        existing = conn.execute("SELECT id FROM candidate_profile WHERE id = 1").fetchone()
        if not existing:
            conn.execute(
                "INSERT INTO candidate_profile (id, updated_at) VALUES (1, ?)",
                (now,),
            )


def row_to_dict(row: Optional[sqlite3.Row]) -> Optional[Dict[str, Any]]:
    if row is None:
        return None
    return dict(row)


def parse_json_col(raw: Optional[str], default: Any) -> Any:
    if not raw:
        return default
    try:
        return json.loads(raw)
    except Exception:
        return default


def record_application_event(
    conn: sqlite3.Connection,
    application_id: int,
    event_type: str,
    status: str,
    message: str,
    metadata: Optional[Dict[str, Any]] = None,
) -> None:
    conn.execute(
        """
        INSERT INTO application_events (application_id, event_type, status, message, metadata_json, created_at)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (application_id, event_type, status, message, json.dumps(metadata or {}, default=str), utc_now()),
    )
