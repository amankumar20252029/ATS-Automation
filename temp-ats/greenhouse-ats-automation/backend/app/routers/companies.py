"""Company Portals & 30-adapter inspection/probing routes."""
from __future__ import annotations

import asyncio
from typing import Any, Dict, List

from fastapi import APIRouter, HTTPException

from ..adapters import registry
from ..database import get_conn, parse_json_col
from ..models import CompanyToggleRequest
from ..services.discovery import probe_company_live

router = APIRouter(prefix="/api/companies", tags=["companies"])


def _serialize_company(row_d: Dict[str, Any]) -> Dict[str, Any]:
    adapter = registry.get(row_d["id"])
    return {
        "id": row_d["id"],
        "name": row_d["name"],
        "board_slug": row_d["board_slug"],
        "requested_slug": adapter.requested_slug if adapter else row_d["board_slug"],
        "careers_url": row_d["careers_url"],
        "job_listing_url": row_d["job_listing_url"],
        "api_board_url": row_d["api_board_url"],
        "api_jobs_url": row_d["api_jobs_url"],
        "hosted_type": row_d["hosted_type"],
        "classification": row_d["classification"],
        "public_listings_accessible": bool(row_d["public_listings_accessible"]),
        "form_accessible_without_login": bool(row_d["form_accessible_without_login"]),
        "resume_upload_supported": bool(row_d["resume_upload_supported"]),
        "custom_questions_present": bool(row_d["custom_questions_present"]),
        "custom_question_count": row_d["custom_question_count"],
        "sample_custom_questions": parse_json_col(row_d["sample_custom_questions_json"], []),
        "captcha_signals": parse_json_col(row_d["captcha_signals_json"], []),
        "requires_login": bool(row_d["requires_login"]),
        "submission_method_verified": row_d["submission_method_verified"],
        "api_status": row_d["api_status"],
        "live_job_count": row_d["live_job_count"],
        "last_error": row_d["last_error"],
        "notes": parse_json_col(row_d["notes_json"], []),
        "adapter_enabled": bool(row_d["adapter_enabled"]),
        "last_probed_at": row_d["last_probed_at"],
        "last_synced_at": row_d["last_synced_at"],
        "adapter_metadata": adapter.to_metadata() if adapter else None,
        "stats": {
            "jobs_discovered": row_d.get("jobs_discovered", 0),
            "jobs_shortlisted": row_d.get("jobs_shortlisted", 0),
            "forms_completed": row_d.get("forms_completed", 0),
            "pending_approval": row_d.get("pending_approval", 0),
            "submitted": row_d.get("submitted", 0),
            "failed": row_d.get("failed", 0),
        },
    }


@router.get("")
def list_companies() -> Dict[str, Any]:
    with get_conn() as conn:
        rows = conn.execute(
            """
            SELECT c.*,
                (SELECT COUNT(*) FROM jobs j WHERE j.company_id = c.id) AS jobs_discovered,
                (SELECT COUNT(*) FROM jobs j WHERE j.company_id = c.id AND j.status = 'shortlisted') AS jobs_shortlisted,
                (SELECT COUNT(*) FROM applications a WHERE a.company_id = c.id AND a.status IN ('pending_approval','submitted','autofilled')) AS forms_completed,
                (SELECT COUNT(*) FROM applications a WHERE a.company_id = c.id AND a.status = 'pending_approval') AS pending_approval,
                (SELECT COUNT(*) FROM applications a WHERE a.company_id = c.id AND a.status = 'submitted') AS submitted,
                (SELECT COUNT(*) FROM applications a WHERE a.company_id = c.id AND a.status IN ('failed','blocked_verification','incomplete')) AS failed
            FROM companies c
            ORDER BY c.name ASC
            """
        ).fetchall()
    items = [_serialize_company(dict(r)) for r in rows]
    return {"total": len(items), "items": items}


@router.get("/{company_id}")
def get_company(company_id: str) -> Dict[str, Any]:
    adapter = registry.get(company_id)
    if not adapter:
        raise HTTPException(status_code=404, detail="Company adapter not found")
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM companies WHERE id = ?", (adapter.company_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Company record not found")
    return _serialize_company(dict(row))


@router.patch("/{company_id}")
def toggle_company(company_id: str, payload: CompanyToggleRequest) -> Dict[str, Any]:
    adapter = registry.get(company_id)
    if not adapter:
        raise HTTPException(status_code=404, detail="Company adapter not found")
    with get_conn() as conn:
        conn.execute(
            "UPDATE companies SET adapter_enabled = ? WHERE id = ?",
            (int(payload.adapter_enabled), adapter.company_id),
        )
        row = conn.execute("SELECT * FROM companies WHERE id = ?", (adapter.company_id,)).fetchone()
    return _serialize_company(dict(row))


@router.post("/{company_id}/probe")
async def probe_single_company(company_id: str) -> Dict[str, Any]:
    adapter = registry.get(company_id)
    if not adapter:
        raise HTTPException(status_code=404, detail="Company adapter not found")
    row_d = await probe_company_live(adapter)
    return _serialize_company(row_d)


@router.post("/probe-all")
async def probe_all_companies() -> Dict[str, Any]:
    adapters = registry.list_adapters()
    sem = asyncio.Semaphore(6)

    async def run_one(ad):
        async with sem:
            return await probe_company_live(ad)

    results = await asyncio.gather(*(run_one(a) for a in adapters))
    return {"probed": len(results), "items": [_serialize_company(r) for r in results]}
