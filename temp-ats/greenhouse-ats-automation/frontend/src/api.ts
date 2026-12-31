import type {
  ApplicationEvent,
  ApplicationItem,
  CandidateProfile,
  CompanyItem,
  DashboardResponse,
  JobItem,
  MatchedField,
  QuestionBankItem,
  ResumeItem,
  ValidationIssue,
} from './types';

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(path, {
    headers: {
      ...(init?.body instanceof FormData ? {} : { 'Content-Type': 'application/json' }),
      ...(init?.headers || {}),
    },
    ...init,
  });
  if (!res.ok) {
    let detail = `HTTP ${res.status}`;
    try {
      const err = await res.json();
      detail = err.detail || JSON.stringify(err);
    } catch {
      // ignore parse failure
    }
    throw new Error(detail);
  }
  return res.json() as Promise<T>;
}

export const api = {
  health: () => request<{ status: string; playwright_package_installed: boolean }>('/api/health'),
  dashboardStats: () => request<DashboardResponse>('/api/dashboard/stats'),
  history: (limit = 120) => request<{ items: ApplicationEvent[] }>(`/api/history?limit=${limit}`),
  logs: (lines = 100) => request<{ items: Array<Record<string, unknown>> }>(`/api/logs?lines=${lines}`),

  getProfile: () =>
    request<{ profile: CandidateProfile; validation_errors: ValidationIssue[] }>('/api/profile'),
  updateProfile: (profile: CandidateProfile) =>
    request<{ profile: CandidateProfile; validation_errors: ValidationIssue[]; jobs_rescored: number }>(
      '/api/profile',
      { method: 'PUT', body: JSON.stringify(profile) }
    ),

  listQuestionBank: () => request<{ items: QuestionBankItem[] }>('/api/question-bank'),
  createQuestionBank: (payload: { category: string; question_pattern: string; approved_answer: string; notes?: string }) =>
    request<QuestionBankItem>('/api/question-bank', { method: 'POST', body: JSON.stringify(payload) }),
  deleteQuestionBank: (id: number) =>
    request<{ deleted: boolean }>(`/api/question-bank/${id}`, { method: 'DELETE' }),

  listResumes: () => request<{ items: ResumeItem[] }>('/api/resumes'),
  uploadResume: (file: File) => {
    const fd = new FormData();
    fd.append('file', file);
    return request<ResumeItem>('/api/resumes/upload', { method: 'POST', body: fd });
  },
  activateResume: (id: number) => request<ResumeItem>(`/api/resumes/${id}/activate`, { method: 'POST' }),
  deleteResume: (id: number) => request<{ deleted: boolean }>(`/api/resumes/${id}`, { method: 'DELETE' }),

  listCompanies: () => request<{ total: number; items: CompanyItem[] }>('/api/companies'),
  toggleCompany: (id: string, adapter_enabled: boolean) =>
    request<CompanyItem>(`/api/companies/${id}`, { method: 'PATCH', body: JSON.stringify({ adapter_enabled }) }),
  probeCompany: (id: string) => request<CompanyItem>(`/api/companies/${id}/probe`, { method: 'POST' }),
  probeAllCompanies: () => request<{ probed: number; items: CompanyItem[] }>('/api/companies/probe-all', { method: 'POST' }),

  listJobs: (params: Record<string, string | number | boolean | undefined>) => {
    const qs = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== '' && v !== false) qs.set(k, String(v));
    });
    return request<{ total: number; items: JobItem[] }>(`/api/jobs?${qs.toString()}`);
  },
  getJob: (id: number) => request<JobItem>(`/api/jobs/${id}`),
  discoverJobs: (payload: { company_ids?: string[]; include_content?: boolean; max_jobs_per_company?: number }) =>
    request<{
      companies_scanned: number;
      total_fetched: number;
      total_inserted: number;
      total_updated: number;
      errors: Array<{ company_id: string; error: string }>;
    }>('/api/jobs/discover', { method: 'POST', body: JSON.stringify(payload) }),
  shortlistJob: (id: number) => request<{ id: number; status: string }>(`/api/jobs/${id}/shortlist`, { method: 'POST' }),
  dismissJob: (id: number) => request<{ id: number; status: string }>(`/api/jobs/${id}/dismiss`, { method: 'POST' }),
  inspectForm: (id: number) =>
    request<{
      job_id: number;
      company_name: string;
      form_url: string;
      total_fields: number;
      flagged_count: number;
      matched_fields: MatchedField[];
    }>(`/api/jobs/${id}/inspect-form`, { method: 'POST' }),

  listApplications: (status?: string) =>
    request<{ items: ApplicationItem[] }>(`/api/applications${status ? `?status=${encodeURIComponent(status)}` : ''}`),
  queueApplication: (job_id: number, mode = 'autofill', resume_id?: number) =>
    request<ApplicationItem>('/api/applications/queue', {
      method: 'POST',
      body: JSON.stringify({ job_id, mode, resume_id }),
    }),
  runAutofill: (id: number, payload: { use_playwright: boolean; headless: boolean }) =>
    request<ApplicationItem>(`/api/applications/${id}/autofill`, { method: 'POST', body: JSON.stringify(payload) }),
  updateAnswers: (id: number, answers: Array<{ field_key: string; value: string }>) =>
    request<ApplicationItem>(`/api/applications/${id}/answers`, { method: 'PUT', body: JSON.stringify({ answers }) }),
  approveAndSubmit: (
    id: number,
    payload: {
      explicit_approval: boolean;
      answers?: Array<{ field_key: string; value: string }>;
      headless?: boolean;
      dry_run_preview_only?: boolean;
    }
  ) =>
    request<ApplicationItem>(`/api/applications/${id}/approve-submit`, {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  retryApplication: (id: number) => request<ApplicationItem>(`/api/applications/${id}/retry`, { method: 'POST' }),
  deleteApplication: (id: number) => request<{ deleted: boolean }>(`/api/applications/${id}`, { method: 'DELETE' }),
  appEvents: (id: number) => request<{ items: ApplicationEvent[] }>(`/api/applications/${id}/events`),
};
