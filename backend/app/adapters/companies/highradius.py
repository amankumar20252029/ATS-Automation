"""Greenhouse portal adapter for HighRadius."""
from __future__ import annotations

from ..base import GreenhouseCompanyAdapter


class HighradiusAdapter(GreenhouseCompanyAdapter):
    company_id = 'highradius'
    company_name = 'HighRadius'
    board_slug = 'highradius'
    requested_slug = 'highradius'
    careers_url = 'https://www.highradius.com/about/careers-list/'
    expected_hosted_type = 'embedded_gh_jid'
    custom_question_hints = {
        "linkedin": "linkedin_url",
        "sponsorship": "requires_sponsorship"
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
        'thank you for applying to highradius',
        'thank you for your interest in highradius',
    ]
    notes = 'Observed 3 custom question(s) on sample listing. Careers site embeds Greenhouse via gh_jid; adapter normalizes application form URL to job-boards.greenhouse.io.'
