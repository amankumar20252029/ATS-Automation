"""Validation helpers for candidate contact details, URLs, and mandatory fields."""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse

from ..config import ALLOWED_RESUME_EXTENSIONS, MAX_RESUME_BYTES

EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$")
PHONE_RE = re.compile(r"^[+]?[\d\s().\-]{7,22}$")


def validate_email(value: Optional[str]) -> Optional[str]:
    if not value or not value.strip():
        return "Email is empty"
    if not EMAIL_RE.match(value.strip()):
        return f"Invalid email format: {value}"
    return None


def validate_phone(value: Optional[str]) -> Optional[str]:
    if not value or not value.strip():
        return "Phone number is empty"
    cleaned = value.strip()
    digits = re.sub(r"\D", "", cleaned)
    if not PHONE_RE.match(cleaned) or len(digits) < 7 or len(digits) > 15:
        return f"Invalid phone format: {value}"
    return None


def validate_url(value: Optional[str], field_label: str = "URL") -> Optional[str]:
    if not value or not value.strip():
        return None
    parsed = urlparse(value.strip())
    if parsed.scheme not in ("http", "https") or not parsed.netloc or "." not in parsed.netloc:
        return f"Invalid {field_label} format: {value}"
    return None


def validate_resume_upload(filename: str, size_bytes: int) -> Optional[str]:
    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_RESUME_EXTENSIONS:
        allowed = ", ".join(sorted(ALLOWED_RESUME_EXTENSIONS))
        return f"Unsupported resume format '{ext}'. Allowed: {allowed}"
    if size_bytes <= 0:
        return "Uploaded resume file is empty"
    if size_bytes > MAX_RESUME_BYTES:
        return f"Resume exceeds maximum size of {MAX_RESUME_BYTES // (1024 * 1024)} MB"
    return None


def validate_profile_for_apply(profile: Dict[str, Any]) -> List[Dict[str, str]]:
    """Return list of validation errors for core candidate profile fields."""
    errors: List[Dict[str, str]] = []
    if not (profile.get("full_name") or "").strip():
        errors.append({"field": "full_name", "message": "Full name is required before applying."})
    email_err = validate_email(profile.get("email"))
    if email_err:
        errors.append({"field": "email", "message": email_err})
    if profile.get("phone"):
        phone_err = validate_phone(profile.get("phone"))
        if phone_err:
            errors.append({"field": "phone", "message": phone_err})
    for key, label in [
        ("linkedin_url", "LinkedIn URL"),
        ("github_url", "GitHub URL"),
        ("portfolio_url", "Portfolio URL"),
    ]:
        url_err = validate_url(profile.get(key), label)
        if url_err:
            errors.append({"field": key, "message": url_err})
    return errors


def validate_application_answers(
    fields: List[Dict[str, Any]],
) -> List[Dict[str, str]]:
    """Validate mandatory presence and format of populated form fields."""
    errors: List[Dict[str, str]] = []
    for f in fields:
        label = str(f.get("label") or f.get("name") or "Field")
        name_lower = str(f.get("name") or "").lower()
        label_lower = label.lower()
        required = bool(f.get("required"))
        val = str(f.get("value") if f.get("value") is not None else "").strip()
        ftype = str(f.get("type") or "").lower()

        if ftype in ("file", "input_file"):
            if required and not f.get("file_attached") and not val:
                errors.append({"field": label, "message": f"Mandatory file upload missing: {label}"})
            continue

        if required and not val:
            errors.append({"field": label, "message": f"Mandatory field is unanswered: {label}"})
            continue

        if val:
            if "email" in name_lower or (ftype == "email"):
                err = validate_email(val)
                if err:
                    errors.append({"field": label, "message": err})
            elif "phone" in name_lower or ftype == "tel":
                err = validate_phone(val)
                if err:
                    errors.append({"field": label, "message": err})
            elif any(tok in name_lower or tok in label_lower for tok in ("linkedin", "github", "portfolio", "website")) and ftype in ("text", "url", "input_text"):
                if "n/a" not in val.lower() and "none" not in val.lower():
                    err = validate_url(val, label)
                    if err:
                        errors.append({"field": label, "message": err})
    return errors
