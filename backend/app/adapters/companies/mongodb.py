"""Greenhouse portal adapter for MongoDB."""
from __future__ import annotations

from ..base import GreenhouseCompanyAdapter


class MongodbAdapter(GreenhouseCompanyAdapter):
    company_id = 'mongodb'
    company_name = 'MongoDB'
    board_slug = 'mongodb'
    requested_slug = 'mongodb'
    careers_url = 'https://job-boards.greenhouse.io/mongodb'
    expected_hosted_type = 'embedded_gh_jid'
    custom_question_hints = {
        "pronoun": "demographic_manual"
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
        'thank you for applying to mongodb',
        'thank you for your interest in mongodb',
    ]
    notes = 'Observed 16 custom question(s) on sample listing. Careers site embeds Greenhouse via gh_jid; adapter normalizes application form URL to job-boards.greenhouse.io.'
