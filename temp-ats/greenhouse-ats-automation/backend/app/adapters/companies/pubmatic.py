"""Greenhouse portal adapter for PubMatic."""
from __future__ import annotations

from ..base import GreenhouseCompanyAdapter


class PubmaticAdapter(GreenhouseCompanyAdapter):
    company_id = 'pubmatic'
    company_name = 'PubMatic'
    board_slug = 'pubmatic'
    requested_slug = 'pubmatic'
    careers_url = 'https://job-boards.greenhouse.io/pubmatic'
    expected_hosted_type = 'embedded_gh_jid'
    custom_question_hints = {
        "linkedin": "linkedin_url",
        "website": "portfolio_url"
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
        'thank you for applying to pubmatic',
        'thank you for your interest in pubmatic',
    ]
    notes = 'Observed 2 custom question(s) on sample listing. Careers site embeds Greenhouse via gh_jid; adapter normalizes application form URL to job-boards.greenhouse.io.'
