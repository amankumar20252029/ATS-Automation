"""Dashboard summary statistics, event history, health, and logs routes."""
from __future__ import annotations

import json
from typing import Any, Dict, List

from fastapi import APIRouter, Query

from ..config import LOG_DIR
from ..database import get_conn, parse_json_col

router = APIRouter(prefix="/api", tags=["dashboard"])


@router.get("/health")
def health_check() -> Dict[str, Any]:
    playwright_ready = False
    try:
        import playwright  # noqa: F401
        playwright_ready = True
    except Exception:
        playwright_ready = False
    return {"status": "ok", "playwright_package_installed": playwright_ready}


@router.get("/dashboard/stats")
def dashboard_stats() -> Dict[str, Any]:
    with get_conn() as conn:
        companies_total = conn.execute("SELECT COUNT(*) AS c FROM companies").fetchone()["c"]
        companies_accessible = conn.execute("SELECT COUNT(*) AS c FROM companies WHERE public_listings_accessible = 1").fetchone()["c"]
        companies_no_login = conn.execute("SELECT COUNT(*) AS c FROM companies WHERE form_accessible_without_login = 1").fetchone()["c"]
        live_openings = conn.execute("SELECT COALESCE(SUM(live_job_count), 0) AS c FROM companies").fetchone()["c"]
        jobs_discovered = conn.execute("SELECT COUNT(*) AS c FROM jobs").fetchone()["c"]
        jobs_shortlisted = conn.execute("SELECT COUNT(*) AS c FROM jobs WHERE status IN ('shortlisted','queued')").fetchone()["c"]
        forms_completed = conn.execute("SELECT COUNT(*) AS c FROM applications WHERE status IN ('autofilled','pending_approval','submitted')").fetchone()["c"]
        pending_approval = conn.execute("SELECT COUNT(*) AS c FROM applications WHERE status = 'pending_approval'").fetchone()["c"]
        queued = conn.execute("SELECT COUNT(*) AS c FROM applications WHERE status = 'queued'").fetchone()["c"]
        submitted = conn.execute("SELECT COUNT(*) AS c FROM applications WHERE status = 'submitted'").fetchone()["c"]
        failed = conn.execute("SELECT COUNT(*) AS c FROM applications WHERE status IN ('failed','blocked_verification','incomplete')").fetchone()["c"]

        company_rows = conn.execute(
            """
            SELECT c.id, c.name, c.board_slug, c.hosted_type, c.classification, c.live_job_count,
                (SELECT COUNT(*) FROM jobs j WHERE j.company_id = c.id) AS jobs_discovered,
                (SELECT COUNT(*) FROM jobs j WHERE j.company_id = c.id AND j.status IN ('shortlisted','queued')) AS jobs_shortlisted,
                (SELECT COUNT(*) FROM applications a WHERE a.company_id = c.id AND a.status IN ('autofilled','pending_approval','submitted')) AS forms_completed,
                (SELECT COUNT(*) FROM applications a WHERE a.company_id = c.id AND a.status = 'pending_approval') AS pending_approval,
                (SELECT COUNT(*) FROM applications a WHERE a.company_id = c.id AND a.status = 'submitted') AS submitted,
                (SELECT COUNT(*) FROM applications a WHERE a.company_id = c.id AND a.status IN ('failed','blocked_verification','incomplete')) AS failed
            FROM companies c
            ORDER BY c.name ASC
            """
        ).fetchall()

        recent_events = conn.execute(
            """
            SELECT e.*, c.name AS company_name, j.title AS job_title
            FROM application_events e
            JOIN applications a ON a.id = e.application_id
            JOIN companies c ON c.id = a.company_id
            JOIN jobs j ON j.id = a.job_id
            ORDER BY e.id DESC
            LIMIT 40
            """
        ).fetchall()

    return {
        "summary": {
            "companies": companies_total,
            "companies_accessible": companies_accessible,
            "companies_no_login": companies_no_login,
            "live_openings": live_openings,
            "jobs_discovered": jobs_discovered,
            "jobs_shortlisted": jobs_shortlisted,
            "queued": queued,
            "forms_completed": forms_completed,
            "pending_approval": pending_approval,
            "submitted": submitted,
            "failed": failed,
        },
        "company_breakdown": [dict(r) for r in company_rows],
        "recent_events": [
            {
                "id": r["id"],
                "application_id": r["application_id"],
                "company_name": r["company_name"],
                "job_title": r["job_title"],
                "event_type": r["event_type"],
                "status": r["status"],
                "message": r["message"],
                "metadata": parse_json_col(r["metadata_json"], {}),
                "created_at": r["created_at"],
            }
            for r in recent_events
        ],
    }


@router.get("/history")
def application_history(limit: int = Query(default=100, ge=1, le=500)) -> Dict[str, Any]:
    with get_conn() as conn:
        rows = conn.execute(
            """
            SELECT e.*, a.company_id, c.name AS company_name, j.title AS job_title, a.status AS current_status
            FROM application_events e
            JOIN applications a ON a.id = e.application_id
            JOIN companies c ON c.id = a.company_id
            JOIN jobs j ON j.id = a.job_id
            ORDER BY e.id DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
    return {
        "items": [
            {
                "id": r["id"],
                "application_id": r["application_id"],
                "company_id": r["company_id"],
                "company_name": r["company_name"],
                "job_title": r["job_title"],
                "current_status": r["current_status"],
                "event_type": r["event_type"],
                "status": r["status"],
                "message": r["message"],
                "metadata": parse_json_col(r["metadata_json"], {}),
                "created_at": r["created_at"],
            }
            for r in rows
        ]
    }


@router.get("/logs")
def tail_logs(lines: int = Query(default=100, ge=1, le=500)) -> Dict[str, Any]:
    log_file = LOG_DIR / "app.jsonl"
    if not log_file.exists():
        return {"items": []}
    raw_lines = log_file.read_text(encoding="utf-8", errors="replace").splitlines()[-lines:]
    parsed: List[Dict[str, Any]] = []
    for ln in reversed(raw_lines):
        try:
            parsed.append(json.loads(ln))
        except Exception:
            parsed.append({"raw": ln})
    return {"items": parsed}
