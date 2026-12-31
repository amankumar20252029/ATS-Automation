"""Company-independent Greenhouse ATS variant detection & portal classification."""
from __future__ import annotations

import re
from typing import Any, Dict, List
from urllib.parse import urlparse


CAPTCHA_SIGNATURES: List[tuple[str, str]] = [
    ("g-recaptcha", "reCAPTCHA"),
    ("recaptcha/api", "reCAPTCHA"),
    ("google.com/recaptcha", "reCAPTCHA"),
    ("hcaptcha", "hCaptcha"),
    ("challenges.cloudflare.com", "Cloudflare Turnstile"),
    ("cf-turnstile", "Cloudflare Turnstile"),
    ("security_code", "Greenhouse Security Code (Email OTP)"),
    ("verification_code", "Greenhouse Security Code (Email OTP)"),
    ("enter the 8-character code", "Greenhouse Security Code (Email OTP)"),
    ("security code sent to your email", "Greenhouse Security Code (Email OTP)"),
    ("arkose", "Arkose/FunCaptcha"),
    ("funcaptcha", "Arkose/FunCaptcha"),
    ("datadome", "DataDome"),
    ("cf-browser-verification", "Cloudflare Challenge"),
    ("just a moment...", "Cloudflare Challenge"),
]

LOGIN_SIGNATURES: List[str] = [
    "create an account to apply",
    "sign in to apply",
    "log in to apply",
    "please log in to submit",
    "myworkdayjobs.com",
]


def detect_ats_variant(url: str, html: str = "") -> str:
    """Detect which Greenhouse delivery architecture a page uses."""
    lower_url = (url or "").lower()
    lower_html = (html or "").lower()
    host = urlparse(lower_url).netloc

    if "job-boards.greenhouse.io" in host:
        return "greenhouse_react_spa"
    if "boards.greenhouse.io" in host:
        return "greenhouse_classic_board"
    if "gh_jid=" in lower_url:
        return "embedded_gh_jid"
    if "grnhse_iframe" in lower_html or "job-boards.greenhouse.io/embed" in lower_html or "boards.greenhouse.io/embed" in lower_html:
        return "embedded_iframe"
    if "greenhouse" in lower_html and ("application-form" in lower_html or "application_form" in lower_html):
        return "custom_domain_greenhouse"
    return "unknown"


def detect_verification_signals(html: str) -> List[str]:
    """Identify CAPTCHA, anti-bot, or email OTP signals. Detection only — never bypass."""
    lower = (html or "").lower()
    found = set()
    for needle, label in CAPTCHA_SIGNATURES:
        if needle in lower:
            found.add(label)
    return sorted(found)


def detect_login_required(html: str) -> bool:
    lower = (html or "").lower()
    return any(sig in lower for sig in LOGIN_SIGNATURES)


def detect_form_capabilities(html: str) -> Dict[str, Any]:
    lower = (html or "").lower()
    has_form = bool(
        "<form" in lower
        or "application-form" in lower
        or "application_form" in lower
        or "first_name" in lower
    )
    has_file_upload = bool(
        'type="file"' in lower
        or "type='file'" in lower
        or ("resume" in lower and ("attach" in lower or "upload" in lower))
    )
    has_iframe = bool(
        re.search(r"<iframe[^>]+greenhouse", lower) or "grnhse_iframe" in lower
    )
    return {
        "has_form": has_form,
        "has_file_upload": has_file_upload,
        "has_greenhouse_iframe": has_iframe,
        "verification_signals": detect_verification_signals(html),
        "login_required": detect_login_required(html),
    }


def classify_portal(
    public_listings_accessible: bool,
    job_count: int,
    form_accessible_without_login: bool,
    requires_login: bool,
    verification_signals: List[str],
) -> str:
    if not public_listings_accessible:
        return "BOARD_NOT_ACCESSIBLE"
    if job_count == 0:
        return "BOARD_ACTIVE_ZERO_JOBS"
    if requires_login:
        return "LOGIN_REQUIRED"
    if verification_signals:
        return "ACCESSIBLE_WITH_VERIFICATION"
    if form_accessible_without_login:
        return "ACCESSIBLE_NO_LOGIN"
    return "LISTINGS_ONLY_FORM_UNVERIFIED"
