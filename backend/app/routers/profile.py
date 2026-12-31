"""Candidate Master Profile & Approved Question Bank routes."""
from __future__ import annotations

import json
from typing import Any, Dict, List

from fastapi import APIRouter, HTTPException

from ..database import get_conn, utc_now
from ..models import CandidateProfilePayload, QuestionBankCreate, QuestionBankUpdate
from ..services.discovery import get_profile_dict, rescore_all_jobs
from ..services.validators import validate_profile_for_apply

router = APIRouter(prefix="/api", tags=["profile"])


@router.get("/profile")
def get_profile() -> Dict[str, Any]:
    profile = get_profile_dict()
    return {
        "profile": profile,
        "validation_errors": validate_profile_for_apply(profile),
    }


@router.put("/profile")
def update_profile(payload: CandidateProfilePayload) -> Dict[str, Any]:
    now = utc_now()
    with get_conn() as conn:
        conn.execute(
            """
            UPDATE candidate_profile SET
                full_name = ?, email = ?, phone = ?, current_location = ?, current_company = ?,
                total_experience = ?, relevant_experience = ?, current_salary = ?, expected_salary = ?,
                notice_period = ?, linkedin_url = ?, github_url = ?, portfolio_url = ?,
                education_json = ?, skills_json = ?, preferred_locations_json = ?,
                preferred_work_modes_json = ?, work_authorization = ?, requires_sponsorship = ?,
                willing_to_relocate = ?, summary = ?, updated_at = ?
            WHERE id = 1
            """,
            (
                payload.full_name.strip(),
                payload.email.strip(),
                payload.phone.strip(),
                payload.current_location.strip(),
                payload.current_company.strip(),
                payload.total_experience.strip(),
                payload.relevant_experience.strip(),
                payload.current_salary.strip(),
                payload.expected_salary.strip(),
                payload.notice_period.strip(),
                payload.linkedin_url.strip(),
                payload.github_url.strip(),
                payload.portfolio_url.strip(),
                json.dumps([e.model_dump() for e in payload.education]),
                json.dumps([s.strip() for s in payload.skills if s.strip()]),
                json.dumps([l.strip() for l in payload.preferred_locations if l.strip()]),
                json.dumps([m.strip().lower() for m in payload.preferred_work_modes if m.strip()]),
                payload.work_authorization.strip(),
                payload.requires_sponsorship.strip(),
                payload.willing_to_relocate.strip(),
                payload.summary.strip(),
                now,
            ),
        )
    rescored = rescore_all_jobs()
    profile = get_profile_dict()
    return {
        "profile": profile,
        "validation_errors": validate_profile_for_apply(profile),
        "jobs_rescored": rescored,
    }


@router.get("/question-bank")
def list_question_bank() -> Dict[str, Any]:
    with get_conn() as conn:
        rows = conn.execute("SELECT * FROM question_bank ORDER BY id DESC").fetchall()
        return {"items": [dict(r) for r in rows]}


@router.post("/question-bank")
def create_question_bank_entry(payload: QuestionBankCreate) -> Dict[str, Any]:
    now = utc_now()
    with get_conn() as conn:
        cur = conn.execute(
            """
            INSERT INTO question_bank (category, question_pattern, approved_answer, enabled, notes, updated_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                payload.category.strip(),
                payload.question_pattern.strip(),
                payload.approved_answer.strip(),
                int(payload.enabled),
                payload.notes.strip(),
                now,
            ),
        )
        row = conn.execute("SELECT * FROM question_bank WHERE id = ?", (cur.lastrowid,)).fetchone()
        return dict(row)


@router.put("/question-bank/{entry_id}")
def update_question_bank_entry(entry_id: int, payload: QuestionBankUpdate) -> Dict[str, Any]:
    with get_conn() as conn:
        existing = conn.execute("SELECT * FROM question_bank WHERE id = ?", (entry_id,)).fetchone()
        if not existing:
            raise HTTPException(status_code=404, detail="Question bank entry not found")
        cur_d = dict(existing)
        conn.execute(
            """
            UPDATE question_bank SET
                category = ?, question_pattern = ?, approved_answer = ?, enabled = ?, notes = ?, updated_at = ?
            WHERE id = ?
            """,
            (
                payload.category if payload.category is not None else cur_d["category"],
                payload.question_pattern if payload.question_pattern is not None else cur_d["question_pattern"],
                payload.approved_answer if payload.approved_answer is not None else cur_d["approved_answer"],
                int(payload.enabled) if payload.enabled is not None else cur_d["enabled"],
                payload.notes if payload.notes is not None else cur_d["notes"],
                utc_now(),
                entry_id,
            ),
        )
        row = conn.execute("SELECT * FROM question_bank WHERE id = ?", (entry_id,)).fetchone()
        return dict(row)


@router.delete("/question-bank/{entry_id}")
def delete_question_bank_entry(entry_id: int) -> Dict[str, Any]:
    with get_conn() as conn:
        cur = conn.execute("DELETE FROM question_bank WHERE id = ?", (entry_id,))
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="Question bank entry not found")
    return {"deleted": True, "id": entry_id}
