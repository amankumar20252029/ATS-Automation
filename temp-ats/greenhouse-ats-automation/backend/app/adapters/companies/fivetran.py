"""Greenhouse portal adapter for Fivetran."""
from __future__ import annotations

from ..base import GreenhouseCompanyAdapter


class FivetranAdapter(GreenhouseCompanyAdapter):
    company_id = 'fivetran'
    company_name = 'Fivetran'
    board_slug = 'fivetran'
    requested_slug = 'fivetran'
    careers_url = 'https://www.fivetran.com/careers'
    expected_hosted_type = 'embedded_gh_jid'
    custom_question_hints = {}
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
        'thank you for applying to fivetran',
        'thank you for your interest in fivetran',
    ]
    notes = 'Observed 18 custom question(s) on sample listing. Careers site embeds Greenhouse via gh_jid; adapter normalizes application form URL to job-boards.greenhouse.io.'
