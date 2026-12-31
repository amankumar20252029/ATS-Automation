"""Greenhouse portal adapter for Sigmoid."""
from __future__ import annotations

from ..base import GreenhouseCompanyAdapter


class SigmoidAdapter(GreenhouseCompanyAdapter):
    company_id = 'sigmoid'
    company_name = 'Sigmoid'
    board_slug = 'sigmoid'
    requested_slug = 'sigmoid'
    careers_url = 'https://job-boards.greenhouse.io/sigmoid'
    expected_hosted_type = 'job-boards.greenhouse.io'
    custom_question_hints = {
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
        'thank you for applying to sigmoid',
        'thank you for your interest in sigmoid',
    ]
    notes = 'Observed 14 custom question(s) on sample listing.'
