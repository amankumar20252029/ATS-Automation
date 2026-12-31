"""Greenhouse portal adapter for Commvault."""
from __future__ import annotations

from ..base import GreenhouseCompanyAdapter


class CommvaultAdapter(GreenhouseCompanyAdapter):
    company_id = 'commvault'
    company_name = 'Commvault'
    board_slug = 'commvault'
    requested_slug = 'commvault'
    careers_url = 'https://job-boards.greenhouse.io/commvault'
    expected_hosted_type = 'job-boards.greenhouse.io'
    custom_question_hints = {
        "work authorization": "work_authorization",
        "non-compete": "legal_agreement_manual"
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
        'thank you for applying to commvault',
        'thank you for your interest in commvault',
    ]
    notes = 'Observed 19 custom question(s) on sample listing.'
