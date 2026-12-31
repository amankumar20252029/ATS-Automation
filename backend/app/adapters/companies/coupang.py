"""Greenhouse portal adapter for Coupang."""
from __future__ import annotations

from ..base import GreenhouseCompanyAdapter


class CoupangAdapter(GreenhouseCompanyAdapter):
    company_id = 'coupang'
    company_name = 'Coupang'
    board_slug = 'coupang'
    requested_slug = 'coupang'
    careers_url = 'https://job-boards.greenhouse.io/coupang'
    expected_hosted_type = 'embedded_gh_jid'
    custom_question_hints = {
        "linkedin": "linkedin_url"
}
    selector_overrides = {
        "apply_button": [
                "a[href*=\"#app\"]",
                "a[href*=\"greenhouse.io\"]",
                "button:has-text(\"Apply Now\")",
                "a:has-text(\"Apply for this job\")"
        ],
        "custom_question_container": [
                "[data-testid='application-question']",
                ".application--questions .field",
                ".field"
        ]
}
    extra_confirmation_patterns = [
        'thank you for applying to coupang',
        'thank you for your interest in coupang',
    ]
    notes = 'Observed 20 custom question(s) on sample listing. Careers site embeds Greenhouse via gh_jid; adapter normalizes application form URL to job-boards.greenhouse.io.'
