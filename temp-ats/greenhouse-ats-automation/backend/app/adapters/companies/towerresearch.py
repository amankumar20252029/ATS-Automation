"""Greenhouse portal adapter for Tower Research Capital."""
from __future__ import annotations

from ..base import GreenhouseCompanyAdapter


class TowerResearchCapitalAdapter(GreenhouseCompanyAdapter):
    company_id = 'towerresearch'
    company_name = 'Tower Research Capital'
    board_slug = 'towerresearchcapital'
    requested_slug = 'towerresearch'
    careers_url = 'https://tower-research.com/open-positions/'
    expected_hosted_type = 'embedded_gh_jid'
    custom_question_hints = {
        "linkedin": "linkedin_url",
        "website": "portfolio_url",
        "how did you hear": "referral_source"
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
        'thank you for applying to tower research capital',
        'thank you for your interest in tower research capital',
    ]
    notes = "Target slug 'towerresearch' returned 404; verified live board slug is 'towerresearchcapital'. Observed 10 custom question(s) on sample listing. Careers site embeds Greenhouse via gh_jid; adapter normalizes application form URL to job-boards.greenhouse.io."
