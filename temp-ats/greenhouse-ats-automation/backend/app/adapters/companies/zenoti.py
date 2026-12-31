"""Greenhouse portal adapter for Zenoti."""
from __future__ import annotations

from ..base import GreenhouseCompanyAdapter


class ZenotiAdapter(GreenhouseCompanyAdapter):
    company_id = 'zenoti'
    company_name = 'Zenoti'
    board_slug = 'zenoti'
    requested_slug = 'zenoti'
    careers_url = 'https://job-boards.greenhouse.io/zenoti'
    expected_hosted_type = 'job-boards.greenhouse.io'
    custom_question_hints = {
        "linkedin": "linkedin_url",
        "website": "portfolio_url"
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
        'thank you for applying to zenoti',
        'thank you for your interest in zenoti',
    ]
    notes = 'Observed 3 custom question(s) on sample listing.'
