"""Truthful, profile-backed field and custom question matching engine.

Core rule: NEVER fabricate candidate information, work authorization, experience,
education, or employment history. Anything missing or low-confidence is flagged
for manual review.
"""
from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Tuple


def split_full_name(full_name: str) -> Tuple[str, str]:
    parts = [p for p in (full_name or "").strip().split() if p]
    if not parts:
        return "", ""
    if len(parts) == 1:
        return parts[0], ""
    return parts[0], " ".join(parts[1:])


def _normalize(text: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9\s]+", " ", (text or "").lower())).strip()


def _render_template(template: str, company_name: str, job_title: str, profile: Dict[str, Any]) -> str:
    return (
        template
        .replace("{company}", company_name or "your company")
        .replace("{role}", job_title or "this role")
        .replace("{full_name}", profile.get("full_name", ""))
        .replace("{current_company}", profile.get("current_company", ""))
        .replace("{total_experience}", profile.get("total_experience", ""))
        .replace("{expected_salary}", profile.get("expected_salary", ""))
        .replace("{notice_period}", profile.get("notice_period", ""))
        .replace("{location}", profile.get("current_location", ""))
    )


def _match_select_option(candidate_value: str, options: List[str]) -> Optional[str]:
    """Safely map a candidate answer to a dropdown option only when unambiguous."""
    if not candidate_value or not options:
        return None
    norm_val = _normalize(candidate_value)
    # Exact normalized match first
    for opt in options:
        if _normalize(opt) == norm_val:
            return opt
    # Unambiguous yes/no normalization
    yes_tokens = {"yes", "y", "true", "authorized", "willing"}
    no_tokens = {"no", "n", "false", "not authorized", "unwilling"}
    if norm_val in yes_tokens:
        for opt in options:
            if _normalize(opt) in ("yes", "y", "true"):
                return opt
        for opt in options:
            if _normalize(opt).startswith("yes "):
                return opt
    if norm_val in no_tokens:
        for opt in options:
            if _normalize(opt) in ("no", "n", "false"):
                return opt
        for opt in options:
            if _normalize(opt).startswith("no "):
                return opt
    # Substring match only if exactly one option matches cleanly
    matches = [opt for opt in options if norm_val in _normalize(opt) or _normalize(opt) in norm_val]
    if len(matches) == 1:
        return matches[0]
    return None


def _find_question_bank_match(
    label: str,
    question_bank: List[Dict[str, Any]],
) -> Optional[Dict[str, Any]]:
    norm_label = _normalize(label)
    best: Optional[Tuple[float, Dict[str, Any]]] = None
    for entry in question_bank:
        if not entry.get("enabled", True):
            continue
        pattern = _normalize(entry.get("question_pattern", ""))
        answer = (entry.get("approved_answer") or "").strip()
        if not pattern or not answer:
            continue
        if pattern in norm_label:
            score = 0.90 if len(pattern) >= 12 else 0.78
            if best is None or score > best[0]:
                best = (score, entry)
        else:
            pat_tokens = set(pattern.split())
            lbl_tokens = set(norm_label.split())
            if pat_tokens and lbl_tokens:
                overlap = len(pat_tokens & lbl_tokens) / max(len(pat_tokens), 1)
                if overlap >= 0.75 and len(pat_tokens) >= 3:
                    score = 0.65 + (overlap * 0.2)
                    if best is None or score > best[0]:
                        best = (score, entry)
    if best:
        return {"entry": best[1], "confidence": round(best[0], 2)}
    return None


def match_field_answer(
    label: str,
    field_name: str,
    field_type: str,
    required: bool,
    options: List[str],
    profile: Dict[str, Any],
    question_bank: List[Dict[str, Any]],
    company_name: str = "",
    job_title: str = "",
    has_resume: bool = False,
    adapter_hint: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Match a single Greenhouse form field against master profile & approved question bank."""
    first_name, last_name = split_full_name(profile.get("full_name", ""))
    norm_label = _normalize(label)
    norm_name = (field_name or "").lower()
    ftype = (field_type or "text").lower()

    def result(
        value: Any,
        source: str,
        confidence: float,
        needs_review: bool,
        reason: str,
        file_attached: bool = False,
    ) -> Dict[str, Any]:
        return {
            "field_key": field_name or _normalize(label).replace(" ", "_")[:64] or "field",
            "name": field_name,
            "label": label,
            "type": ftype,
            "required": bool(required),
            "options": options or [],
            "value": value,
            "file_attached": file_attached,
            "source": source,
            "confidence": round(confidence, 2),
            "needs_manual_review": needs_review,
            "reason": reason,
        }

    # 1. File uploads (Resume / Cover Letter)
    if ftype in ("input_file", "file") or norm_name == "resume":
        if "resume" in norm_name or "resume" in norm_label or "cv" in norm_label:
            if has_resume:
                return result("[Active Resume Attached]", "resume_storage", 1.0, False, "Active resume ready for upload.", file_attached=True)
            return result("", "resume_storage", 0.0, True, "No active resume uploaded in Resume Manager.")
        return result("", "none", 0.0, bool(required), "Optional/custom file upload requires manual review.")

    # 2. Skip Greenhouse raw resume_text / cover_letter_text when file upload is used
    if norm_name in ("resume_text", "cover_letter_text"):
        return result("", "skipped", 0.9, False, "Skipped paste-text fallback because resume file upload is preferred.")

    # 3. Direct standard profile fields
    direct_rules: List[Tuple[bool, str, str]] = [
        (norm_name == "first_name" or norm_label in ("first name", "legal first name"), first_name, "profile.first_name"),
        (norm_name == "last_name" or norm_label in ("last name", "legal last name", "surname"), last_name, "profile.last_name"),
        (norm_name == "full_name" or norm_label in ("full name", "preferred name", "name"), profile.get("full_name", ""), "profile.full_name"),
        (norm_name == "email" or ftype == "email" or norm_label in ("email", "email address"), profile.get("email", ""), "profile.email"),
        (norm_name == "phone" or ftype == "tel" or "phone number" in norm_label or norm_label == "phone", profile.get("phone", ""), "profile.phone"),
        (norm_name == "location" or "current location" in norm_label or norm_label == "location city" or norm_label == "city", profile.get("current_location", ""), "profile.current_location"),
        ("linkedin" in norm_label or "linkedin" in norm_name, profile.get("linkedin_url", ""), "profile.linkedin_url"),
        ("github" in norm_label or "github" in norm_name, profile.get("github_url", ""), "profile.github_url"),
        (any(k in norm_label for k in ("portfolio", "personal website", "website url")), profile.get("portfolio_url", ""), "profile.portfolio_url"),
        (any(k in norm_label for k in ("current company", "current employer", "most recent employer")), profile.get("current_company", ""), "profile.current_company"),
        (any(k in norm_label for k in ("expected salary", "salary expectation", "desired salary", "expected ctc", "compensation expectation")), profile.get("expected_salary", ""), "profile.expected_salary"),
        (any(k in norm_label for k in ("current salary", "current ctc", "current compensation")), profile.get("current_salary", ""), "profile.current_salary"),
        (any(k in norm_label for k in ("notice period", "earliest start", "availability to start", "how soon can you start")), profile.get("notice_period", ""), "profile.notice_period"),
        (any(k in norm_label for k in ("years of relevant experience", "relevant experience")), profile.get("relevant_experience", ""), "profile.relevant_experience"),
        (any(k in norm_label for k in ("total years of experience", "years of experience", "total experience")), profile.get("total_experience", ""), "profile.total_experience"),
        (any(k in norm_label for k in ("willing to relocate", "open to relocation", "relocate")), profile.get("willing_to_relocate", ""), "profile.willing_to_relocate"),
        (any(k in norm_label for k in ("require sponsorship", "visa sponsorship", "sponsorship now or in the future")), profile.get("requires_sponsorship", ""), "profile.requires_sponsorship"),
        (any(k in norm_label for k in ("authorized to work", "legally authorized", "work authorization", "eligible to work")), profile.get("work_authorization", ""), "profile.work_authorization"),
    ]

    for matched, raw_val, source_key in direct_rules:
        if not matched:
            continue
        cleaned = str(raw_val or "").strip()
        if not cleaned:
            return result(
                "",
                source_key,
                0.0,
                True,
                f"Matched {source_key}, but value is empty in Candidate Profile (not fabricated).",
            )
        if options:
            opt = _match_select_option(cleaned, options)
            if opt is not None:
                return result(opt, source_key, 0.96, False, f"Matched option from {source_key}.")
            return result(
                "",
                source_key,
                0.45,
                True,
                f"Could not unambiguously map '{cleaned}' from {source_key} to dropdown options.",
            )
        return result(cleaned, source_key, 0.98, False, f"Populated directly from {source_key}.")

    # 4. Education fields (only if user explicitly entered education)
    education = profile.get("education") or []
    if education and any(k in norm_label for k in ("school", "university", "college", "degree", "graduation year")):
        edu = education[0]
        if any(k in norm_label for k in ("school", "university", "college")) and edu.get("institution"):
            return result(edu["institution"], "profile.education[0].institution", 0.9, bool(options), "Matched from education history." if not options else "Verify school dropdown match.")
        if "degree" in norm_label and edu.get("degree"):
            opt = _match_select_option(edu["degree"], options) if options else edu["degree"]
            if opt:
                return result(opt, "profile.education[0].degree", 0.9, False, "Matched from education history.")
        if "graduation" in norm_label and edu.get("graduation_year"):
            return result(str(edu["graduation_year"]), "profile.education[0].graduation_year", 0.9, False, "Matched from education history.")

    # 5. Approved reusable Question Bank answers
    qb_match = _find_question_bank_match(label, question_bank)
    if qb_match:
        entry = qb_match["entry"]
        conf = qb_match["confidence"]
        rendered = _render_template(entry["approved_answer"], company_name, job_title, profile)
        if options:
            opt = _match_select_option(rendered, options)
            if opt is not None:
                return result(opt, f"question_bank:{entry['category']}", conf, conf < 0.8, "Matched approved reusable answer.")
            return result("", f"question_bank:{entry['category']}", 0.4, True, f"Approved answer '{rendered[:40]}' did not uniquely match dropdown options.")
        return result(
            rendered,
            f"question_bank:{entry['category']}",
            conf,
            conf < 0.8,
            "Matched approved reusable answer template." if conf >= 0.8 else "Partial match to reusable answer; please review.",
        )

    # 6. Flag demographic / legal / company-specific / unknown questions for manual review
    if any(k in norm_label for k in ("gender", "race", "ethnicity", "veteran", "disability", "pronoun", "hispanic")):
        return result("", "manual_review", 0.0, True, "Voluntary/EEO demographic question — requires explicit candidate choice.")

    if any(k in norm_label for k in ("why do you want to join", "why are you interested", "why " + _normalize(company_name))):
        return result("", "manual_review", 0.0, True, "Company/role-specific motivation question — add an approved template or answer manually.")

    if any(k in norm_label for k in ("relevant experience", "describe your experience", "tell us about yourself")):
        summary = (profile.get("summary") or "").strip()
        if summary:
            return result(summary, "profile.summary", 0.72, True, "Drafted from your Candidate Profile summary; please review before submitting.")
        return result("", "manual_review", 0.0, True, "No summary in profile or approved answer; requires manual answer.")

    hint_note = f" (adapter hint: {adapter_hint['hint_category']})" if adapter_hint and adapter_hint.get("hint_category") else ""
    return result(
        "",
        "manual_review",
        0.0,
        True,
        f"Unmatched custom question{hint_note} — flagged for manual review to avoid fabricating information.",
    )


def match_greenhouse_questions(
    questions: List[Dict[str, Any]],
    profile: Dict[str, Any],
    question_bank: List[Dict[str, Any]],
    company_name: str,
    job_title: str,
    has_resume: bool,
    adapter: Any = None,
) -> List[Dict[str, Any]]:
    """Convert Greenhouse API questions array into matched field definitions."""
    results: List[Dict[str, Any]] = []
    for q in questions or []:
        label = (q.get("label") or "").strip()
        required = bool(q.get("required"))
        fields = q.get("fields") or []
        for f in fields:
            fname = (f.get("name") or "").strip()
            ftype = (f.get("type") or "input_text").strip()
            raw_vals = f.get("values") or []
            options = [str(v.get("label") or "").strip() for v in raw_vals if v.get("label")]
            hint = adapter.handle_custom_question(label, options) if adapter else None
            matched = match_field_answer(
                label=label or fname,
                field_name=fname,
                field_type=ftype,
                required=required,
                options=options,
                profile=profile,
                question_bank=question_bank,
                company_name=company_name,
                job_title=job_title,
                has_resume=has_resume,
                adapter_hint=hint,
            )
            results.append(matched)
    return results
