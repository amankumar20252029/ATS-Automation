"""Greenhouse portal adapter for GitLab."""
from __future__ import annotations

from ..base import GreenhouseCompanyAdapter


class GitlabAdapter(GreenhouseCompanyAdapter):
    company_id = 'gitlab'
    company_name = 'GitLab'
    board_slug = 'gitlab'
    requested_slug = 'gitlab'
    careers_url = 'https://job-boards.greenhouse.io/gitlab'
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
        'thank you for applying to gitlab',
        'thank you for your interest in gitlab',
    ]
    notes = 'Observed 10 custom question(s) on sample listing.'
