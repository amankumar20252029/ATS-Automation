"""Greenhouse portal adapter for New Relic."""
from __future__ import annotations

from ..base import GreenhouseCompanyAdapter


class NewRelicAdapter(GreenhouseCompanyAdapter):
    company_id = 'newrelic'
    company_name = 'New Relic'
    board_slug = 'newrelic'
    requested_slug = 'newrelic'
    careers_url = 'https://job-boards.greenhouse.io/newrelic'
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
        'thank you for applying to new relic',
        'thank you for your interest in new relic',
    ]
    notes = 'Observed 9 custom question(s) on sample listing.'
