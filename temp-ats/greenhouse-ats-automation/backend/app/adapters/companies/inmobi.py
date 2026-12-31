"""Greenhouse portal adapter for InMobi."""
from __future__ import annotations

from ..base import GreenhouseCompanyAdapter


class InmobiAdapter(GreenhouseCompanyAdapter):
    company_id = 'inmobi'
    company_name = 'InMobi'
    board_slug = 'inmobi'
    requested_slug = 'inmobi'
    careers_url = 'https://job-boards.greenhouse.io/inmobi'
    expected_hosted_type = 'job-boards.greenhouse.io'
    custom_question_hints = {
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
        'thank you for applying to inmobi',
        'thank you for your interest in inmobi',
    ]
    notes = 'Observed 5 custom question(s) on sample listing.'
