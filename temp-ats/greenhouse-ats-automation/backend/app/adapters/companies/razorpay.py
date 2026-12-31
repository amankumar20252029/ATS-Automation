"""Greenhouse portal adapter for Razorpay."""
from __future__ import annotations

from ..base import GreenhouseCompanyAdapter


class RazorpayAdapter(GreenhouseCompanyAdapter):
    company_id = 'razorpay'
    company_name = 'Razorpay'
    board_slug = 'razorpaysoftwareprivatelimited'
    requested_slug = 'razorpay'
    careers_url = 'https://job-boards.greenhouse.io/razorpaysoftwareprivatelimited'
    expected_hosted_type = 'job-boards.greenhouse.io'
    custom_question_hints = {
        "linkedin": "linkedin_url"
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
        'thank you for applying to razorpay',
        'thank you for your interest in razorpay',
    ]
    notes = "Target slug 'razorpay' returned 404; verified live board slug is 'razorpaysoftwareprivatelimited'. Observed 6 custom question(s) on sample listing."
