# Multi-Company ATS Job Application Automation – Greenhouse

A production-ready full-stack web application that automates **job discovery, matching, application form autofilling, resume uploading, and candidate-controlled submission** across **30 Greenhouse company career portals**.

> **Core Safety Guarantees**
> - **Never fabricates data:** Missing profile fields or low-confidence custom questions are flagged for manual review.
> - **Never bypasses protections:** CAPTCHA, Cloudflare Turnstile, login walls, and Greenhouse Security Codes (Email OTP) are detected and surfaced to the user — never bypassed.
> - **Human-controlled submission:** Mode A stops before Submit and captures a screenshot; Mode B requires explicit candidate approval and **only** marks an application `submitted` when positive portal confirmation is detected.
> - **Duplicate prevention:** Deduplicates jobs by `(company_id, external_job_id)` and blocks duplicate submissions.

---

## Live Portal Audit Summary (All 30 Target Companies)

All 30 portals were probed live on **2026-12-31** via `scripts/probe_portals.py` (full JSON stored in [`backend/data/portal_audit.json`](backend/data/portal_audit.json)):

- **30 / 30** public Greenhouse job listing APIs returned **HTTP 200** (**5,897 total live openings**).
- **30 / 30** application forms are accessible without creating a candidate login.
- **30 / 30** support resume file upload (`input_file`).
- **30 / 30** contain company-specific custom questions (2 to 20 per sample listing).
- **Static HTML CAPTCHA/OTP signals:** None detected on static fetch. However, **live Playwright browser verification** on Anaplan (`greenhouse_react_spa`) confirmed **JS-injected `reCAPTCHA`** renders dynamically in the browser — confirming our runtime verification detector is essential. The platform **never** bypasses CAPTCHA/security codes; it flags `blocked_verification`, captures a screenshot, and pauses for manual user completion.
- **Slug Corrections Caught Live:**
  - **Razorpay:** prompt listed `razorpay` (HTTP 404) → verified live Greenhouse slug is **`razorpaysoftwareprivatelimited`** (16 jobs).
  - **Tower Research Capital:** prompt listed `towerresearch` (HTTP 404) → verified live Greenhouse slug is **`towerresearchcapital`** (87 jobs).

| Company | Verified Slug | ATS Variant | Live Jobs | Form No Login | Resume | Custom Qs |
|---|---|---|---:|:---:|:---:|---:|
| Anaplan | `anaplan` | `job-boards.greenhouse.io` | 127 | ✅ | ✅ | 13 |
| Cloudflare | `cloudflare` | `boards.greenhouse.io` | 531 | ✅ | ✅ | 8 |
| Commvault | `commvault` | `job-boards.greenhouse.io` | 52 | ✅ | ✅ | 19 |
| Coupang | `coupang` | `embedded_gh_jid` | 671 | ✅ | ✅ | 20 |
| Databricks | `databricks` | `embedded_gh_jid` | 683 | ✅ | ✅ | 7 |
| Druva | `druva` | `embedded_gh_jid` | 19 | ✅ | ✅ | 2 |
| Fivetran | `fivetran` | `embedded_gh_jid` | 169 | ✅ | ✅ | 18 |
| GitLab | `gitlab` | `job-boards.greenhouse.io` | 243 | ✅ | ✅ | 10 |
| Glance | `glance` | `job-boards.greenhouse.io` | 24 | ✅ | ✅ | 5 |
| Groww | `groww` | `custom_domain` | 9 | ✅ | ✅ | 5 |
| HackerRank | `hackerrank` | `job-boards.greenhouse.io` | 30 | ✅ | ✅ | 12 |
| HighRadius | `highradius` | `embedded_gh_jid` | 58 | ✅ | ✅ | 3 |
| InMobi | `inmobi` | `job-boards.greenhouse.io` | 55 | ✅ | ✅ | 5 |
| MongoDB | `mongodb` | `embedded_gh_jid` | 430 | ✅ | ✅ | 16 |
| Netskope | `netskope` | `embedded_gh_jid` | 127 | ✅ | ✅ | 6 |
| New Relic | `newrelic` | `job-boards.greenhouse.io` | 34 | ✅ | ✅ | 9 |
| Okta | `okta` | `embedded_gh_jid` | 307 | ✅ | ✅ | 11 |
| Payoneer | `payoneer` | `embedded_gh_jid` | 103 | ✅ | ✅ | 6 |
| PubMatic | `pubmatic` | `embedded_gh_jid` | 83 | ✅ | ✅ | 2 |
| Pure Storage | `purestorage` | `job-boards.greenhouse.io` | 451 | ✅ | ✅ | 3 |
| Razorpay | `razorpaysoftwareprivatelimited` *(fixed)* | `job-boards.greenhouse.io` | 16 | ✅ | ✅ | 6 |
| Rubrik | `rubrik` | `embedded_gh_jid` | 239 | ✅ | ✅ | 8 |
| Sigmoid | `sigmoid` | `job-boards.greenhouse.io` | 46 | ✅ | ✅ | 14 |
| Smartsheet | `smartsheet` | `job-boards.greenhouse.io` | 78 | ✅ | ✅ | 8 |
| Stripe | `stripe` | `embedded_gh_jid` | 717 | ✅ | ✅ | 9 |
| Tower Research Capital | `towerresearchcapital` *(fixed)* | `embedded_gh_jid` | 87 | ✅ | ✅ | 10 |
| Truecaller | `truecaller` | `job-boards.greenhouse.io` | 38 | ✅ | ✅ | 3 |
| Twilio | `twilio` | `job-boards.greenhouse.io` | 111 | ✅ | ✅ | 8 |
| Zenoti | `zenoti` | `job-boards.greenhouse.io` | 56 | ✅ | ✅ | 3 |
| Zscaler | `zscaler` | `job-boards.greenhouse.io` | 303 | ✅ | ✅ | 15 |

---

## Project Structure

```text
greenhouse-ats-automation/
├── backend/
│   ├── app/
│   │   ├── adapters/
│   │   │   ├── base.py               # Common GreenhouseCompanyAdapter interface
│   │   │   ├── registry.py           # Auto-discovery registry for all adapters
│   │   │   └── companies/            # 30 independent company adapter modules
│   │   ├── routers/                  # FastAPI routes (profile, resumes, companies, jobs, applications, dashboard)
│   │   ├── services/
│   │   │   ├── ats_detector.py       # Company-independent ATS variant & verification detector
│   │   │   ├── discovery.py          # Rate-limited Greenhouse discovery, dedup & scoring
│   │   │   ├── question_matcher.py   # Truthful profile & reusable answer matcher
│   │   │   ├── playwright_automation.py # Mode A autofill & Mode B approved submit
│   │   │   ├── resume_storage.py     # Local UUID-isolated resume storage + PDF preview
│   │   │   └── validators.py         # Email, phone, URL, file & mandatory field validation
│   │   ├── config.py
│   │   ├── database.py               # SQLite WAL schema & audit event helpers
│   │   ├── logging_config.py         # Structured JSON logs (backend/storage/logs/app.jsonl)
│   │   ├── models.py                 # Pydantic schemas
│   │   └── main.py                   # FastAPI entrypoint
│   ├── data/
│   │   ├── portal_audit.json         # Live 30-company audit output
│   │   └── app.db                    # SQLite DB (auto-created on startup)
│   ├── storage/                      # Secure local resumes, screenshots, JSONL logs
│   ├── tests/test_core.py            # Automated unit test suite
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/               # Profile, Resume, Companies, Jobs, Applications, History
│   │   ├── api.ts
│   │   ├── types.ts
│   │   └── App.tsx                   # 12-section operational dashboard
│   ├── package.json
│   └── vite.config.ts
├── scripts/
│   ├── probe_portals.py              # Re-probe all 30 Greenhouse portals live
│   ├── generate_adapters.py          # Regenerate company adapters from audit
│   └── start.sh                      # Launch backend + frontend together
└── README.md
```

---

## Setup & Installation

### 1. Backend (Python FastAPI + Playwright + SQLite)

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Install Playwright Chromium browser (optional if using installed Google Chrome channel fallback)
playwright install chromium
```

### 2. Frontend (React + TypeScript + Tailwind CSS)

```bash
cd frontend
npm install
```

### 3. Run Both Services

**Option A — Single command:**
```bash
chmod +x scripts/start.sh
./scripts/start.sh
```

**Option B — Separate terminals:**
```bash
# Terminal 1 (Backend API: http://127.0.0.1:8000, Swagger docs: /docs)
cd backend
.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload

# Terminal 2 (Frontend Dashboard: http://localhost:5173)
cd frontend
npm run dev
```

---

## Running Tests & Portal Audit

```bash
# Re-probe all 30 Greenhouse portals live
python3 scripts/probe_portals.py

# Run backend unit tests
cd backend && .venv/bin/pytest -v

# Type-check & build frontend for production
cd frontend && npm run build
```

---

## Dashboard Workflow (12 Sections)

1. **Overview:** Company-wise statistics across all 30 portals (Live, Discovered, Shortlisted, Completed, Pending, Submitted, Failed).
2. **Candidate Profile:** Manage master profile, education, skills, work authorization, relocation, and approved reusable Question Bank templates (`{company}`, `{role}`, `{notice_period}`, `{expected_salary}`).
3. **Resume Manager:** Secure local PDF/DOC/DOCX upload, SHA-256 verification, active resume selection, download, and PDF text preview.
4. **Company Portals:** Inspect all 30 independent adapters, ATS variants, slug fixes, custom question counts, login/CAPTCHA flags, enable/disable toggle, and live re-probe controls.
5. **Job Discovery:** Rate-limited live scan across all 30 or a single Greenhouse board with full search/filter controls (remote/hybrid/onsite, location, skills, max experience).
6. **Matching Jobs:** Jobs ranked by candidate skills, location, work mode, and experience fit; inspect live form schemas before queuing.
7. **Application Queue:** Queued jobs ready for **Mode A (Auto Fill)** with live Playwright browser or fast schema preview mode.
8. **Autofill Progress:** Track in-progress and completed autofill runs and ATS variants.
9. **Pending Approval (Mode B):** Review studio with captured form screenshot, editable field answers, flagged mandatory questions, validation checks, explicit approval checkbox, **Dry-Run Verify Only**, and **Approve & Submit Application**.
10. **Successfully Submitted:** Only applications with positive portal confirmation text/URL.
11. **Failed Applications:** Errors, login walls, and verification gates with safe retry queue action.
12. **Application History:** Immutable event timeline across all attempts plus structured backend JSONL log viewer.
