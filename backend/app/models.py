"""Pydantic request and response schemas."""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class EducationItem(BaseModel):
    degree: str = ""
    field: str = ""
    institution: str = ""
    graduation_year: str = ""
    gpa: str = ""


class CandidateProfilePayload(BaseModel):
    full_name: str = ""
    email: str = ""
    phone: str = ""
    current_location: str = ""
    current_company: str = ""
    total_experience: str = ""
    relevant_experience: str = ""
    current_salary: str = ""
    expected_salary: str = ""
    notice_period: str = ""
    linkedin_url: str = ""
    github_url: str = ""
    portfolio_url: str = ""
    education: List[EducationItem] = Field(default_factory=list)
    skills: List[str] = Field(default_factory=list)
    preferred_locations: List[str] = Field(default_factory=list)
    preferred_work_modes: List[str] = Field(default_factory=lambda: ["remote", "hybrid", "onsite"])
    work_authorization: str = ""
    requires_sponsorship: str = ""
    willing_to_relocate: str = ""
    summary: str = ""


class QuestionBankCreate(BaseModel):
    category: str
    question_pattern: str
    approved_answer: str
    enabled: bool = True
    notes: str = ""


class QuestionBankUpdate(BaseModel):
    category: Optional[str] = None
    question_pattern: Optional[str] = None
    approved_answer: Optional[str] = None
    enabled: Optional[bool] = None
    notes: Optional[str] = None


class DiscoverJobsRequest(BaseModel):
    company_ids: Optional[List[str]] = None
    include_content: bool = True
    max_jobs_per_company: int = 250


class QueueApplicationRequest(BaseModel):
    job_id: int
    mode: str = "autofill"
    resume_id: Optional[int] = None


class AutofillRequest(BaseModel):
    resume_id: Optional[int] = None
    headless: bool = True
    use_playwright: bool = True


class AnswerOverride(BaseModel):
    field_key: str
    value: Any


class UpdateAnswersRequest(BaseModel):
    answers: List[AnswerOverride]


class ApproveAndSubmitRequest(BaseModel):
    explicit_approval: bool = False
    answers: Optional[List[AnswerOverride]] = None
    headless: bool = True
    dry_run_preview_only: bool = False


class CompanyToggleRequest(BaseModel):
    adapter_enabled: bool
