"""Job Discovery, Search, Matching & Form Inspection routes."""
from __future__ import annotations

import json
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, HTTPException, Query

from ..adapters import registry
from ..database import get_conn, parse_json_col, utc_now
from ..models import DiscoverJobsRequest
from ..services.discovery import discover_jobs, fetch_job_questions, get_profile_dict
from ..services.question_matcher import match_greenhouse_questions
from ..services.resume_storage import get_resume

router = APIRouter(prefix="/api/jobs", tags=["jobs"])


def _serialize_job(row_d: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "id": row_d["id"],
        "company_id": row_d["company_id"],
        "company_name": row_d.get("company_name", row_d["company_id"]),
        "board_slug": row_d.get("board_slug", row_d["company_id"]),
        "external_job_id": row_d["external_job_id"],
        "title": row_d["title"],
        "department": row_d["department"],
        "location": row_d["location"],
        "work_mode": row_d["work_mode"],
        "description_text": row_d.get("description_text", ""),
        "absolute_url": row_d["absolute_url"],
        "form_url": row_d["form_url"],
        "skills_matched": parse_json_col(row_d.get("skills_matched_json"), []),
        "experience_required_years": row_d.get("experience_required_years"),
        "match_score": row_d.get("match_score", 0.0),
        "match_reasons": parse_json_col(row_d.get("match_reasons_json"), []),
        "status": row_d["status"],
        "application_id": row_d.get("latest_application_id"),
        "application_status": row_d.get("latest_application_status"),
        "has_questions_cached": bool(row_d.get("questions_json")),
        "first_seen_at": row_d["first_seen_at"],
        "last_seen_at": row_d["last_seen_at"],
        "updated_at": row_d["updated_at"],
    }


@router.get("")
def list_jobs(
    q: Optional[str] = Query(default=None),
    company_id: Optional[str] = Query(default=None),
    work_mode: Optional[str] = Query(default=None),
    location: Optional[str] = Query(default=None),
    skill: Optional[str] = Query(default=None),
    status: Optional[str] = Query(default=None),
    min_score: float = Query(default=0.0),
    max_exp_years: Optional[float] = Query(default=None),
    hide_applied: bool = Query(default=False),
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
) -> Dict[str, Any]:
    clauses: List[str] = ["j.match_score >= ?"]
    params: List[Any] = [min_score]

    if q:
        like = f"%{q.strip()}%"
        clauses.append("(j.title LIKE ? OR j.department LIKE ? OR j.location LIKE ? OR j.description_text LIKE ?)")
        params.extend([like, like, like, like])
    if company_id:
        clauses.append("j.company_id = ?")
        params.append(company_id.strip().lower())
    if work_mode:
        clauses.append("j.work_mode = ?")
        params.append(work_mode.strip().lower())
    if location:
        clauses.append("j.location LIKE ?")
        params.append(f"%{location.strip()}%")
    if skill:
        clauses.append("(j.skills_matched_json LIKE ? OR j.description_text LIKE ? OR j.title LIKE ?)")
        slike = f"%{skill.strip()}%"
        params.extend([slike, slike, slike])
    if status:
        clauses.append("j.status = ?")
        params.append(status.strip().lower())
    if max_exp_years is not None:
        clauses.append("(j.experience_required_years IS NULL OR j.experience_required_years <= ?)")
        params.append(max_exp_years)
    if hide_applied:
        clauses.append("j.status != 'applied'")

    where_sql = " AND ".join(clauses)
    with get_conn() as conn:
        total = conn.execute(f"SELECT COUNT(*) AS cnt FROM jobs j WHERE {where_sql}", params).fetchone()["cnt"]
        rows = conn.execute(
            f"""
            SELECT j.*, c.name AS company_name, c.board_slug,
                (SELECT a.id FROM applications a WHERE a.job_id = j.id ORDER BY a.id DESC LIMIT 1) AS latest_application_id,
                (SELECT a.status FROM applications a WHERE a.job_id = j.id ORDER BY a.id DESC LIMIT 1) AS latest_application_status
            FROM jobs j
            JOIN companies c ON c.id = j.company_id
            WHERE {where_sql}
            ORDER BY j.match_score DESC, j.last_seen_at DESC
            LIMIT ? OFFSET ?
            """,
            params + [limit, offset],
        ).fetchall()
    return {"total": total, "items": [_serialize_job(dict(r)) for r in rows]}


@router.post("/discover")
async def trigger_discovery(payload: DiscoverJobsRequest) -> Dict[str, Any]:
    return await discover_jobs(
        company_ids=payload.company_ids,
        include_content=payload.include_content,
        max_jobs_per_company=payload.max_jobs_per_company,
    )


@router.get("/{job_id}")
def get_job_detail(job_id: int) -> Dict[str, Any]:
    with get_conn() as conn:
        row = conn.execute(
            """
            SELECT j.*, c.name AS company_name, c.board_slug,
                (SELECT a.id FROM applications a WHERE a.job_id = j.id ORDER BY a.id DESC LIMIT 1) AS latest_application_id,
                (SELECT a.status FROM applications a WHERE a.job_id = j.id ORDER BY a.id DESC LIMIT 1) AS latest_application_status
            FROM jobs j
            JOIN companies c ON c.id = j.company_id
            WHERE j.id = ?
            """,
            (job_id,),
        ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Job not found")
        if row["status"] == "discovered":
            conn.execute("UPDATE jobs SET status = 'viewed', updated_at = ? WHERE id = ?", (utc_now(), job_id))
            d = dict(row)
            d["status"] = "viewed"
        else:
            d = dict(row)
    result = _serialize_job(d)
    result["description_html"] = d.get("description_html", "")
    result["questions"] = parse_json_col(d.get("questions_json"), None)
    return result


@router.post("/{job_id}/shortlist")
def shortlist_job(job_id: int) -> Dict[str, Any]:
    with get_conn() as conn:
        row = conn.execute("SELECT id, status FROM jobs WHERE id = ?", (job_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Job not found")
        if row["status"] == "applied":
            raise HTTPException(status_code=400, detail="Job is already applied")
        conn.execute("UPDATE jobs SET status = 'shortlisted', updated_at = ? WHERE id = ?", (utc_now(), job_id))
    return {"id": job_id, "status": "shortlisted"}


@router.post("/{job_id}/dismiss")
def dismiss_job(job_id: int) -> Dict[str, Any]:
    with get_conn() as conn:
        row = conn.execute("SELECT id FROM jobs WHERE id = ?", (job_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Job not found")
        conn.execute("UPDATE jobs SET status = 'dismissed', updated_at = ? WHERE id = ?", (utc_now(), job_id))
    return {"id": job_id, "status": "dismissed"}


@router.post("/{job_id}/inspect-form")
async def inspect_job_form(job_id: int) -> Dict[str, Any]:
    """Fetch live Greenhouse form schema & show matched answers preview without opening browser."""
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Job not found")
        job = dict(row)
        qb_rows = conn.execute("SELECT * FROM question_bank WHERE enabled = 1").fetchall()
        question_bank = [dict(r) for r in qb_rows]

    adapter = registry.get(job["company_id"])
    if not adapter:
        raise HTTPException(status_code=404, detail="Adapter not found")

    try:
        questions = await fetch_job_questions(adapter, job["external_job_id"])
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Failed to fetch live Greenhouse form schema: {exc}")

    with get_conn() as conn:
        conn.execute(
            "UPDATE jobs SET questions_json = ?, updated_at = ? WHERE id = ?",
            (json.dumps(questions), utc_now(), job_id),
        )

    profile = get_profile_dict()
    resume = get_resume()
    matched = match_greenhouse_questions(
        questions=questions,
        profile=profile,
        question_bank=question_bank,
        company_name=adapter.company_name,
        job_title=job["title"],
        has_resume=bool(resume),
        adapter=adapter,
    )
    flagged = [f for f in matched if f["needs_manual_review"]]
    return {
        "job_id": job_id,
        "company_name": adapter.company_name,
        "form_url": job["form_url"],
        "total_fields": len(matched),
        "flagged_count": len(flagged),
        "matched_fields": matched,
    }
