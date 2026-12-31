"""Greenhouse portal adapter for Rubrik."""
from __future__ import annotations

from ..base import GreenhouseCompanyAdapter


class RubrikAdapter(GreenhouseCompanyAdapter):
    company_id = 'rubrik'
    company_name = 'Rubrik'
    board_slug = 'rubrik'
    requested_slug = 'rubrik'
    careers_url = 'https://job-boards.greenhouse.io/rubrik'
    expected_hosted_type = 'embedded_gh_jid'
    custom_question_hints = {
        "linkedin": "linkedin_url",
        "notice": "notice_period",
        "how did you hear": "referral_source"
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
        'thank you for applying to rubrik',
        'thank you for your interest in rubrik',
    ]
    notes = 'Observed 8 custom question(s) on sample listing. Careers site embeds Greenhouse via gh_jid; adapter normalizes application form URL to job-boards.greenhouse.io.'
