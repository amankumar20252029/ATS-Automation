"""Greenhouse portal adapter for Smartsheet."""
from __future__ import annotations

from ..base import GreenhouseCompanyAdapter


class SmartsheetAdapter(GreenhouseCompanyAdapter):
    company_id = 'smartsheet'
    company_name = 'Smartsheet'
    board_slug = 'smartsheet'
    requested_slug = 'smartsheet'
    careers_url = 'https://job-boards.greenhouse.io/smartsheet'
    expected_hosted_type = 'job-boards.greenhouse.io'
    custom_question_hints = {
        "salary": "expected_salary",
        "notice": "notice_period",
        "how did you hear": "referral_source"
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
        'thank you for applying to smartsheet',
        'thank you for your interest in smartsheet',
    ]
    notes = 'Observed 8 custom question(s) on sample listing.'
