export interface EducationItem {
  degree: string;
  field: string;
  institution: string;
  graduation_year: string;
  gpa: string;
}

export interface CandidateProfile {
  full_name: string;
  email: string;
  phone: string;
  current_location: string;
  current_company: string;
  total_experience: string;
  relevant_experience: string;
  current_salary: string;
  expected_salary: string;
  notice_period: string;
  linkedin_url: string;
  github_url: string;
  portfolio_url: string;
  education: EducationItem[];
  skills: string[];
  preferred_locations: string[];
  preferred_work_modes: string[];
  work_authorization: string;
  requires_sponsorship: string;
  willing_to_relocate: string;
  summary: string;
  updated_at?: string;
}

export interface ValidationIssue {
  field: string;
  message: string;
}

export interface QuestionBankItem {
  id: number;
  category: string;
  question_pattern: string;
  approved_answer: string;
  enabled: number | boolean;
  notes: string;
  updated_at: string;
}

export interface ResumeItem {
  id: number;
  original_filename: string;
  stored_filename: string;
  content_type: string;
  extension: string;
  size_bytes: number;
  sha256: string;
  is_active: number | boolean;
  parsed_text_preview: string;
  uploaded_at: string;
}

export interface CompanyStats {
  jobs_discovered: number;
  jobs_shortlisted: number;
  forms_completed: number;
  pending_approval: number;
  submitted: number;
  failed: number;
}

export interface CompanyItem {
  id: string;
  name: string;
  board_slug: string;
  requested_slug: string;
  careers_url: string;
  job_listing_url: string;
  api_board_url: string;
  api_jobs_url: string;
  hosted_type: string;
  classification: string;
  public_listings_accessible: boolean;
  form_accessible_without_login: boolean;
  resume_upload_supported: boolean;
  custom_questions_present: boolean;
  custom_question_count: number;
  sample_custom_questions: string[];
  captcha_signals: string[];
  requires_login: boolean;
  submission_method_verified: string;
  api_status: number | null;
  live_job_count: number;
  last_error: string | null;
  notes: string[];
  adapter_enabled: boolean;
  last_probed_at: string | null;
  last_synced_at: string | null;
  stats: CompanyStats;
}

export interface JobItem {
  id: number;
  company_id: string;
  company_name: string;
  board_slug: string;
  external_job_id: string;
  title: string;
  department: string;
  location: string;
  work_mode: string;
  description_text: string;
  description_html?: string;
  absolute_url: string;
  form_url: string;
  skills_matched: string[];
  experience_required_years: number | null;
  match_score: number;
  match_reasons: string[];
  status: string;
  application_id: number | null;
  application_status: string | null;
  has_questions_cached: boolean;
  first_seen_at: string;
  last_seen_at: string;
  updated_at: string;
}

export interface MatchedField {
  field_key: string;
  name: string;
  label: string;
  type: string;
  required: boolean;
  options: string[];
  value: string;
  file_attached?: boolean;
  populated_in_browser?: boolean;
  source: string;
  confidence: number;
  needs_manual_review: boolean;
  reason: string;
}

export interface ApplicationItem {
  id: number;
  job_id: number;
  company_id: string;
  company_name: string;
  job_title: string;
  job_location: string;
  work_mode: string;
  form_url: string;
  absolute_url: string;
  mode: string;
  status: string;
  form_variant: string;
  resume_id: number | null;
  resume_filename: string | null;
  filled_fields: MatchedField[];
  flagged_questions: MatchedField[];
  validation_errors: ValidationIssue[];
  verification_signals: string[];
  screenshot_url: string | null;
  submit_screenshot_url: string | null;
  confirmation_text: string | null;
  confirmation_url: string | null;
  error_category: string | null;
  error_message: string | null;
  retry_count: number;
  user_approved: boolean;
  approved_at: string | null;
  submitted_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface ApplicationEvent {
  id: number;
  application_id: number;
  company_name?: string;
  job_title?: string;
  event_type: string;
  status: string;
  message: string;
  metadata: Record<string, unknown>;
  created_at: string;
}

export interface DashboardResponse {
  summary: {
    companies: number;
    companies_accessible: number;
    companies_no_login: number;
    live_openings: number;
    jobs_discovered: number;
    jobs_shortlisted: number;
    queued: number;
    forms_completed: number;
    pending_approval: number;
    submitted: number;
    failed: number;
  };
  company_breakdown: Array<{
    id: string;
    name: string;
    board_slug: string;
    hosted_type: string;
    classification: string;
    live_job_count: number;
    jobs_discovered: number;
    jobs_shortlisted: number;
    forms_completed: number;
    pending_approval: number;
    submitted: number;
    failed: number;
  }>;
  recent_events: ApplicationEvent[];
}

export type NavSection =
  | 'overview'
  | 'profile'
  | 'resumes'
  | 'companies'
  | 'discovery'
  | 'matching'
  | 'queue'
  | 'progress'
  | 'approval'
  | 'submitted'
  | 'failed'
  | 'history';
