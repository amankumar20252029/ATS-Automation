"""Greenhouse portal adapter for Okta."""
from __future__ import annotations

from ..base import GreenhouseCompanyAdapter


class OktaAdapter(GreenhouseCompanyAdapter):
    company_id = 'okta'
    company_name = 'Okta'
    board_slug = 'okta'
    requested_slug = 'okta'
    careers_url = 'https://www.okta.com/company/careers/job-listing/'
    expected_hosted_type = 'embedded_gh_jid'
    custom_question_hints = {
        "linkedin": "linkedin_url",
        "website": "portfolio_url",
        "sponsorship": "requires_sponsorship",
        "work authorization": "work_authorization"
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
        'thank you for applying to okta',
        'thank you for your interest in okta',
    ]
    notes = 'Observed 11 custom question(s) on sample listing. Careers site embeds Greenhouse via gh_jid; adapter normalizes application form URL to job-boards.greenhouse.io.'
