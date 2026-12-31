"""Greenhouse portal adapter for Zscaler."""
from __future__ import annotations

from ..base import GreenhouseCompanyAdapter


class ZscalerAdapter(GreenhouseCompanyAdapter):
    company_id = 'zscaler'
    company_name = 'Zscaler'
    board_slug = 'zscaler'
    requested_slug = 'zscaler'
    careers_url = 'https://job-boards.greenhouse.io/zscaler'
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
        'thank you for applying to zscaler',
        'thank you for your interest in zscaler',
    ]
    notes = 'Observed 15 custom question(s) on sample listing.'
