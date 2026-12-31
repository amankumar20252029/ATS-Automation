"""Playwright browser automation for Greenhouse application autofill (Mode A) & approved submit (Mode B).

Strict guardrails:
- NEVER bypass CAPTCHA, Cloudflare Turnstile, anti-bot gates, login walls, or Greenhouse Security Codes (Email OTP).
- Mode A ALWAYS stops before clicking Submit, validates all mandatory fields, and captures a screenshot.
- Mode B requires explicit user approval and ONLY marks an application 'submitted' when positive portal confirmation is detected.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from ..adapters import GreenhouseCompanyAdapter, registry
from ..config import PLAYWRIGHT_HEADLESS, PLAYWRIGHT_TIMEOUT_MS, SCREENSHOT_DIR, ensure_directories
from ..database import get_conn, parse_json_col, record_application_event, utc_now
from ..logging_config import get_logger, log_event
from .ats_detector import detect_login_required, detect_verification_signals
from .discovery import fetch_job_questions, get_profile_dict
from .question_matcher import match_field_answer, match_greenhouse_questions
from .resume_storage import get_resume, get_resume_disk_path
from .validators import validate_application_answers, validate_profile_for_apply

logger = get_logger("playwright")


def _load_question_bank() -> List[Dict[str, Any]]:
    with get_conn() as conn:
        rows = conn.execute("SELECT * FROM question_bank WHERE enabled = 1 ORDER BY id ASC").fetchall()
        return [dict(r) for r in rows]


def _normalize_text(value: str) -> str:
    return re.sub(r"\s+", " ", (value or "").replace("*", "")).strip()


def _launch_browser(playwright_instance: Any, headless: bool = True) -> Any:
    """Launch Playwright Chromium, falling back to local Google Chrome channel if installed."""
    launch_opts = {"headless": headless}
    try:
        return playwright_instance.chromium.launch(**launch_opts)
    except Exception:
        return playwright_instance.chromium.launch(channel="chrome", **launch_opts)


def _find_form_frame(page: Any) -> Any:
    """Return the active Greenhouse form frame (iframe if embedded, otherwise main page)."""
    for frame in page.frames:
        f_url = (frame.url or "").lower()
        if "greenhouse.io" in f_url and frame != page.main_frame:
            return frame
    return page


def _try_dismiss_cookies(target: Any, adapter: GreenhouseCompanyAdapter) -> None:
    for sel in adapter.field_selectors.get("cookie_dismiss", []):
        try:
            loc = target.locator(sel).first
            if loc.is_visible(timeout=800):
                loc.click(timeout=1500)
                return
        except Exception:
            continue


def _try_click_apply_if_needed(target: Any, adapter: GreenhouseCompanyAdapter) -> None:
    """If the form isn't visible yet, click the Apply button on the job description page."""
    try:
        if target.locator("#first_name, input[name='first_name'], input[type='email']").first.is_visible(timeout=1200):
            return
    except Exception:
        pass
    for sel in adapter.field_selectors.get("apply_button", []):
        try:
            loc = target.locator(sel).first
            if loc.is_visible(timeout=1200):
                loc.click(timeout=4000)
                try:
                    target.wait_for_timeout(1200)
                except Exception:
                    pass
                return
        except Exception:
            continue


def _fill_text_field_by_selectors(target: Any, selectors: List[str], value: str) -> bool:
    if not value:
        return False
    for sel in selectors:
        try:
            loc = target.locator(sel).first
            if loc.count() > 0 and loc.is_visible(timeout=1000):
                loc.fill(str(value), timeout=4000)
                return True
        except Exception:
            continue
    return False


def _fill_label_mapped_field(target: Any, label: str, value: str, field_type: str, options: List[str]) -> bool:
    if not value:
        return False
    clean_label = _normalize_text(label)
    if not clean_label:
        return False
    # Try Playwright get_by_label
    try:
        loc = target.get_by_label(re.compile(re.escape(clean_label[:40]), re.IGNORECASE)).first
        if loc.count() > 0 and loc.is_visible(timeout=800):
            tag = (loc.evaluate("el => el.tagName.toLowerCase()") or "").strip()
            if tag == "select":
                try:
                    loc.select_option(label=value, timeout=3000)
                except Exception:
                    loc.select_option(value=value, timeout=3000)
                return True
            if tag in ("input", "textarea"):
                itype = (loc.get_attribute("type") or "text").lower()
                if itype in ("radio", "checkbox"):
                    loc.check(timeout=3000)
                    return True
                # React-select combobox input
                role = (loc.get_attribute("role") or "").lower()
                if role == "combobox" or "select" in field_type.lower():
                    loc.click(timeout=2000)
                    loc.fill(str(value), timeout=2000)
                    target.wait_for_timeout(350)
                    opt_loc = target.locator(f'[role="option"]:has-text("{value}")').first
                    if opt_loc.count() > 0:
                        opt_loc.click(timeout=2000)
                        return True
                    target.keyboard.press("Enter")
                    return True
                loc.fill(str(value), timeout=4000)
                return True
    except Exception:
        pass
    return False


def _upload_resume(target: Any, adapter: GreenhouseCompanyAdapter, resume_path: Path) -> Tuple[bool, str]:
    selectors = adapter.field_selectors.get("resume_file", ['input[type="file"]'])
    for sel in selectors:
        try:
            loc = target.locator(sel).first
            if loc.count() > 0:
                loc.set_input_files(str(resume_path), timeout=6000)
                return True, f"Uploaded resume via selector {sel}"
        except Exception:
            continue
    return False, "Could not locate resume file input on application form."


def _fill_all_fields_on_page(
    target: Any,
    adapter: GreenhouseCompanyAdapter,
    fields: List[Dict[str, Any]],
    resume_path: Optional[Path],
) -> Tuple[int, bool, List[str]]:
    """Populate standard & custom fields on the live form page."""
    filled_count = 0
    resume_uploaded = False
    notes: List[str] = []

    by_name = {f.get("name", ""): f for f in fields if f.get("name")}
    # Standard selectors first
    std_map = [
        ("first_name", adapter.field_selectors.get("first_name", [])),
        ("last_name", adapter.field_selectors.get("last_name", [])),
        ("full_name", adapter.field_selectors.get("full_name", [])),
        ("email", adapter.field_selectors.get("email", [])),
        ("phone", adapter.field_selectors.get("phone", [])),
        ("location", adapter.field_selectors.get("location", [])),
    ]
    handled_names = set()
    for key, selectors in std_map:
        f = by_name.get(key)
        if f and f.get("value"):
            if _fill_text_field_by_selectors(target, selectors, str(f["value"])):
                f["populated_in_browser"] = True
                filled_count += 1
                handled_names.add(key)

    # Resume upload
    if resume_path and resume_path.exists():
        ok, msg = _upload_resume(target, adapter, resume_path)
        resume_uploaded = ok
        notes.append(msg)
        for f in fields:
            if f.get("type") in ("input_file", "file") and "resume" in (f.get("name", "") + f.get("label", "")).lower():
                f["file_attached"] = ok
                f["populated_in_browser"] = ok
                handled_names.add(f.get("name", ""))

    # Custom / remaining fields
    for f in fields:
        fname = f.get("name", "")
        if fname in handled_names or f.get("source") == "skipped":
            continue
        val = f.get("value")
        if val is None or str(val).strip() == "":
            continue
        if f.get("type") in ("input_file", "file"):
            continue
        if _fill_label_mapped_field(target, f.get("label", ""), str(val), f.get("type", ""), f.get("options") or []):
            f["populated_in_browser"] = True
            filled_count += 1
        else:
            f["populated_in_browser"] = False
            notes.append(f"Could not auto-locate DOM element for '{f.get('label', fname)}'")

    return filled_count, resume_uploaded, notes


def _prepare_matched_fields(
    adapter: GreenhouseCompanyAdapter,
    job: Dict[str, Any],
    profile: Dict[str, Any],
    question_bank: List[Dict[str, Any]],
    has_resume: bool,
    existing_overrides: Optional[Dict[str, Any]] = None,
) -> Tuple[List[Dict[str, Any]], str]:
    """Fetch Greenhouse questions JSON if needed and compute truthful field matches."""
    questions = parse_json_col(job.get("questions_json"), None)
    source = "cached_questions"
    if not questions:
        try:
            import asyncio

            questions = asyncio.run(fetch_job_questions(adapter, job["external_job_id"]))
            source = "live_greenhouse_api"
            with get_conn() as conn:
                conn.execute(
                    "UPDATE jobs SET questions_json = ?, updated_at = ? WHERE id = ?",
                    (json.dumps(questions), utc_now(), job["id"]),
                )
        except Exception as exc:
            log_event(logger, "Questions API fetch failed; using minimal standard schema", error=str(exc))
            questions = [
                {"label": "First Name", "required": True, "fields": [{"name": "first_name", "type": "input_text"}]},
                {"label": "Last Name", "required": True, "fields": [{"name": "last_name", "type": "input_text"}]},
                {"label": "Email", "required": True, "fields": [{"name": "email", "type": "input_text"}]},
                {"label": "Phone", "required": False, "fields": [{"name": "phone", "type": "input_text"}]},
                {"label": "Resume/CV", "required": True, "fields": [{"name": "resume", "type": "input_file"}]},
            ]
            source = "fallback_standard_schema"

    fields = match_greenhouse_questions(
        questions=questions,
        profile=profile,
        question_bank=question_bank,
        company_name=adapter.company_name,
        job_title=job["title"],
        has_resume=has_resume,
        adapter=adapter,
    )

    if existing_overrides:
        for f in fields:
            fk = f.get("field_key")
            if fk in existing_overrides and str(existing_overrides[fk]).strip() != "":
                f["value"] = existing_overrides[fk]
                f["source"] = "user_override"
                f["confidence"] = 1.0
                f["needs_manual_review"] = False
                f["reason"] = "Explicitly provided/edited by candidate."

    return fields, source


def run_autofill_mode_a(
    application_id: int,
    resume_id: Optional[int] = None,
    headless: bool = PLAYWRIGHT_HEADLESS,
    use_playwright: bool = True,
) -> Dict[str, Any]:
    """Execute MODE A (Auto Fill): populate form, upload resume, validate, screenshot, STOP before submit."""
    ensure_directories()
    with get_conn() as conn:
        app_row = conn.execute("SELECT * FROM applications WHERE id = ?", (application_id,)).fetchone()
        if not app_row:
            raise ValueError(f"Application {application_id} not found")
        app = dict(app_row)
        job_row = conn.execute("SELECT * FROM jobs WHERE id = ?", (app["job_id"],)).fetchone()
        if not job_row:
            raise ValueError(f"Job {app['job_id']} not found")
        job = dict(job_row)
        conn.execute(
            "UPDATE applications SET status = 'filling', mode = 'autofill', updated_at = ? WHERE id = ?",
            (utc_now(), application_id),
        )
        record_application_event(conn, application_id, "autofill_started", "filling", "Mode A autofill started")

    adapter = registry.get(app["company_id"])
    if not adapter:
        raise ValueError(f"No adapter found for company '{app['company_id']}'")

    profile = get_profile_dict()
    profile_errors = validate_profile_for_apply(profile)
    resume = get_resume(resume_id or app.get("resume_id"))
    resume_path = get_resume_disk_path(resume) if resume else None
    question_bank = _load_question_bank()

    # Preserve any previously entered user overrides
    prev_fields = parse_json_col(app.get("filled_fields_json"), [])
    overrides = {
        f["field_key"]: f["value"]
        for f in prev_fields
        if f.get("source") == "user_override" and f.get("value") is not None
    }

    fields, schema_source = _prepare_matched_fields(
        adapter, job, profile, question_bank, has_resume=bool(resume_path and resume_path.exists()), existing_overrides=overrides
    )

    screenshot_rel: Optional[str] = None
    verification_signals: List[str] = []
    form_variant = f"schema:{schema_source}"
    status = "pending_approval"
    error_category: Optional[str] = None
    error_message: Optional[str] = None
    automation_notes: List[str] = []

    if use_playwright:
        try:
            from playwright.sync_api import sync_playwright

            form_url = job.get("form_url") or adapter.application_form_url(job["external_job_id"], job.get("absolute_url"))
            with sync_playwright() as p:
                browser = _launch_browser(p, headless=headless)
                context = browser.new_context(viewport={"width": 1280, "height": 960})
                page = context.new_page()
                page.set_default_timeout(PLAYWRIGHT_TIMEOUT_MS)
                try:
                    page.goto(form_url, wait_until="domcontentloaded", timeout=PLAYWRIGHT_TIMEOUT_MS)
                    page.wait_for_timeout(1500)
                    target = _find_form_frame(page)
                    _try_dismiss_cookies(target, adapter)
                    _try_click_apply_if_needed(target, adapter)
                    page.wait_for_timeout(800)

                    html = target.content()
                    form_variant = adapter.detect_variant(target.url, html)
                    verification_signals = detect_verification_signals(html)

                    if detect_login_required(html):
                        status = "failed"
                        error_category = "login_required"
                        error_message = "Portal requires candidate login/account creation. Halted cleanly."
                    elif verification_signals:
                        automation_notes.append(
                            f"Detected verification gate(s): {', '.join(verification_signals)}. Will NOT bypass; form paused for manual completion."
                        )

                    if status != "failed":
                        filled_cnt, resume_ok, fill_notes = _fill_all_fields_on_page(target, adapter, fields, resume_path)
                        automation_notes.extend(fill_notes)
                        automation_notes.append(f"Populated {filled_cnt} field(s); resume_uploaded={resume_ok}")
                        if verification_signals:
                            status = "blocked_verification"
                            error_category = "verification_blocked"
                            error_message = f"Verification detected ({', '.join(verification_signals)}). Complete manually after review."

                    shot_name = f"app_{application_id}_autofill.png"
                    shot_path = SCREENSHOT_DIR / shot_name
                    page.screenshot(path=str(shot_path), full_page=True)
                    screenshot_rel = shot_name
                finally:
                    browser.close()
        except Exception as exc:
            err_info = adapter.handle_error(exc, context="playwright_autofill")
            automation_notes.append(f"Playwright note: {err_info['message']}")
            if err_info["category"] == "playwright_setup_required":
                # Keep schema preview usable and transparently report browser isn't installed yet
                error_category = err_info["category"]
                error_message = "Playwright browser not yet installed. Showing schema-matched preview only. Run `playwright install chromium` to enable live browser autofill & screenshots."
                status = "pending_approval"
            else:
                error_category = err_info["category"]
                error_message = err_info["message"]
                status = "failed"

    flagged = [f for f in fields if f.get("needs_manual_review")]
    validation_errors = profile_errors + validate_application_answers(fields)
    now = utc_now()

    with get_conn() as conn:
        conn.execute(
            """
            UPDATE applications SET
                status = ?, form_variant = ?, resume_id = ?,
                filled_fields_json = ?, flagged_questions_json = ?,
                validation_errors_json = ?, verification_signals_json = ?,
                screenshot_path = COALESCE(?, screenshot_path),
                error_category = ?, error_message = ?,
                updated_at = ?
            WHERE id = ?
            """,
            (
                status,
                form_variant,
                resume["id"] if resume else None,
                json.dumps(fields),
                json.dumps(flagged),
                json.dumps(validation_errors),
                json.dumps(verification_signals),
                screenshot_rel,
                error_category,
                error_message,
                now,
                application_id,
            ),
        )
        record_application_event(
            conn,
            application_id,
            "autofill_completed",
            status,
            f"Mode A finished: {len(fields)} fields analyzed, {len(flagged)} flagged, {len(validation_errors)} validation issue(s).",
            {"notes": automation_notes, "variant": form_variant, "verification_signals": verification_signals},
        )
        updated = conn.execute("SELECT * FROM applications WHERE id = ?", (application_id,)).fetchone()
        return dict(updated) if updated else {}


def run_submit_mode_b(
    application_id: int,
    explicit_approval: bool,
    answer_overrides: Optional[List[Dict[str, Any]]] = None,
    headless: bool = PLAYWRIGHT_HEADLESS,
    dry_run_preview_only: bool = False,
) -> Dict[str, Any]:
    """Execute MODE B (Approval & Submission): strictly requires explicit approval & portal confirmation."""
    if not explicit_approval:
        raise ValueError("Explicit candidate approval is required before submitting an application.")

    with get_conn() as conn:
        app_row = conn.execute("SELECT * FROM applications WHERE id = ?", (application_id,)).fetchone()
        if not app_row:
            raise ValueError(f"Application {application_id} not found")
        app = dict(app_row)
        # Prevent duplicate submission of an already-submitted job
        dup = conn.execute(
            "SELECT id FROM applications WHERE job_id = ? AND status = 'submitted' AND id != ?",
            (app["job_id"], application_id),
        ).fetchone()
        if dup:
            raise ValueError(f"Duplicate blocked: job {app['job_id']} was already submitted (application #{dup['id']}).")
        if app["status"] == "submitted":
            raise ValueError("Application is already confirmed submitted.")
        job_row = conn.execute("SELECT * FROM jobs WHERE id = ?", (app["job_id"],)).fetchone()
        job = dict(job_row)

    fields = parse_json_col(app.get("filled_fields_json"), [])
    if answer_overrides:
        override_map = {o["field_key"]: o["value"] for o in answer_overrides}
        for f in fields:
            fk = f.get("field_key")
            if fk in override_map:
                f["value"] = override_map[fk]
                f["source"] = "user_override"
                f["confidence"] = 1.0
                f["needs_manual_review"] = False
                f["reason"] = "Reviewed and approved by candidate."

    validation_errors = validate_application_answers(fields)
    if validation_errors:
        now = utc_now()
        with get_conn() as conn:
            conn.execute(
                """
                UPDATE applications SET
                    filled_fields_json = ?, validation_errors_json = ?,
                    flagged_questions_json = ?, status = 'pending_approval',
                    error_category = 'validation_error',
                    error_message = 'Mandatory or invalid fields must be resolved before submission.',
                    updated_at = ?
                WHERE id = ?
                """,
                (
                    json.dumps(fields),
                    json.dumps(validation_errors),
                    json.dumps([f for f in fields if f.get("needs_manual_review")]),
                    now,
                    application_id,
                ),
            )
            record_application_event(
                conn, application_id, "submit_blocked_validation", "pending_approval",
                f"Submission halted: {len(validation_errors)} validation issue(s) remain.",
                {"errors": validation_errors},
            )
            return dict(conn.execute("SELECT * FROM applications WHERE id = ?", (application_id,)).fetchone())

    adapter = registry.get(app["company_id"])
    if not adapter:
        raise ValueError(f"No adapter found for '{app['company_id']}'")

    now = utc_now()
    with get_conn() as conn:
        conn.execute(
            """
            UPDATE applications SET
                mode = 'approval', user_approved = 1, approved_at = ?,
                filled_fields_json = ?, validation_errors_json = '[]',
                flagged_questions_json = ?, updated_at = ?
            WHERE id = ?
            """,
            (now, json.dumps(fields), json.dumps([f for f in fields if f.get("needs_manual_review")]), now, application_id),
        )
        record_application_event(conn, application_id, "user_approved", "pending_approval", "Candidate explicitly approved application for submission.")

    if dry_run_preview_only:
        with get_conn() as conn:
            record_application_event(
                conn, application_id, "dry_run_submit", "pending_approval",
                "Dry-run verification completed. NOT submitted to portal (never reported as submitted without live confirmation).",
            )
            return dict(conn.execute("SELECT * FROM applications WHERE id = ?", (application_id,)).fetchone())

    resume = get_resume(app.get("resume_id"))
    resume_path = get_resume_disk_path(resume) if resume else None

    status = "failed"
    submit_shot_rel: Optional[str] = None
    confirmation_text: Optional[str] = None
    confirmation_url: Optional[str] = None
    verification_signals: List[str] = []
    error_category: Optional[str] = None
    error_message: Optional[str] = None

    try:
        from playwright.sync_api import sync_playwright

        form_url = job.get("form_url") or adapter.application_form_url(job["external_job_id"], job.get("absolute_url"))
        with sync_playwright() as p:
            browser = _launch_browser(p, headless=headless)
            context = browser.new_context(viewport={"width": 1280, "height": 960})
            page = context.new_page()
            page.set_default_timeout(PLAYWRIGHT_TIMEOUT_MS)
            try:
                page.goto(form_url, wait_until="domcontentloaded", timeout=PLAYWRIGHT_TIMEOUT_MS)
                page.wait_for_timeout(1500)
                target = _find_form_frame(page)
                _try_dismiss_cookies(target, adapter)
                _try_click_apply_if_needed(target, adapter)
                page.wait_for_timeout(800)

                html_before = target.content()
                verification_signals = detect_verification_signals(html_before)
                if verification_signals:
                    status = "blocked_verification"
                    error_category = "verification_blocked"
                    error_message = f"Submission halted — verification gate detected: {', '.join(verification_signals)}. Complete manually in browser."
                else:
                    _fill_all_fields_on_page(target, adapter, fields, resume_path)
                    clicked = False
                    for sel in adapter.field_selectors.get("submit_button", []):
                        try:
                            btn = target.locator(sel).first
                            if btn.is_visible(timeout=1500):
                                btn.click(timeout=5000)
                                clicked = True
                                break
                        except Exception:
                            continue

                    if not clicked:
                        status = "failed"
                        error_category = "submit_button_not_found"
                        error_message = "Could not locate Submit button on application form."
                    else:
                        page.wait_for_timeout(4500)
                        html_after = target.content()
                        body_text = target.inner_text("body")
                        after_url = target.url
                        post_signals = detect_verification_signals(html_after)
                        confirm = adapter.is_submission_confirmed(after_url, body_text)
                        if confirm:
                            status = "submitted"
                            confirmation_text = confirm
                            confirmation_url = after_url
                        elif post_signals:
                            verification_signals = post_signals
                            status = "blocked_verification"
                            error_category = "verification_blocked"
                            error_message = f"Portal requested additional verification after Submit: {', '.join(post_signals)}. NOT marked submitted."
                        else:
                            status = "failed"
                            error_category = "submission_unconfirmed"
                            error_message = "Submit clicked, but portal did NOT display a recognized confirmation message. Review screenshot before retrying to avoid duplicate submission."

                shot_name = f"app_{application_id}_submit.png"
                page.screenshot(path=str(SCREENSHOT_DIR / shot_name), full_page=True)
                submit_shot_rel = shot_name
            finally:
                browser.close()
    except Exception as exc:
        err_info = adapter.handle_error(exc, context="playwright_submit")
        status = "failed"
        error_category = err_info["category"]
        error_message = err_info["message"]

    fin_now = utc_now()
    with get_conn() as conn:
        conn.execute(
            """
            UPDATE applications SET
                status = ?, submit_screenshot_path = COALESCE(?, submit_screenshot_path),
                confirmation_text = ?, confirmation_url = ?,
                verification_signals_json = ?, error_category = ?, error_message = ?,
                submitted_at = ?, updated_at = ?
            WHERE id = ?
            """,
            (
                status,
                submit_shot_rel,
                confirmation_text,
                confirmation_url,
                json.dumps(verification_signals),
                error_category,
                error_message,
                fin_now if status == "submitted" else None,
                fin_now,
                application_id,
            ),
        )
        if status == "submitted":
            conn.execute("UPDATE jobs SET status = 'applied', updated_at = ? WHERE id = ?", (fin_now, app["job_id"]))
        record_application_event(
            conn,
            application_id,
            f"submit_{status}",
            status,
            confirmation_text or error_message or f"Submit ended with status {status}",
            {"confirmation_url": confirmation_url, "verification_signals": verification_signals},
        )
        return dict(conn.execute("SELECT * FROM applications WHERE id = ?", (application_id,)).fetchone())
