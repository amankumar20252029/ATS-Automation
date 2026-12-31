"""Greenhouse portal adapter for Netskope."""
from __future__ import annotations

from ..base import GreenhouseCompanyAdapter


class NetskopeAdapter(GreenhouseCompanyAdapter):
    company_id = 'netskope'
    company_name = 'Netskope'
    board_slug = 'netskope'
    requested_slug = 'netskope'
    careers_url = 'https://www.netskope.com/company/careers/open-positions'
    expected_hosted_type = 'embedded_gh_jid'
    custom_question_hints = {
        "linkedin": "linkedin_url",
        "sponsorship": "requires_sponsorship",
        "work authorization": "work_authorization",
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
        'thank you for applying to netskope',
        'thank you for your interest in netskope',
    ]
    notes = 'Observed 6 custom question(s) on sample listing. Careers site embeds Greenhouse via gh_jid; adapter normalizes application form URL to job-boards.greenhouse.io.'
