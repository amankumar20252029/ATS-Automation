"""Application Queue, Mode A Autofill, Mode B Approval & Submission, History & Screenshots routes."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import FileResponse

from ..config import SCREENSHOT_DIR
from ..database import get_conn, parse_json_col, record_application_event, utc_now
from ..models import (
    ApproveAndSubmitRequest,
    AutofillRequest,
    QueueApplicationRequest,
    UpdateAnswersRequest,
)
from ..services.playwright_automation import run_autofill_mode_a, run_submit_mode_b
from ..services.resume_storage import get_resume
from ..services.validators import validate_application_answers

router = APIRouter(prefix="/api/applications", tags=["applications"])


def _serialize_app(row_d: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "id": row_d["id"],
        "job_id": row_d["job_id"],
        "company_id": row_d["company_id"],
        "company_name": row_d.get("company_name", row_d["company_id"]),
        "job_title": row_d.get("job_title", ""),
        "job_location": row_d.get("job_location", ""),
        "work_mode": row_d.get("work_mode", ""),
        "form_url": row_d.get("form_url", ""),
        "absolute_url": row_d.get("absolute_url", ""),
        "mode": row_d["mode"],
        "status": row_d["status"],
        "form_variant": row_d["form_variant"],
        "resume_id": row_d["resume_id"],
        "resume_filename": row_d.get("resume_filename"),
        "filled_fields": parse_json_col(row_d.get("filled_fields_json"), []),
        "flagged_questions": parse_json_col(row_d.get("flagged_questions_json"), []),
        "validation_errors": parse_json_col(row_d.get("validation_errors_json"), []),
        "verification_signals": parse_json_col(row_d.get("verification_signals_json"), []),
        "screenshot_url": f"/api/applications/{row_d['id']}/screenshot?kind=autofill" if row_d.get("screenshot_path") else None,
        "submit_screenshot_url": f"/api/applications/{row_d['id']}/screenshot?kind=submit" if row_d.get("submit_screenshot_path") else None,
        "confirmation_text": row_d.get("confirmation_text"),
        "confirmation_url": row_d.get("confirmation_url"),
        "error_category": row_d.get("error_category"),
        "error_message": row_d.get("error_message"),
        "retry_count": row_d.get("retry_count", 0),
        "user_approved": bool(row_d.get("user_approved")),
        "approved_at": row_d.get("approved_at"),
        "submitted_at": row_d.get("submitted_at"),
        "created_at": row_d["created_at"],
        "updated_at": row_d["updated_at"],
    }


APP_SELECT_SQL = """
SELECT a.*, c.name AS company_name,
       j.title AS job_title, j.location AS job_location, j.work_mode, j.form_url, j.absolute_url,
       r.original_filename AS resume_filename
FROM applications a
JOIN companies c ON c.id = a.company_id
JOIN jobs j ON j.id = a.job_id
LEFT JOIN resumes r ON r.id = a.resume_id
"""


@router.get("")
def list_applications(
    status: Optional[str] = Query(default=None),
    company_id: Optional[str] = Query(default=None),
) -> Dict[str, Any]:
    clauses: List[str] = []
    params: List[Any] = []
    if status:
        statuses = [s.strip() for s in status.split(",") if s.strip()]
        placeholders = ",".join("?" for _ in statuses)
        clauses.append(f"a.status IN ({placeholders})")
        params.extend(statuses)
    if company_id:
        clauses.append("a.company_id = ?")
        params.append(company_id.strip().lower())
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    with get_conn() as conn:
        rows = conn.execute(f"{APP_SELECT_SQL} {where} ORDER BY a.updated_at DESC, a.id DESC", params).fetchall()
    return {"items": [_serialize_app(dict(r)) for r in rows]}


@router.post("/queue")
def queue_application(payload: QueueApplicationRequest) -> Dict[str, Any]:
    now = utc_now()
    with get_conn() as conn:
        job = conn.execute("SELECT * FROM jobs WHERE id = ?", (payload.job_id,)).fetchone()
        if not job:
            raise HTTPException(status_code=404, detail="Job not found")
        # Duplicate prevention!
        dup = conn.execute(
            "SELECT id, status FROM applications WHERE job_id = ? AND status IN ('queued','filling','pending_approval','submitted')",
            (payload.job_id,),
        ).fetchone()
        if dup:
            raise HTTPException(
                status_code=409,
                detail=f"Duplicate blocked: active or submitted application #{dup['id']} already exists (status: {dup['status']}).",
            )
        resume = get_resume(payload.resume_id)
        cur = conn.execute(
            """
            INSERT INTO applications (job_id, company_id, mode, status, resume_id, created_at, updated_at)
            VALUES (?, ?, ?, 'queued', ?, ?, ?)
            """,
            (
                job["id"],
                job["company_id"],
                payload.mode if payload.mode in ("autofill", "approval") else "autofill",
                resume["id"] if resume else None,
                now,
                now,
            ),
        )
        app_id = cur.lastrowid
        conn.execute("UPDATE jobs SET status = 'queued', updated_at = ? WHERE id = ?", (now, job["id"]))
        record_application_event(conn, app_id, "queued", "queued", f"Queued application for {job['title']}")
        row = conn.execute(f"{APP_SELECT_SQL} WHERE a.id = ?", (app_id,)).fetchone()
    return _serialize_app(dict(row))


@router.get("/{application_id}")
def get_application(application_id: int) -> Dict[str, Any]:
    with get_conn() as conn:
        row = conn.execute(f"{APP_SELECT_SQL} WHERE a.id = ?", (application_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Application not found")
    return _serialize_app(dict(row))


@router.post("/{application_id}/autofill")
def run_autofill(application_id: int, payload: AutofillRequest) -> Dict[str, Any]:
    try:
        run_autofill_mode_a(
            application_id=application_id,
            resume_id=payload.resume_id,
            headless=payload.headless,
            use_playwright=payload.use_playwright,
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    return get_application(application_id)


@router.put("/{application_id}/answers")
def update_application_answers(application_id: int, payload: UpdateAnswersRequest) -> Dict[str, Any]:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM applications WHERE id = ?", (application_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Application not found")
        if row["status"] == "submitted":
            raise HTTPException(status_code=400, detail="Cannot edit an already submitted application")
        fields = parse_json_col(row["filled_fields_json"], [])
        override_map = {a.field_key: a.value for a in payload.answers}
        for f in fields:
            fk = f.get("field_key")
            if fk in override_map:
                f["value"] = override_map[fk]
                f["source"] = "user_override"
                f["confidence"] = 1.0
                f["needs_manual_review"] = False
                f["reason"] = "Updated manually by candidate during review."
        flagged = [f for f in fields if f.get("needs_manual_review")]
        val_errors = validate_application_answers(fields)
        conn.execute(
            """
            UPDATE applications SET
                filled_fields_json = ?, flagged_questions_json = ?, validation_errors_json = ?, updated_at = ?
            WHERE id = ?
            """,
            (json.dumps(fields), json.dumps(flagged), json.dumps(val_errors), utc_now(), application_id),
        )
        record_application_event(
            conn, application_id, "answers_updated", row["status"],
            f"Candidate updated {len(override_map)} field answer(s); {len(val_errors)} validation issue(s) remain.",
        )
    return get_application(application_id)


@router.post("/{application_id}/approve-submit")
def approve_and_submit(application_id: int, payload: ApproveAndSubmitRequest) -> Dict[str, Any]:
    if not payload.explicit_approval:
        raise HTTPException(
            status_code=400,
            detail="Explicit candidate approval (explicit_approval=true) is required before submission.",
        )
    try:
        answers_list = [a.model_dump() for a in payload.answers] if payload.answers else None
        run_submit_mode_b(
            application_id=application_id,
            explicit_approval=True,
            answer_overrides=answers_list,
            headless=payload.headless,
            dry_run_preview_only=payload.dry_run_preview_only,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return get_application(application_id)


@router.post("/{application_id}/retry")
def retry_application(application_id: int) -> Dict[str, Any]:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM applications WHERE id = ?", (application_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Application not found")
        if row["status"] == "submitted":
            raise HTTPException(status_code=400, detail="Application already submitted; duplicate retry blocked.")
        new_retry = int(row["retry_count"] or 0) + 1
        conn.execute(
            "UPDATE applications SET status = 'queued', retry_count = ?, error_message = NULL, error_category = NULL, updated_at = ? WHERE id = ?",
            (new_retry, utc_now(), application_id),
        )
        record_application_event(conn, application_id, "retry_queued", "queued", f"Queued safe retry attempt #{new_retry}")
    return get_application(application_id)


@router.get("/{application_id}/events")
def get_application_events(application_id: int) -> Dict[str, Any]:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM application_events WHERE application_id = ? ORDER BY id DESC",
            (application_id,),
        ).fetchall()
    return {
        "items": [
            {
                "id": r["id"],
                "application_id": r["application_id"],
                "event_type": r["event_type"],
                "status": r["status"],
                "message": r["message"],
                "metadata": parse_json_col(r["metadata_json"], {}),
                "created_at": r["created_at"],
            }
            for r in rows
        ]
    }


@router.get("/{application_id}/screenshot")
def get_screenshot(application_id: int, kind: str = Query(default="autofill")) -> FileResponse:
    col = "submit_screenshot_path" if kind == "submit" else "screenshot_path"
    with get_conn() as conn:
        row = conn.execute(f"SELECT {col} FROM applications WHERE id = ?", (application_id,)).fetchone()
        if not row or not row[col]:
            raise HTTPException(status_code=404, detail="Screenshot not available")
        fname = Path(row[col]).name
    path = (SCREENSHOT_DIR / fname).resolve()
    if SCREENSHOT_DIR.resolve() not in path.parents or not path.exists():
        raise HTTPException(status_code=404, detail="Screenshot file missing")
    return FileResponse(str(path), media_type="image/png")


@router.delete("/{application_id}")
def delete_application(application_id: int) -> Dict[str, Any]:
    with get_conn() as conn:
        row = conn.execute("SELECT id, job_id, status FROM applications WHERE id = ?", (application_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Application not found")
        if row["status"] == "submitted":
            raise HTTPException(status_code=400, detail="Cannot delete confirmed submitted application records.")
        conn.execute("DELETE FROM applications WHERE id = ?", (application_id,))
        conn.execute("UPDATE jobs SET status = 'shortlisted', updated_at = ? WHERE id = ? AND status = 'queued'", (utc_now(), row["job_id"]))
    return {"deleted": True, "id": application_id}
