"""Greenhouse portal adapter for Truecaller."""
from __future__ import annotations

from ..base import GreenhouseCompanyAdapter


class TruecallerAdapter(GreenhouseCompanyAdapter):
    company_id = 'truecaller'
    company_name = 'Truecaller'
    board_slug = 'truecaller'
    requested_slug = 'truecaller'
    careers_url = 'https://job-boards.greenhouse.io/truecaller'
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
        'thank you for applying to truecaller',
        'thank you for your interest in truecaller',
    ]
    notes = 'Observed 3 custom question(s) on sample listing.'
