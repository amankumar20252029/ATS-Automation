"""Greenhouse portal adapter for Stripe."""
from __future__ import annotations

from ..base import GreenhouseCompanyAdapter


class StripeAdapter(GreenhouseCompanyAdapter):
    company_id = 'stripe'
    company_name = 'Stripe'
    board_slug = 'stripe'
    requested_slug = 'stripe'
    careers_url = 'https://stripe.com/careers/search'
    expected_hosted_type = 'embedded_gh_jid'
    custom_question_hints = {
        "work authorization": "work_authorization"
}
    selector_overrides = {
        "apply_button": [
                "a[href*=\"#app\"]",
                "a[href*=\"greenhouse.io\"]",
                "button:has-text(\"Apply Now\")",
                "a:has-text(\"Apply for this job\")"
        ],
        "custom_question_container": [
                "[data-testid='application-question']",
                ".application--questions .field",
                ".field"
        ]
}
    extra_confirmation_patterns = [
        'thank you for applying to stripe',
        'thank you for your interest in stripe',
    ]
    notes = 'Observed 9 custom question(s) on sample listing. Careers site embeds Greenhouse via gh_jid; adapter normalizes application form URL to job-boards.greenhouse.io.'
