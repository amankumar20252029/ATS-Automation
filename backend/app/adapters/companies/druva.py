"""Greenhouse portal adapter for Druva."""
from __future__ import annotations

from ..base import GreenhouseCompanyAdapter


class DruvaAdapter(GreenhouseCompanyAdapter):
    company_id = 'druva'
    company_name = 'Druva'
    board_slug = 'druva'
    requested_slug = 'druva'
    careers_url = 'https://www.druva.com/why-druva/explore/careers/jobs'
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
        'thank you for applying to druva',
        'thank you for your interest in druva',
    ]
    notes = 'Observed 2 custom question(s) on sample listing. Careers site embeds Greenhouse via gh_jid; adapter normalizes application form URL to job-boards.greenhouse.io.'
