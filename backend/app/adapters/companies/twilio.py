"""Greenhouse portal adapter for Twilio."""
from __future__ import annotations

from ..base import GreenhouseCompanyAdapter


class TwilioAdapter(GreenhouseCompanyAdapter):
    company_id = 'twilio'
    company_name = 'Twilio'
    board_slug = 'twilio'
    requested_slug = 'twilio'
    careers_url = 'https://job-boards.greenhouse.io/twilio'
    expected_hosted_type = 'job-boards.greenhouse.io'
    custom_question_hints = {
        "linkedin": "linkedin_url",
        "sponsorship": "requires_sponsorship",
        "work authorization": "work_authorization",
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
        'thank you for applying to twilio',
        'thank you for your interest in twilio',
    ]
    notes = 'Observed 8 custom question(s) on sample listing.'
