"""Greenhouse portal adapter for Anaplan."""
from __future__ import annotations

from ..base import GreenhouseCompanyAdapter


class AnaplanAdapter(GreenhouseCompanyAdapter):
    company_id = 'anaplan'
    company_name = 'Anaplan'
    board_slug = 'anaplan'
    requested_slug = 'anaplan'
    careers_url = 'https://job-boards.greenhouse.io/anaplan'
    expected_hosted_type = 'job-boards.greenhouse.io'
    custom_question_hints = {
        "linkedin": "linkedin_url",
        "sponsorship": "requires_sponsorship",
        "work authorization": "work_authorization",
        "how did you hear": "referral_source",
        "legal first name": "first_name",
        "legal last name": "last_name"
}
    selector_overrides = {
        "custom_question_container": [
                ".application--questions .field",
                ".text-input-wrapper",
                ".select",
                ".field"
        ],
        "submit_button": [
                "button[type=\"submit\"]:has-text(\"Submit application\")",
                "button[type=\"submit\"]"
        ]
}
    extra_confirmation_patterns = [
        'thank you for applying to anaplan',
        'thank you for your interest in anaplan',
    ]
    notes = 'Observed 13 custom question(s) on sample listing.'
