"""Greenhouse portal adapter for Cloudflare."""
from __future__ import annotations

from ..base import GreenhouseCompanyAdapter


class CloudflareAdapter(GreenhouseCompanyAdapter):
    company_id = 'cloudflare'
    company_name = 'Cloudflare'
    board_slug = 'cloudflare'
    requested_slug = 'cloudflare'
    careers_url = 'https://www.cloudflare.com/careers/#open-roles'
    expected_hosted_type = 'boards.greenhouse.io'
    custom_question_hints = {
        "linkedin": "linkedin_url",
        "website": "portfolio_url",
        "sponsorship": "requires_sponsorship",
        "how did you hear": "referral_source"
}
    selector_overrides = {
        "first_name": [
                "#first_name",
                "input[name=\"job_application[first_name]\"]"
        ],
        "last_name": [
                "#last_name",
                "input[name=\"job_application[last_name]\"]"
        ],
        "submit_button": [
                "#submit_app",
                "input[type=\"submit\"][value=\"Submit Application\"]",
                "button[type=\"submit\"]"
        ]
}
    extra_confirmation_patterns = [
        'thank you for applying to cloudflare',
        'thank you for your interest in cloudflare',
    ]
    notes = 'Observed 8 custom question(s) on sample listing. Uses legacy boards.greenhouse.io job URLs redirecting to job-boards.greenhouse.io.'
