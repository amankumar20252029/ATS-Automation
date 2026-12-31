"""Greenhouse portal adapter for Databricks."""
from __future__ import annotations

from ..base import GreenhouseCompanyAdapter


class DatabricksAdapter(GreenhouseCompanyAdapter):
    company_id = 'databricks'
    company_name = 'Databricks'
    board_slug = 'databricks'
    requested_slug = 'databricks'
    careers_url = 'https://www.databricks.com/company/careers/open-positions'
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
        'thank you for applying to databricks',
        'thank you for your interest in databricks',
    ]
    notes = 'Observed 7 custom question(s) on sample listing. Careers site embeds Greenhouse via gh_jid; adapter normalizes application form URL to job-boards.greenhouse.io.'
