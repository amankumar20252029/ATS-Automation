"""Greenhouse portal adapter for Pure Storage."""
from __future__ import annotations

from ..base import GreenhouseCompanyAdapter


class PureStorageAdapter(GreenhouseCompanyAdapter):
    company_id = 'purestorage'
    company_name = 'Pure Storage'
    board_slug = 'purestorage'
    requested_slug = 'purestorage'
    careers_url = 'https://job-boards.greenhouse.io/purestorage'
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
        'thank you for applying to pure storage',
        'thank you for your interest in pure storage',
    ]
    notes = 'Observed 3 custom question(s) on sample listing.'
