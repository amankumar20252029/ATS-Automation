"""Greenhouse portal adapter for Groww."""
from __future__ import annotations

from ..base import GreenhouseCompanyAdapter


class GrowwAdapter(GreenhouseCompanyAdapter):
    company_id = 'groww'
    company_name = 'Groww'
    board_slug = 'groww'
    requested_slug = 'groww'
    careers_url = 'https://job-boards.greenhouse.io/groww'
    expected_hosted_type = 'custom_domain'
    custom_question_hints = {
        "linkedin": "linkedin_url",
        "notice": "notice_period"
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
        'thank you for applying to groww',
        'thank you for your interest in groww',
    ]
    notes = 'Observed 5 custom question(s) on sample listing. Job URL points to custom domain; adapter normalizes application form URL to job-boards.greenhouse.io fallback.'
