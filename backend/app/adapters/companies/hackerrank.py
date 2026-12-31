"""Greenhouse portal adapter for HackerRank."""
from __future__ import annotations

from ..base import GreenhouseCompanyAdapter


class HackerrankAdapter(GreenhouseCompanyAdapter):
    company_id = 'hackerrank'
    company_name = 'HackerRank'
    board_slug = 'hackerrank'
    requested_slug = 'hackerrank'
    careers_url = 'https://job-boards.greenhouse.io/hackerrank'
    expected_hosted_type = 'job-boards.greenhouse.io'
    custom_question_hints = {}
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
        'thank you for applying to hackerrank',
        'thank you for your interest in hackerrank',
    ]
    notes = 'Observed 12 custom question(s) on sample listing.'
