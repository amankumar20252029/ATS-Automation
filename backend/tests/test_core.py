"""Unit tests for adapters, validators, question matching, scoring, and ATS detection."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.adapters import registry
from app.services.ats_detector import detect_ats_variant, detect_verification_signals
from app.services.discovery import detect_work_mode, extract_experience_years, score_job_for_profile
from app.services.question_matcher import match_field_answer, split_full_name
from app.services.validators import (
    validate_application_answers,
    validate_email,
    validate_phone,
    validate_resume_upload,
    validate_url,
)


def test_thirty_unique_adapters_loaded() -> None:
    adapters = registry.list_adapters()
    assert len(adapters) == 30
    ids = {a.company_id for a in adapters}
    slugs = {a.board_slug for a in adapters}
    assert len(ids) == 30
    assert len(slugs) == 30
    # Verify slug overrides resolved during live probe
    assert registry.get("razorpay").board_slug == "razorpaysoftwareprivatelimited"
    assert registry.get("towerresearch").board_slug == "towerresearchcapital"
    assert registry.get("cloudflare").expected_hosted_type == "boards.greenhouse.io"
    assert registry.get("stripe").expected_hosted_type == "embedded_gh_jid"


def test_validators() -> None:
    assert validate_email("dev@example.com") is None
    assert validate_email("not-an-email") is not None
    assert validate_phone("+91 9876543210") is None
    assert validate_phone("123") is not None
    assert validate_url("https://github.com/user") is None
    assert validate_url("ftp://bad") is not None
    assert validate_resume_upload("resume.pdf", 1024) is None
    assert validate_resume_upload("malware.exe", 1024) is not None


def test_ats_variant_and_verification_detection() -> None:
    assert detect_ats_variant("https://job-boards.greenhouse.io/anaplan/jobs/1") == "greenhouse_react_spa"
    assert detect_ats_variant("https://boards.greenhouse.io/cloudflare/jobs/1") == "greenhouse_classic_board"
    assert detect_ats_variant("https://stripe.com/jobs/listing/x?gh_jid=123") == "embedded_gh_jid"
    sigs = detect_verification_signals('<div class="g-recaptcha"></div><input name="security_code"/>')
    assert "reCAPTCHA" in sigs
    assert "Greenhouse Security Code (Email OTP)" in sigs


def test_question_matcher_never_fabricates() -> None:
    profile = {
        "full_name": "Aman Kumar",
        "email": "aman@example.com",
        "phone": "+91 9876543210",
        "work_authorization": "",  # intentionally empty
        "skills": ["Python", "React"],
    }
    first, last = split_full_name(profile["full_name"])
    assert (first, last) == ("Aman", "Kumar")

    auth = match_field_answer(
        label="Are you legally authorized to work in India?",
        field_name="question_123",
        field_type="multi_value_single_select",
        required=True,
        options=["Yes", "No"],
        profile=profile,
        question_bank=[],
    )
    assert auth["value"] == ""
    assert auth["needs_manual_review"] is True

    # Approved template substitution
    why = match_field_answer(
        label="Why do you want to join our company?",
        field_name="question_456",
        field_type="textarea",
        required=True,
        options=[],
        profile=profile,
        question_bank=[
            {
                "category": "motivation",
                "question_pattern": "why do you want to join",
                "approved_answer": "I admire {company}'s engineering culture and would love to contribute as {role}.",
                "enabled": True,
            }
        ],
        company_name="Databricks",
        job_title="Software Engineer",
    )
    assert "Databricks" in why["value"]
    assert "Software Engineer" in why["value"]
    assert why["needs_manual_review"] is False


def test_job_scoring_and_work_mode() -> None:
    assert detect_work_mode("Backend Engineer (Remote)", "Anywhere", "") == "remote"
    assert detect_work_mode("Frontend Engineer", "Bengaluru - Hybrid", "") == "hybrid"
    assert extract_experience_years("Requires 3+ years of Python experience") == 3.0

    score, matched, reasons = score_job_for_profile(
        title="Senior Python & React Engineer",
        location="Bengaluru, India",
        work_mode="hybrid",
        description_text="Looking for 4+ years of Python, React, TypeScript, SQL.",
        experience_required=4.0,
        profile={
            "skills": ["Python", "React", "TypeScript", "Docker"],
            "preferred_locations": ["Bengaluru"],
            "preferred_work_modes": ["hybrid", "remote"],
            "total_experience": "5 years",
        },
    )
    assert score > 70
    assert "Python" in matched and "React" in matched and "TypeScript" in matched
    assert len(reasons) >= 2


def test_validation_catches_missing_mandatory_and_bad_email() -> None:
    errs = validate_application_answers([
        {"label": "Email", "name": "email", "type": "email", "required": True, "value": "bad-email"},
        {"label": "Why join?", "name": "q1", "type": "textarea", "required": True, "value": ""},
        {"label": "Resume", "name": "resume", "type": "input_file", "required": True, "value": "", "file_attached": False},
    ])
    assert len(errs) == 3
