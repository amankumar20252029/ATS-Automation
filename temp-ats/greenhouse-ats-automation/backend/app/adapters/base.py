"""Common adapter interface for all Greenhouse company career portals."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from ..services.ats_detector import detect_ats_variant, detect_verification_signals


DEFAULT_FIELD_SELECTORS: Dict[str, List[str]] = {
    "first_name": [
        "#first_name",
        'input[name="job_application[first_name]"]',
        'input[name="first_name"]',
        'input[autocomplete="given-name"]',
        'input[aria-label*="First Name" i]',
    ],
    "last_name": [
        "#last_name",
        'input[name="job_application[last_name]"]',
        'input[name="last_name"]',
        'input[autocomplete="family-name"]',
        'input[aria-label*="Last Name" i]',
    ],
    "full_name": [
        'input[name="full_name"]',
        'input[aria-label*="Full Name" i]',
    ],
    "email": [
        "#email",
        'input[name="job_application[email]"]',
        'input[name="email"]',
        'input[type="email"]',
        'input[aria-label*="Email" i]',
    ],
    "phone": [
        "#phone",
        'input[name="job_application[phone]"]',
        'input[name="phone"]',
        'input[type="tel"]',
        'input[aria-label*="Phone" i]',
    ],
    "location": [
        "#candidate-location",
        "#job_application_location",
        'input[name="job_application[location]"]',
        'input[aria-label*="Location" i]',
    ],
    "resume_file": [
        '#resume',
        'input#resume[type="file"]',
        'input[data-field="resume"][type="file"]',
        'input[name="job_application[resume]"]',
        'input[type="file"][accept*="pdf" i]',
        'input[type="file"]',
    ],
    "cover_letter_file": [
        '#cover_letter',
        'input#cover_letter[type="file"]',
        'input[name="job_application[cover_letter]"]',
    ],
    "apply_button": [
        'a:has-text("Apply for this job")',
        'button:has-text("Apply for this job")',
        'a:has-text("Apply Now")',
        'button:has-text("Apply Now")',
        'a:has-text("Apply")',
        'button:has-text("Apply")',
        "#apply_button",
    ],
    "submit_button": [
        'button[type="submit"]:has-text("Submit application")',
        'button[type="submit"]:has-text("Submit Application")',
        'input[type="submit"][value*="Submit" i]',
        '#submit_app',
        'button[type="submit"]',
    ],
    "cookie_dismiss": [
        'button:has-text("Accept All")',
        'button:has-text("Accept all")',
        'button:has-text("Accept")',
        'button:has-text("Got it")',
        'button:has-text("Close")',
    ],
    "custom_question_container": [
        ".field",
        ".application--questions .field",
        ".text-input-wrapper",
        ".select",
        ".checkbox",
        "[data-qa='application-question']",
    ],
}

DEFAULT_CONFIRMATION_SELECTORS: List[str] = [
    "#application_confirmation",
    ".application-confirmation",
    '[data-testid="application-confirmation"]',
    'h1:has-text("Thank you")',
    'h2:has-text("Thank you")',
    'p:has-text("Your application has been received")',
    'p:has-text("application has been submitted")',
]

DEFAULT_CONFIRMATION_PATTERNS: List[str] = [
    "thank you for applying",
    "your application has been received",
    "application has been submitted",
    "we have received your application",
    "thanks for your interest",
    "successfully submitted",
    "application received",
]


@dataclass
class ResumeUploadConfig:
    accepted_extensions: List[str] = field(default_factory=lambda: [".pdf", ".doc", ".docx"])
    prefer_direct_file_input: bool = True
    attach_button_selectors: List[str] = field(
        default_factory=lambda: [
            'button:has-text("Attach")',
            'button[data-source="attach"]',
            'label[for="resume"]',
            'button:has-text("Upload")',
        ]
    )


class GreenhouseCompanyAdapter:
    """Base adapter implemented by each of the 30 target Greenhouse companies."""

    company_id: str = ""
    company_name: str = ""
    board_slug: str = ""
    requested_slug: Optional[str] = None
    careers_url: str = ""
    expected_hosted_type: str = "job-boards.greenhouse.io"
    custom_question_hints: Dict[str, str] = {}
    selector_overrides: Dict[str, List[str]] = {}
    extra_confirmation_patterns: List[str] = []
    notes: str = ""

    def __init__(self) -> None:
        if not self.company_id:
            self.company_id = self.board_slug
        if not self.careers_url:
            self.careers_url = f"https://job-boards.greenhouse.io/{self.board_slug}"

    @property
    def api_board_url(self) -> str:
        return f"https://boards-api.greenhouse.io/v1/boards/{self.board_slug}"

    @property
    def api_jobs_url(self) -> str:
        return f"https://boards-api.greenhouse.io/v1/boards/{self.board_slug}/jobs"

    @property
    def job_listing_url(self) -> str:
        if self.expected_hosted_type == "boards.greenhouse.io":
            return f"https://boards.greenhouse.io/{self.board_slug}"
        return f"https://job-boards.greenhouse.io/{self.board_slug}"

    @property
    def field_selectors(self) -> Dict[str, List[str]]:
        merged = {k: list(v) for k, v in DEFAULT_FIELD_SELECTORS.items()}
        for key, overrides in (self.selector_overrides or {}).items():
            existing = merged.get(key, [])
            merged[key] = list(overrides) + [s for s in existing if s not in overrides]
        return merged

    @property
    def resume_upload_config(self) -> ResumeUploadConfig:
        return ResumeUploadConfig()

    @property
    def confirmation_selectors(self) -> List[str]:
        return list(DEFAULT_CONFIRMATION_SELECTORS)

    @property
    def confirmation_patterns(self) -> List[str]:
        return list(DEFAULT_CONFIRMATION_PATTERNS) + [
            p.lower() for p in (self.extra_confirmation_patterns or [])
        ]

    def job_detail_url(self, job_id: str, absolute_url: Optional[str] = None) -> str:
        if absolute_url and absolute_url.startswith("http"):
            return absolute_url
        return f"https://job-boards.greenhouse.io/{self.board_slug}/jobs/{job_id}"

    def application_form_url(self, job_id: str, absolute_url: Optional[str] = None) -> str:
        """Prefer the canonical hosted Greenhouse application URL when embedded forms fail or require framing."""
        if self.expected_hosted_type in ("embedded_gh_jid", "custom_domain"):
            return f"https://job-boards.greenhouse.io/{self.board_slug}/jobs/{job_id}#app"
        if absolute_url and ("job-boards.greenhouse.io" in absolute_url or "boards.greenhouse.io" in absolute_url):
            base = absolute_url.split("#")[0]
            return f"{base}#app"
        return f"https://job-boards.greenhouse.io/{self.board_slug}/jobs/{job_id}#app"

    def job_questions_api_url(self, job_id: str) -> str:
        return f"https://boards-api.greenhouse.io/v1/boards/{self.board_slug}/jobs/{job_id}?questions=true"

    def detect_variant(self, url: str, html: str = "") -> str:
        return detect_ats_variant(url, html)

    def detect_verification(self, html: str) -> List[str]:
        return detect_verification_signals(html)

    def is_submission_confirmed(self, url: str, body_text: str) -> Optional[str]:
        lower_text = (body_text or "").lower()
        lower_url = (url or "").lower()
        if "/confirmation" in lower_url or "application_submitted=true" in lower_url:
            return f"Confirmation URL detected: {url}"
        for pat in self.confirmation_patterns:
            if pat in lower_text:
                return f"Confirmation message matched: '{pat}'"
        return None

    def handle_custom_question(self, label: str, options: Optional[List[str]] = None) -> Optional[Dict[str, Any]]:
        """Company-specific hook returning optional guidance or mapping hint for a question."""
        lower = (label or "").lower()
        for hint_key, hint_category in (self.custom_question_hints or {}).items():
            if hint_key.lower() in lower:
                return {"hint_category": hint_category, "company_id": self.company_id}
        return None

    def handle_error(self, exc: Exception, context: str = "") -> Dict[str, Any]:
        msg = str(exc)
        lower = msg.lower()
        if any(tok in lower for tok in ("timeout", "net::err", "connection", "502", "503", "504", "429")):
            category = "network_transient"
            retryable = True
        elif any(tok in lower for tok in ("captcha", "security code", "turnstile", "verification")):
            category = "verification_blocked"
            retryable = False
        elif "login" in lower or "sign in" in lower:
            category = "login_required"
            retryable = False
        elif "executable doesn't exist" in lower or "playwright" in lower:
            category = "playwright_setup_required"
            retryable = False
        else:
            category = "automation_error"
            retryable = True
        return {
            "company_id": self.company_id,
            "board_slug": self.board_slug,
            "context": context,
            "category": category,
            "retryable": retryable,
            "message": msg,
        }

    def to_metadata(self) -> Dict[str, Any]:
        return {
            "id": self.company_id,
            "name": self.company_name,
            "board_slug": self.board_slug,
            "requested_slug": self.requested_slug or self.board_slug,
            "careers_url": self.careers_url,
            "job_listing_url": self.job_listing_url,
            "api_board_url": self.api_board_url,
            "api_jobs_url": self.api_jobs_url,
            "expected_hosted_type": self.expected_hosted_type,
            "notes": self.notes,
            "selector_override_keys": sorted(self.selector_overrides.keys()),
            "custom_question_hint_keys": sorted(self.custom_question_hints.keys()),
        }
