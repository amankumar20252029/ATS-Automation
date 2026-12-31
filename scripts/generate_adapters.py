#!/usr/bin/env python3
"""Generate 30 individual Greenhouse company adapter files grounded in portal_audit.json."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Dict

ROOT = Path(__file__).resolve().parent.parent
AUDIT_PATH = ROOT / "backend" / "data" / "portal_audit.json"
OUT_DIR = ROOT / "backend" / "app" / "adapters" / "companies"

COMPANY_IDS: Dict[str, str] = {
    "anaplan": "anaplan",
    "cloudflare": "cloudflare",
    "commvault": "commvault",
    "coupang": "coupang",
    "databricks": "databricks",
    "druva": "druva",
    "fivetran": "fivetran",
    "gitlab": "gitlab",
    "glance": "glance",
    "groww": "groww",
    "hackerrank": "hackerrank",
    "highradius": "highradius",
    "inmobi": "inmobi",
    "mongodb": "mongodb",
    "netskope": "netskope",
    "newrelic": "newrelic",
    "okta": "okta",
    "payoneer": "payoneer",
    "pubmatic": "pubmatic",
    "purestorage": "purestorage",
    "razorpaysoftwareprivatelimited": "razorpay",
    "rubrik": "rubrik",
    "sigmoid": "sigmoid",
    "smartsheet": "smartsheet",
    "stripe": "stripe",
    "towerresearchcapital": "towerresearch",
    "truecaller": "truecaller",
    "twilio": "twilio",
    "zenoti": "zenoti",
    "zscaler": "zscaler",
}

REQUESTED_SLUGS: Dict[str, str] = {
    "razorpay": "razorpay",
    "towerresearch": "towerresearch",
}


def build_hints(questions: list[str]) -> Dict[str, str]:
    hints: Dict[str, str] = {}
    joined = " || ".join(questions).lower()
    if "linkedin" in joined:
        hints["linkedin"] = "linkedin_url"
    if "github" in joined:
        hints["github"] = "github_url"
    if "website" in joined or "portfolio" in joined:
        hints["website"] = "portfolio_url"
    if "sponsorship" in joined:
        hints["sponsorship"] = "requires_sponsorship"
    if "authorized to work" in joined or "eligible to work" in joined or "legally authorized" in joined:
        hints["work authorization"] = "work_authorization"
    if "relocat" in joined:
        hints["relocate"] = "willing_to_relocate"
    if "salary" in joined or "compensation" in joined or "ctc" in joined:
        hints["salary"] = "expected_salary"
    if "notice" in joined:
        hints["notice"] = "notice_period"
    if "how did you hear" in joined:
        hints["how did you hear"] = "referral_source"
    if "legal first name" in joined:
        hints["legal first name"] = "first_name"
    if "legal last name" in joined:
        hints["legal last name"] = "last_name"
    if "pronoun" in joined:
        hints["pronoun"] = "demographic_manual"
    if "non-compete" in joined:
        hints["non-compete"] = "legal_agreement_manual"
    return hints


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    audit = json.loads(AUDIT_PATH.read_text(encoding="utf-8"))
    portals = audit["portals"]

    init_lines = ['"""30 independent Greenhouse company adapter modules."""\n']

    for p in portals:
        slug = p["slug"]
        company_id = COMPANY_IDS[slug]
        name = p["name"]
        hosted_type = p.get("hosted_type", "job-boards.greenhouse.io")
        careers_url = p.get("board_html_final_url") or f"https://job-boards.greenhouse.io/{slug}"
        requested_slug = REQUESTED_SLUGS.get(company_id, slug)
        hints = build_hints(p.get("sample_custom_questions") or [])
        class_name = "".join(ch for ch in name.title() if ch.isalnum()) + "Adapter"
        notes_parts = []
        if requested_slug != slug:
            notes_parts.append(f"Target slug '{requested_slug}' returned 404; verified live board slug is '{slug}'.")
        if p.get("custom_question_count"):
            notes_parts.append(f"Observed {p['custom_question_count']} custom question(s) on sample listing.")
        if hosted_type == "embedded_gh_jid":
            notes_parts.append("Careers site embeds Greenhouse via gh_jid; adapter normalizes application form URL to job-boards.greenhouse.io.")
        elif hosted_type == "custom_domain":
            notes_parts.append("Job URL points to custom domain; adapter normalizes application form URL to job-boards.greenhouse.io fallback.")
        elif hosted_type == "boards.greenhouse.io":
            notes_parts.append("Uses legacy boards.greenhouse.io job URLs redirecting to job-boards.greenhouse.io.")
        note_str = " ".join(notes_parts)

        # Tailored selector overrides for embedded/SPA vs classic boards
        if hosted_type in ("embedded_gh_jid", "custom_domain"):
            selector_overrides = {
                "apply_button": [
                    'a[href*="#app"]',
                    'a[href*="greenhouse.io"]',
                    'button:has-text("Apply Now")',
                    'a:has-text("Apply for this job")',
                ],
                "custom_question_container": [
                    "[data-testid='application-question']",
                    ".application--questions .field",
                    ".field",
                ],
            }
        elif hosted_type == "boards.greenhouse.io":
            selector_overrides = {
                "first_name": ["#first_name", 'input[name="job_application[first_name]"]'],
                "last_name": ["#last_name", 'input[name="job_application[last_name]"]'],
                "submit_button": ['#submit_app', 'input[type="submit"][value="Submit Application"]', 'button[type="submit"]'],
            }
        else:
            selector_overrides = {
                "custom_question_container": [
                    ".application--questions .field",
                    ".text-input-wrapper",
                    ".select",
                    ".field",
                ],
                "submit_button": [
                    'button[type="submit"]:has-text("Submit application")',
                    'button[type="submit"]',
                ],
            }

        code = f'''"""Greenhouse portal adapter for {name}."""
from __future__ import annotations

from ..base import GreenhouseCompanyAdapter


class {class_name}(GreenhouseCompanyAdapter):
    company_id = {company_id!r}
    company_name = {name!r}
    board_slug = {slug!r}
    requested_slug = {requested_slug!r}
    careers_url = {careers_url!r}
    expected_hosted_type = {hosted_type!r}
    custom_question_hints = {json.dumps(hints, indent=8)}
    selector_overrides = {json.dumps(selector_overrides, indent=8)}
    extra_confirmation_patterns = [
        {f"thank you for applying to {name.lower()}"!r},
        {f"thank you for your interest in {name.lower()}"!r},
    ]
    notes = {note_str!r}
'''
        (OUT_DIR / f"{company_id}.py").write_text(code, encoding="utf-8")
        init_lines.append(f"from .{company_id} import {class_name}")

    (OUT_DIR / "__init__.py").write_text("\n".join(init_lines) + "\n", encoding="utf-8")
    print(f"Generated {len(portals)} adapter modules in {OUT_DIR}")


if __name__ == "__main__":
    main()
