"""Greenhouse job discovery, scoring, deduplication, and portal probing engine."""
from __future__ import annotations

import asyncio
import html
import json
import re
from typing import Any, Dict, List, Optional, Tuple

import httpx
from bs4 import BeautifulSoup

from ..adapters import GreenhouseCompanyAdapter, registry
from ..config import (
    DISCOVERY_CONCURRENCY,
    HTTP_MAX_RETRIES,
    HTTP_TIMEOUT_SECONDS,
    PORTAL_AUDIT_PATH,
    RATE_LIMIT_DELAY_SECONDS,
    USER_AGENT,
)
from ..database import get_conn, parse_json_col, utc_now
from ..logging_config import get_logger, log_event
from .ats_detector import (
    classify_portal,
    detect_form_capabilities,
    detect_verification_signals,
)

logger = get_logger("discovery")

EXPERIENCE_RE = re.compile(r"(\d{1,2})\s*(?:\+|plus|-\s*\d{1,2})?\s*(?:years?|yrs?)\b", re.IGNORECASE)


def strip_html(raw_html: str) -> str:
    if not raw_html:
        return ""
    unescaped = html.unescape(raw_html)
    soup = BeautifulSoup(unescaped, "html.parser")
    text = soup.get_text(separator=" ")
    return re.sub(r"\s+", " ", text).strip()


def detect_work_mode(title: str, location: str, description: str) -> str:
    combined = f"{title} {location} {description[:600]}".lower()
    if any(k in combined for k in ("hybrid", "in-office", "days in office")):
        return "hybrid"
    if any(k in combined for k in ("remote", "work from home", "distributed", "anywhere")):
        return "remote"
    if any(k in combined for k in ("on-site", "onsite", "in person")):
        return "onsite"
    return "onsite" if location and location.strip() else "unspecified"


def extract_experience_years(text: str) -> Optional[float]:
    if not text:
        return None
    matches = [int(m.group(1)) for m in EXPERIENCE_RE.finditer(text)]
    plausible = [y for y in matches if 0 < y <= 20]
    if not plausible:
        return None
    return float(min(plausible))


def _parse_candidate_years(raw: str) -> Optional[float]:
    if not raw:
        return None
    m = re.search(r"(\d+(?:\.\d+)?)", str(raw))
    return float(m.group(1)) if m else None


def score_job_for_profile(
    title: str,
    location: str,
    work_mode: str,
    description_text: str,
    experience_required: Optional[float],
    profile: Dict[str, Any],
) -> Tuple[float, List[str], List[str]]:
    """Return (score 0..100, matched_skills, match_reasons)."""
    if not profile:
        return 0.0, [], []
    skills = [s.strip() for s in (profile.get("skills") or []) if s and s.strip()]
    pref_locs = [l.strip().lower() for l in (profile.get("preferred_locations") or []) if l and l.strip()]
    pref_modes = [m.strip().lower() for m in (profile.get("preferred_work_modes") or []) if m and m.strip()]
    cand_years = _parse_candidate_years(profile.get("total_experience", ""))

    haystack = f"{title} {description_text}".lower()
    title_lower = title.lower()
    loc_lower = (location or "").lower()

    matched_skills: List[str] = []
    reasons: List[str] = []
    score = 0.0

    # Skill matching (up to 55 pts)
    if skills:
        title_hits = 0
        for sk in skills:
            sk_lower = sk.lower()
            if len(sk_lower) <= 2:
                found = bool(re.search(rf"\b{re.escape(sk_lower)}\b", haystack))
                in_title = bool(re.search(rf"\b{re.escape(sk_lower)}\b", title_lower))
            else:
                found = sk_lower in haystack
                in_title = sk_lower in title_lower
            if found:
                matched_skills.append(sk)
                if in_title:
                    title_hits += 1
        skill_ratio = len(matched_skills) / max(len(skills), 1)
        skill_pts = min(55.0, skill_ratio * 45.0 + min(title_hits, 2) * 5.0)
        score += skill_pts
        if matched_skills:
            reasons.append(f"Matched {len(matched_skills)}/{len(skills)} skills: {', '.join(matched_skills[:5])}")

    # Location matching (up to 20 pts)
    if pref_locs:
        if any(pl in loc_lower for pl in pref_locs):
            score += 20.0
            reasons.append(f"Location matches preference ({location})")
        elif work_mode == "remote" and ("remote" in pref_locs or "remote" in pref_modes):
            score += 18.0
            reasons.append("Remote role matches preference")
    elif location:
        score += 5.0

    # Work mode (up to 10 pts)
    if pref_modes and work_mode in pref_modes:
        score += 10.0
        reasons.append(f"Work mode '{work_mode}' enabled in profile")

    # Experience fit (up to 15 pts)
    if cand_years is not None and experience_required is not None:
        if cand_years >= experience_required:
            score += 15.0
            reasons.append(f"Experience meets requirement ({cand_years:g}y vs {experience_required:g}y)")
        elif cand_years + 1.5 >= experience_required:
            score += 9.0
            reasons.append(f"Experience close to requirement ({cand_years:g}y vs {experience_required:g}y)")
        else:
            reasons.append(f"Requires ~{experience_required:g}y (profile: {cand_years:g}y)")
    elif experience_required is None:
        score += 5.0

    return round(min(score, 100.0), 1), matched_skills, reasons


def get_profile_dict() -> Dict[str, Any]:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM candidate_profile WHERE id = 1").fetchone()
        if not row:
            return {}
        d = dict(row)
        d["education"] = parse_json_col(d.pop("education_json", "[]"), [])
        d["skills"] = parse_json_col(d.pop("skills_json", "[]"), [])
        d["preferred_locations"] = parse_json_col(d.pop("preferred_locations_json", "[]"), [])
        d["preferred_work_modes"] = parse_json_col(d.pop("preferred_work_modes_json", "[]"), ["remote", "hybrid", "onsite"])
        return d


def seed_companies_from_registry_and_audit() -> None:
    """Ensure all 30 registered company adapters exist in SQLite and merge portal_audit.json findings."""
    audit_by_slug: Dict[str, Dict[str, Any]] = {}
    probed_at: Optional[str] = None
    if PORTAL_AUDIT_PATH.exists():
        try:
            payload = json.loads(PORTAL_AUDIT_PATH.read_text(encoding="utf-8"))
            probed_at = payload.get("probed_at")
            for p in payload.get("portals", []):
                audit_by_slug[p["slug"]] = p
        except Exception as e:
            log_event(logger, "Failed reading portal_audit.json", error=str(e))

    with get_conn() as conn:
        for adapter in registry.list_adapters():
            audit = audit_by_slug.get(adapter.board_slug, {})
            existing = conn.execute("SELECT id, last_probed_at FROM companies WHERE id = ?", (adapter.company_id,)).fetchone()
            notes_list = []
            if adapter.notes:
                notes_list.append(adapter.notes)
            notes_list.extend(audit.get("notes") or [])

            if not existing:
                conn.execute(
                    """
                    INSERT INTO companies (
                        id, name, board_slug, careers_url, job_listing_url, api_board_url, api_jobs_url,
                        hosted_type, classification, public_listings_accessible, form_accessible_without_login,
                        resume_upload_supported, custom_questions_present, custom_question_count,
                        sample_custom_questions_json, captcha_signals_json, requires_login,
                        submission_method_verified, api_status, live_job_count, last_error,
                        notes_json, adapter_enabled, last_probed_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?)
                    """,
                    (
                        adapter.company_id,
                        adapter.company_name,
                        adapter.board_slug,
                        adapter.careers_url,
                        adapter.job_listing_url,
                        adapter.api_board_url,
                        adapter.api_jobs_url,
                        audit.get("hosted_type") or adapter.expected_hosted_type,
                        audit.get("classification") or "UNPROBED",
                        int(bool(audit.get("public_listings_accessible"))),
                        int(bool(audit.get("application_form_accessible_without_login"))),
                        int(bool(audit.get("resume_upload_supported"))),
                        int(bool(audit.get("custom_questions_present"))),
                        int(audit.get("custom_question_count") or 0),
                        json.dumps(audit.get("sample_custom_questions") or []),
                        json.dumps(audit.get("captcha_or_verification_signals") or []),
                        int(bool(audit.get("requires_login_signal"))),
                        audit.get("submission_method_verified") or "unverified",
                        audit.get("api_status"),
                        int(audit.get("job_count") or 0),
                        audit.get("error"),
                        json.dumps(notes_list),
                        probed_at if audit else None,
                    ),
                )
            elif not existing["last_probed_at"] and audit:
                conn.execute(
                    """
                    UPDATE companies SET
                        hosted_type = ?, classification = ?, public_listings_accessible = ?,
                        form_accessible_without_login = ?, resume_upload_supported = ?,
                        custom_questions_present = ?, custom_question_count = ?,
                        sample_custom_questions_json = ?, captcha_signals_json = ?,
                        requires_login = ?, submission_method_verified = ?, api_status = ?,
                        live_job_count = ?, last_error = ?, notes_json = ?, last_probed_at = ?
                    WHERE id = ?
                    """,
                    (
                        audit.get("hosted_type") or adapter.expected_hosted_type,
                        audit.get("classification") or "UNPROBED",
                        int(bool(audit.get("public_listings_accessible"))),
                        int(bool(audit.get("application_form_accessible_without_login"))),
                        int(bool(audit.get("resume_upload_supported"))),
                        int(bool(audit.get("custom_questions_present"))),
                        int(audit.get("custom_question_count") or 0),
                        json.dumps(audit.get("sample_custom_questions") or []),
                        json.dumps(audit.get("captcha_or_verification_signals") or []),
                        int(bool(audit.get("requires_login_signal"))),
                        audit.get("submission_method_verified") or "unverified",
                        audit.get("api_status"),
                        int(audit.get("job_count") or 0),
                        audit.get("error"),
                        json.dumps(notes_list),
                        probed_at,
                        adapter.company_id,
                    ),
                )


async def _get_with_retry(client: httpx.AsyncClient, url: str) -> httpx.Response:
    last_exc: Optional[Exception] = None
    for attempt in range(1, HTTP_MAX_RETRIES + 1):
        try:
            resp = await client.get(url)
            if resp.status_code in (429, 500, 502, 503, 504) and attempt < HTTP_MAX_RETRIES:
                await asyncio.sleep(0.6 * attempt)
                continue
            return resp
        except Exception as exc:
            last_exc = exc
            if attempt < HTTP_MAX_RETRIES:
                await asyncio.sleep(0.6 * attempt)
    assert last_exc is not None
    raise last_exc


async def probe_company_live(adapter: GreenhouseCompanyAdapter) -> Dict[str, Any]:
    """Re-probe a single Greenhouse portal live and update SQLite classification."""
    now = utc_now()
    async with httpx.AsyncClient(
        headers={"User-Agent": USER_AGENT},
        timeout=HTTP_TIMEOUT_SECONDS,
        follow_redirects=True,
    ) as client:
        public_ok = False
        api_status: Optional[int] = None
        job_count = 0
        hosted_type = adapter.expected_hosted_type
        form_no_login = False
        resume_ok = False
        custom_q_count = 0
        sample_custom: List[str] = []
        signals: List[str] = []
        requires_login = False
        submission_verified = "unverified"
        err_msg: Optional[str] = None
        notes: List[str] = [adapter.notes] if adapter.notes else []

        try:
            resp = await _get_with_retry(client, adapter.api_jobs_url)
            api_status = resp.status_code
            if resp.status_code == 200:
                jobs = (resp.json() or {}).get("jobs") or []
                public_ok = True
                job_count = len(jobs)
                if jobs:
                    sample = jobs[0]
                    jid = str(sample.get("id"))
                    abs_url = sample.get("absolute_url") or adapter.job_detail_url(jid)
                    if "job-boards.greenhouse.io" in abs_url:
                        hosted_type = "job-boards.greenhouse.io"
                    elif "boards.greenhouse.io" in abs_url:
                        hosted_type = "boards.greenhouse.io"
                    elif "gh_jid=" in abs_url:
                        hosted_type = "embedded_gh_jid"
                    else:
                        hosted_type = "custom_domain"

                    q_resp = await _get_with_retry(client, adapter.job_questions_api_url(jid))
                    if q_resp.status_code == 200:
                        questions = (q_resp.json() or {}).get("questions") or []
                        std_keys = {"first_name", "last_name", "email", "phone", "resume", "resume_text", "cover_letter", "cover_letter_text"}
                        for q in questions:
                            fields = q.get("fields") or []
                            if any("resume" in (f.get("name") or "").lower() for f in fields):
                                resume_ok = True
                            if any((f.get("name") or "") not in std_keys for f in fields):
                                if q.get("label"):
                                    sample_custom.append(q["label"].strip())
                        custom_q_count = len(sample_custom)
                        if questions:
                            form_no_login = True
                            submission_verified = "api_questions_verified"

                    form_url = adapter.application_form_url(jid, abs_url).split("#")[0]
                    try:
                        f_resp = await _get_with_retry(client, form_url)
                        if f_resp.status_code == 200:
                            caps = detect_form_capabilities(f_resp.text)
                            if caps["has_form"]:
                                form_no_login = True
                                submission_verified = "greenhouse_hosted_form_accessible"
                            if caps["has_file_upload"]:
                                resume_ok = True
                            signals = detect_verification_signals(f_resp.text)
                            requires_login = bool(caps["login_required"])
                    except Exception as fe:
                        notes.append(f"Form page check failed: {fe}")
            else:
                err_msg = f"HTTP {resp.status_code}"
        except Exception as exc:
            err_msg = str(exc)

        classification = classify_portal(public_ok, job_count, form_no_login, requires_login, signals)

    with get_conn() as conn:
        conn.execute(
            """
            UPDATE companies SET
                hosted_type = ?, classification = ?, public_listings_accessible = ?,
                form_accessible_without_login = ?, resume_upload_supported = ?,
                custom_questions_present = ?, custom_question_count = ?,
                sample_custom_questions_json = ?, captcha_signals_json = ?,
                requires_login = ?, submission_method_verified = ?, api_status = ?,
                live_job_count = ?, last_error = ?, notes_json = ?, last_probed_at = ?
            WHERE id = ?
            """,
            (
                hosted_type,
                classification,
                int(public_ok),
                int(form_no_login),
                int(resume_ok),
                int(custom_q_count > 0),
                custom_q_count,
                json.dumps(sample_custom[:8]),
                json.dumps(signals),
                int(requires_login),
                submission_verified,
                api_status,
                job_count,
                err_msg,
                json.dumps(notes),
                now,
                adapter.company_id,
            ),
        )
        row = conn.execute("SELECT * FROM companies WHERE id = ?", (adapter.company_id,)).fetchone()
        return dict(row) if row else {}


async def discover_jobs_for_company(
    client: httpx.AsyncClient,
    adapter: GreenhouseCompanyAdapter,
    profile: Dict[str, Any],
    include_content: bool = True,
    max_jobs: int = 250,
) -> Dict[str, Any]:
    url = f"{adapter.api_jobs_url}?content=true" if include_content else adapter.api_jobs_url
    now = utc_now()
    summary: Dict[str, Any] = {
        "company_id": adapter.company_id,
        "board_slug": adapter.board_slug,
        "fetched": 0,
        "inserted": 0,
        "updated": 0,
        "error": None,
    }
    try:
        resp = await _get_with_retry(client, url)
        if resp.status_code != 200:
            summary["error"] = f"HTTP {resp.status_code}"
            return summary
        jobs = (resp.json() or {}).get("jobs") or []
        summary["fetched"] = len(jobs)
        subset = jobs[:max_jobs] if max_jobs > 0 else jobs

        with get_conn() as conn:
            for item in subset:
                ext_id = str(item.get("id") or "")
                if not ext_id:
                    continue
                title = (item.get("title") or "").strip()
                depts = item.get("departments") or []
                department = ", ".join(d.get("name", "") for d in depts if d.get("name"))
                location = ((item.get("location") or {}).get("name") or "").strip()
                content_html = item.get("content") or ""
                desc_text = strip_html(content_html) if content_html else ""
                work_mode = detect_work_mode(title, location, desc_text)
                exp_years = extract_experience_years(desc_text)
                abs_url = item.get("absolute_url") or adapter.job_detail_url(ext_id)
                form_url = adapter.application_form_url(ext_id, abs_url)
                score, matched_skills, reasons = score_job_for_profile(
                    title, location, work_mode, desc_text, exp_years, profile
                )

                existing = conn.execute(
                    "SELECT id FROM jobs WHERE company_id = ? AND external_job_id = ?",
                    (adapter.company_id, ext_id),
                ).fetchone()
                if existing:
                    # Preserve user status (shortlisted/applied/dismissed/viewed)
                    conn.execute(
                        """
                        UPDATE jobs SET
                            title = ?, department = ?, location = ?, work_mode = ?,
                            description_html = ?, description_text = ?, absolute_url = ?,
                            form_url = ?, skills_matched_json = ?, experience_required_years = ?,
                            match_score = ?, match_reasons_json = ?, last_seen_at = ?, updated_at = ?
                        WHERE id = ?
                        """,
                        (
                            title,
                            department,
                            location,
                            work_mode,
                            content_html,
                            desc_text,
                            abs_url,
                            form_url,
                            json.dumps(matched_skills),
                            exp_years,
                            score,
                            json.dumps(reasons),
                            now,
                            now,
                            existing["id"],
                        ),
                    )
                    summary["updated"] += 1
                else:
                    conn.execute(
                        """
                        INSERT INTO jobs (
                            company_id, external_job_id, title, department, location, work_mode,
                            description_html, description_text, absolute_url, form_url,
                            skills_matched_json, experience_required_years, match_score,
                            match_reasons_json, status, first_seen_at, last_seen_at, updated_at
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'discovered', ?, ?, ?)
                        """,
                        (
                            adapter.company_id,
                            ext_id,
                            title,
                            department,
                            location,
                            work_mode,
                            content_html,
                            desc_text,
                            abs_url,
                            form_url,
                            json.dumps(matched_skills),
                            exp_years,
                            score,
                            json.dumps(reasons),
                            now,
                            now,
                            now,
                        ),
                    )
                    summary["inserted"] += 1

            conn.execute(
                "UPDATE companies SET live_job_count = ?, last_synced_at = ?, public_listings_accessible = 1, last_error = NULL WHERE id = ?",
                (len(jobs), now, adapter.company_id),
            )
    except Exception as exc:
        err = adapter.handle_error(exc, context="discover_jobs")
        summary["error"] = err["message"]
        log_event(logger, "Job discovery error", level=40, **err)
    return summary


async def discover_jobs(
    company_ids: Optional[List[str]] = None,
    include_content: bool = True,
    max_jobs_per_company: int = 250,
) -> Dict[str, Any]:
    """Run rate-limited job discovery across selected or all enabled companies."""
    profile = get_profile_dict()
    with get_conn() as conn:
        disabled = {
            r["id"] for r in conn.execute("SELECT id FROM companies WHERE adapter_enabled = 0").fetchall()
        }

    adapters = registry.list_adapters()
    if company_ids:
        wanted = {c.strip().lower() for c in company_ids}
        adapters = [a for a in adapters if a.company_id in wanted or a.board_slug in wanted]
    else:
        adapters = [a for a in adapters if a.company_id not in disabled]

    sem = asyncio.Semaphore(DISCOVERY_CONCURRENCY)
    results: List[Dict[str, Any]] = []

    async with httpx.AsyncClient(
        headers={"User-Agent": USER_AGENT},
        timeout=HTTP_TIMEOUT_SECONDS,
        follow_redirects=True,
    ) as client:
        async def run_one(ad: GreenhouseCompanyAdapter) -> Dict[str, Any]:
            async with sem:
                res = await discover_jobs_for_company(
                    client, ad, profile, include_content=include_content, max_jobs=max_jobs_per_company
                )
                await asyncio.sleep(RATE_LIMIT_DELAY_SECONDS)
                return res

        results = await asyncio.gather(*(run_one(a) for a in adapters))

    return {
        "companies_scanned": len(results),
        "total_fetched": sum(r["fetched"] for r in results),
        "total_inserted": sum(r["inserted"] for r in results),
        "total_updated": sum(r["updated"] for r in results),
        "errors": [r for r in results if r["error"]],
        "results": results,
    }


async def fetch_job_questions(adapter: GreenhouseCompanyAdapter, external_job_id: str) -> List[Dict[str, Any]]:
    """Fetch live Greenhouse application form questions JSON for a single job."""
    async with httpx.AsyncClient(
        headers={"User-Agent": USER_AGENT},
        timeout=HTTP_TIMEOUT_SECONDS,
        follow_redirects=True,
    ) as client:
        resp = await _get_with_retry(client, adapter.job_questions_api_url(external_job_id))
        if resp.status_code != 200:
            raise RuntimeError(f"Questions API returned HTTP {resp.status_code} for {adapter.board_slug}/{external_job_id}")
        data = resp.json() or {}
        questions = data.get("questions") or []
        return questions


def rescore_all_jobs() -> int:
    """Recompute match scores for all stored jobs whenever candidate profile changes."""
    profile = get_profile_dict()
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT id, title, location, work_mode, description_text, experience_required_years FROM jobs"
        ).fetchall()
        for r in rows:
            score, matched_skills, reasons = score_job_for_profile(
                r["title"],
                r["location"],
                r["work_mode"],
                r["description_text"],
                r["experience_required_years"],
                profile,
            )
            conn.execute(
                "UPDATE jobs SET match_score = ?, skills_matched_json = ?, match_reasons_json = ? WHERE id = ?",
                (score, json.dumps(matched_skills), json.dumps(reasons), r["id"]),
            )
        return len(rows)
