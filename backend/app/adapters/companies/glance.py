"""Greenhouse portal adapter for Glance."""
from __future__ import annotations

from ..base import GreenhouseCompanyAdapter


class GlanceAdapter(GreenhouseCompanyAdapter):
    company_id = 'glance'
    company_name = 'Glance'
    board_slug = 'glance'
    requested_slug = 'glance'
    careers_url = 'https://job-boards.greenhouse.io/glance'
    expected_hosted_type = 'job-boards.greenhouse.io'
    custom_question_hints = {
        "linkedin": "linkedin_url",
        "salary": "expected_salary",
        "notice": "notice_period"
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
        'thank you for applying to glance',
        'thank you for your interest in glance',
    ]
    notes = 'Observed 5 custom question(s) on sample listing.'
