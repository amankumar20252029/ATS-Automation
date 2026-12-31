#!/usr/bin/env python3
"""Inspect all 30 target Greenhouse portals and classify accessibility & form traits."""
from __future__ import annotations

import concurrent.futures
import json
import re
import ssl
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

COMPANIES: List[Tuple[str, str]] = [
    ("Anaplan", "anaplan"),
    ("Cloudflare", "cloudflare"),
    ("Commvault", "commvault"),
    ("Coupang", "coupang"),
    ("Databricks", "databricks"),
    ("Druva", "druva"),
    ("Fivetran", "fivetran"),
    ("GitLab", "gitlab"),
    ("Glance", "glance"),
    ("Groww", "groww"),
    ("HackerRank", "hackerrank"),
    ("HighRadius", "highradius"),
    ("InMobi", "inmobi"),
    ("MongoDB", "mongodb"),
    ("Netskope", "netskope"),
    ("New Relic", "newrelic"),
    ("Okta", "okta"),
    ("Payoneer", "payoneer"),
    ("PubMatic", "pubmatic"),
    ("Pure Storage", "purestorage"),
    ("Razorpay", "razorpaysoftwareprivatelimited"),
    ("Rubrik", "rubrik"),
    ("Sigmoid", "sigmoid"),
    ("Smartsheet", "smartsheet"),
    ("Stripe", "stripe"),
    ("Tower Research Capital", "towerresearchcapital"),
    ("Truecaller", "truecaller"),
    ("Twilio", "twilio"),
    ("Zenoti", "zenoti"),
    ("Zscaler", "zscaler"),
]

UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
CTX = ssl.create_default_context()


def fetch(url: str, timeout: int = 12) -> Tuple[Optional[int], str, str, Optional[str]]:
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json,text/html,*/*"})
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=CTX) as resp:
            final_url = resp.geturl()
            body = resp.read(1_500_000).decode("utf-8", errors="replace")
            return resp.status, final_url, body, None
    except urllib.error.HTTPError as e:
        body = ""
        try:
            body = e.read(50_000).decode("utf-8", errors="replace")
        except Exception:
            pass
        return e.code, url, body, f"HTTP {e.code}"
    except Exception as e:
        return None, url, "", str(e)


def probe_company(name: str, slug: str) -> Dict[str, Any]:
    result: Dict[str, Any] = {
        "name": name,
        "slug": slug,
        "api_board_url": f"https://boards-api.greenhouse.io/v1/boards/{slug}",
        "api_jobs_url": f"https://boards-api.greenhouse.io/v1/boards/{slug}/jobs",
        "board_html_url": f"https://job-boards.greenhouse.io/{slug}",
        "legacy_board_url": f"https://boards.greenhouse.io/{slug}",
        "public_listings_accessible": False,
        "api_status": None,
        "board_name": None,
        "job_count": 0,
        "sample_job_id": None,
        "sample_job_title": None,
        "sample_job_url": None,
        "hosted_type": "unknown",
        "application_form_accessible_without_login": False,
        "resume_upload_supported": False,
        "custom_questions_present": False,
        "custom_question_count": 0,
        "sample_custom_questions": [],
        "field_types": [],
        "captcha_or_verification_signals": [],
        "has_form_tag": False,
        "requires_login_signal": False,
        "submission_method_verified": "unverified",
        "error": None,
        "notes": [],
    }

    # 1. Board metadata API
    st_meta, _, body_meta, err_meta = fetch(result["api_board_url"])
    if st_meta == 200:
        try:
            meta = json.loads(body_meta)
            result["board_name"] = meta.get("name")
        except Exception:
            pass

    # 2. Jobs listing API
    st_jobs, _, body_jobs, err_jobs = fetch(result["api_jobs_url"])
    result["api_status"] = st_jobs
    jobs = []
    if st_jobs == 200:
        try:
            data = json.loads(body_jobs)
            jobs = data.get("jobs", []) or []
            result["public_listings_accessible"] = True
            result["job_count"] = len(jobs)
        except Exception as e:
            result["error"] = f"JSON parse error: {e}"
    else:
        result["error"] = err_jobs or err_meta

    # 3. Check board HTML accessibility if API failed or to detect redirect/hosting style
    st_jb, final_jb, body_jb, err_jb = fetch(result["board_html_url"])
    if st_jb == 200:
        result["board_html_final_url"] = final_jb
        if "job-boards.greenhouse.io" in final_jb:
            result["hosted_type"] = "job-boards.greenhouse.io"
        elif "boards.greenhouse.io" in final_jb:
            result["hosted_type"] = "boards.greenhouse.io"
        else:
            result["hosted_type"] = "custom_domain_redirect"
        if not result["public_listings_accessible"] and ("greenhouse" in body_jb.lower() or "job" in body_jb.lower()):
            result["notes"].append(f"Board HTML returned 200 at {final_jb} despite API status {st_jobs}")
    else:
        st_leg, final_leg, _, _ = fetch(result["legacy_board_url"])
        result["legacy_board_status"] = st_leg
        result["legacy_board_final_url"] = final_leg
        if st_leg == 200:
            if "job-boards.greenhouse.io" in final_leg:
                result["hosted_type"] = "job-boards.greenhouse.io"
            elif "boards.greenhouse.io" in final_leg:
                result["hosted_type"] = "boards.greenhouse.io"
            else:
                result["hosted_type"] = "custom_domain_redirect"

    # 4. Inspect a sample job via API (?questions=true) and HTML page
    if jobs:
        sample = jobs[0]
        job_id = sample.get("id")
        abs_url = sample.get("absolute_url") or f"https://job-boards.greenhouse.io/{slug}/jobs/{job_id}"
        result["sample_job_id"] = job_id
        result["sample_job_title"] = sample.get("title")
        result["sample_job_url"] = abs_url
        if "job-boards.greenhouse.io" in abs_url:
            result["hosted_type"] = "job-boards.greenhouse.io"
        elif "boards.greenhouse.io" in abs_url:
            result["hosted_type"] = "boards.greenhouse.io"
        elif "gh_jid=" in abs_url:
            result["hosted_type"] = "embedded_gh_jid"
        else:
            result["hosted_type"] = "custom_domain"

        # Questions API
        q_url = f"https://boards-api.greenhouse.io/v1/boards/{slug}/jobs/{job_id}?questions=true"
        st_q, _, body_q, _ = fetch(q_url)
        if st_q == 200:
            try:
                jd = json.loads(body_q)
                questions = jd.get("questions", []) or []
                comp_questions = jd.get("compliance", []) or []
                all_q = questions + comp_questions
                field_types = set()
                custom_labels = []
                standard_keys = {"first_name", "last_name", "email", "phone", "resume", "resume_text", "cover_letter", "cover_letter_text"}
                for q in questions:
                    fields = q.get("fields", []) or []
                    is_custom = False
                    for f in fields:
                        ft = f.get("type")
                        fn = f.get("name", "")
                        if ft:
                            field_types.add(ft)
                        if fn == "resume" or "resume" in fn.lower():
                            result["resume_upload_supported"] = True
                        if fn not in standard_keys:
                            is_custom = True
                    if is_custom and q.get("label"):
                        custom_labels.append(q["label"].strip())
                result["field_types"] = sorted(field_types)
                result["custom_question_count"] = len(custom_labels)
                result["custom_questions_present"] = len(custom_labels) > 0
                result["sample_custom_questions"] = custom_labels[:6]
                if len(questions) > 0:
                    result["application_form_accessible_without_login"] = True
                    result["submission_method_verified"] = "api_questions_verified"
                if comp_questions:
                    result["notes"].append(f"Has {len(comp_questions)} compliance/EEO section(s)")
            except Exception as e:
                result["notes"].append(f"Questions JSON parse error: {e}")

        # Fetch actual HTML of job page (and hosted job-boards URL if different)
        form_urls = [abs_url]
        gh_hosted_url = f"https://job-boards.greenhouse.io/{slug}/jobs/{job_id}"
        if gh_hosted_url not in form_urls:
            form_urls.append(gh_hosted_url)

        for furl in form_urls:
            st_f, final_f, body_f, err_f = fetch(furl)
            if st_f == 200:
                lower = body_f.lower()
                has_form = ("<form" in lower) or ("application_form" in lower) or ("apply" in lower and "first_name" in lower)
                has_resume = ('type="file"' in lower) or ("resume" in lower and "upload" in lower) or ("input_file" in lower)
                if has_form:
                    result["has_form_tag"] = True
                    result["application_form_accessible_without_login"] = True
                if has_resume:
                    result["resume_upload_supported"] = True

                # Check login signals
                if any(tok in lower for tok in ["create an account to apply", "sign in to apply", "log in to apply", "myworkdayjobs"]):
                    result["requires_login_signal"] = True

                # Check CAPTCHA / verification signals (detection only)
                signals = set(result["captcha_or_verification_signals"])
                if "g-recaptcha" in lower or "recaptcha/api" in lower or "google.com/recaptcha" in lower:
                    signals.add("reCAPTCHA")
                if "hcaptcha" in lower:
                    signals.add("hCaptcha")
                if "challenges.cloudflare.com" in lower or "cf-turnstile" in lower:
                    signals.add("Cloudflare Turnstile")
                if "security_code" in lower or "verification_code" in lower or "email verification" in lower or "security code" in lower:
                    signals.add("Greenhouse Security Code (Email OTP)")
                if "arkose" in lower or "funcaptcha" in lower:
                    signals.add("Arkose/FunCaptcha")
                if "datadome" in lower:
                    signals.add("DataDome")
                if "cf-browser-verification" in lower or "just a moment..." in lower:
                    signals.add("Cloudflare Challenge")
                result["captcha_or_verification_signals"] = sorted(signals)
                result["verified_form_url"] = final_f
                if "greenhouse" in final_f and ("job-boards.greenhouse.io" in final_f or "boards.greenhouse.io" in final_f):
                    result["submission_method_verified"] = "greenhouse_hosted_form_accessible"
                elif has_form:
                    result["submission_method_verified"] = "embedded_form_accessible"
                break
            else:
                result["notes"].append(f"Form fetch {furl} returned {st_f or err_f}")

    # Summary classification
    if not result["public_listings_accessible"]:
        result["classification"] = "BOARD_NOT_ACCESSIBLE_OR_WRONG_SLUG"
    elif result["job_count"] == 0:
        result["classification"] = "BOARD_ACTIVE_ZERO_JOBS"
    elif result["requires_login_signal"]:
        result["classification"] = "LOGIN_REQUIRED"
    elif result["captcha_or_verification_signals"]:
        result["classification"] = "ACCESSIBLE_WITH_VERIFICATION"
    elif result["application_form_accessible_without_login"]:
        result["classification"] = "ACCESSIBLE_NO_LOGIN"
    else:
        result["classification"] = "LISTINGS_ONLY_FORM_UNVERIFIED"

    return result


def main() -> None:
    start = time.time()
    results: List[Dict[str, Any]] = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
        futs = {ex.submit(probe_company, name, slug): (name, slug) for name, slug in COMPANIES}
        for fut in concurrent.futures.as_completed(futs):
            results.append(fut.result())

    # Sort in original target list order
    order = {slug: i for i, (_, slug) in enumerate(COMPANIES)}
    results.sort(key=lambda r: order.get(r["slug"], 999))

    out_path = Path(__file__).resolve().parent.parent / "backend" / "data" / "portal_audit.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps({"probed_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "elapsed_sec": round(time.time() - start, 2), "portals": results}, indent=2))

    # Print compact summary table
    print(f"{'Company':<24} {'Slug':<16} {'API':<5} {'Jobs':<6} {'HostType':<25} {'FormNoLogin':<12} {'Resume':<7} {'CustomQ':<8} {'Signals'}")
    print("-" * 130)
    for r in results:
        sigs = ", ".join(r["captcha_or_verification_signals"]) or "-"
        print(
            f"{r['name']:<24} {r['slug']:<16} {str(r['api_status']):<5} {r['job_count']:<6} "
            f"{r['hosted_type']:<25} {str(r['application_form_accessible_without_login']):<12} "
            f"{str(r['resume_upload_supported']):<7} {str(r['custom_question_count']):<8} {sigs}"
        )
    print(f"\nSaved full audit to {out_path} in {time.time() - start:.1f}s")


if __name__ == "__main__":
    main()
