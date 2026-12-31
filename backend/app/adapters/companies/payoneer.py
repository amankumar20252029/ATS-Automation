"""Greenhouse portal adapter for Payoneer."""
from __future__ import annotations

from ..base import GreenhouseCompanyAdapter


class PayoneerAdapter(GreenhouseCompanyAdapter):
    company_id = 'payoneer'
    company_name = 'Payoneer'
    board_slug = 'payoneer'
    requested_slug = 'payoneer'
    careers_url = 'https://careers.payoneer.com/'
    expected_hosted_type = 'embedded_gh_jid'
    custom_question_hints = {
        "linkedin": "linkedin_url",
        "website": "portfolio_url",
        "salary": "expected_salary"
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
        'thank you for applying to payoneer',
        'thank you for your interest in payoneer',
    ]
    notes = 'Observed 6 custom question(s) on sample listing. Careers site embeds Greenhouse via gh_jid; adapter normalizes application form URL to job-boards.greenhouse.io.'
