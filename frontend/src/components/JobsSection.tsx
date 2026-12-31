import { useEffect, useState } from 'react';
import {
  BookmarkPlus,
  ExternalLink,
  Eye,
  Play,
  RefreshCw,
  Search,
  Send,
  X,
  AlertTriangle,
} from 'lucide-react';
import { api } from '../api';
import type { CompanyItem, JobItem, MatchedField } from '../types';
import { StatusBadge } from './StatusBadge';

export function JobsSection({
  mode,
  onNotify,
  onNavigate,
}: {
  mode: 'discovery' | 'matching';
  onNotify: (msg: string, type?: 'ok' | 'err') => void;
  onNavigate: (section: 'queue') => void;
}) {
  const [jobs, setJobs] = useState<JobItem[]>([]);
  const [total, setTotal] = useState(0);
  const [companies, setCompanies] = useState<CompanyItem[]>([]);
  const [scanning, setScanning] = useState(false);
  const [scanCompany, setScanCompany] = useState('');
  const [filters, setFilters] = useState({
    q: '',
    company_id: '',
    work_mode: '',
    location: '',
    skill: '',
    min_score: mode === 'matching' ? 10 : 0,
    max_exp_years: '',
    hide_applied: false,
  });
  const [inspectModal, setInspectModal] = useState<{
    job: JobItem;
    fields: MatchedField[];
    flaggedCount: number;
  } | null>(null);
  const [inspectingId, setInspectingId] = useState<number | null>(null);

  const loadJobs = async () => {
    try {
      const res = await api.listJobs({
        q: filters.q,
        company_id: filters.company_id,
        work_mode: filters.work_mode,
        location: filters.location,
        skill: filters.skill,
        min_score: filters.min_score,
        max_exp_years: filters.max_exp_years ? Number(filters.max_exp_years) : undefined,
        hide_applied: filters.hide_applied,
        limit: 100,
      });
      setJobs(res.items);
      setTotal(res.total);
    } catch (e) {
      onNotify(String(e), 'err');
    }
  };

  useEffect(() => {
    api.listCompanies().then((r) => setCompanies(r.items)).catch(() => {});
  }, []);

  useEffect(() => {
    loadJobs();
  }, [filters.company_id, filters.work_mode, filters.hide_applied, mode]);

  const runDiscovery = async () => {
    setScanning(true);
    try {
      const res = await api.discoverJobs({
        company_ids: scanCompany ? [scanCompany] : undefined,
        include_content: true,
        max_jobs_per_company: scanCompany ? 250 : 60,
      });
      onNotify(
        `Scanned ${res.companies_scanned} portal(s): ${res.total_inserted} new, ${res.total_updated} updated (${res.errors.length} error(s)).`
      );
      await loadJobs();
    } catch (e) {
      onNotify(String(e), 'err');
    } finally {
      setScanning(false);
    }
  };

  const shortlist = async (id: number) => {
    try {
      await api.shortlistJob(id);
      onNotify('Job shortlisted.');
      await loadJobs();
    } catch (e) {
      onNotify(String(e), 'err');
    }
  };

  const dismiss = async (id: number) => {
    try {
      await api.dismissJob(id);
      await loadJobs();
    } catch (e) {
      onNotify(String(e), 'err');
    }
  };

  const queueJob = async (id: number) => {
    try {
      await api.queueApplication(id, 'autofill');
      onNotify('Added to Application Queue (ready for Mode A autofill).');
      await loadJobs();
      onNavigate('queue');
    } catch (e) {
      onNotify(String(e), 'err');
    }
  };

  const inspectForm = async (job: JobItem) => {
    setInspectingId(job.id);
    try {
      const res = await api.inspectForm(job.id);
      setInspectModal({ job, fields: res.matched_fields, flaggedCount: res.flagged_count });
    } catch (e) {
      onNotify(String(e), 'err');
    } finally {
      setInspectingId(null);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-xl font-semibold text-slate-900">
            {mode === 'matching' ? 'Matching Jobs' : 'Job Discovery Engine'}
          </h2>
          <p className="text-sm text-slate-500">
            {total.toLocaleString()} job(s) matching current filters. Deduplicated by company + Greenhouse job ID.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <select
            value={scanCompany}
            onChange={(e) => setScanCompany(e.target.value)}
            className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
          >
            <option value="">All 30 Companies (top 60/board)</option>
            {companies.map((c) => (
              <option key={c.id} value={c.id}>
                {c.name} ({c.live_job_count})
              </option>
            ))}
          </select>
          <button
            onClick={runDiscovery}
            disabled={scanning}
            className="inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white shadow-sm hover:bg-indigo-700 disabled:opacity-50"
          >
            <RefreshCw className={`h-4 w-4 ${scanning ? 'animate-spin' : ''}`} />
            {scanning ? 'Discovering...' : 'Discover Live Jobs'}
          </button>
        </div>
      </div>

      {/* Filters */}
      <div className="grid grid-cols-1 gap-3 rounded-xl border border-slate-200 bg-white p-4 shadow-sm md:grid-cols-6">
        <div className="relative md:col-span-2">
          <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
          <input
            placeholder="Search title, department, description..."
            value={filters.q}
            onChange={(e) => setFilters({ ...filters, q: e.target.value })}
            onKeyDown={(e) => e.key === 'Enter' && loadJobs()}
            className="w-full rounded-lg border border-slate-300 py-2 pl-9 pr-3 text-sm"
          />
        </div>
        <select
          value={filters.company_id}
          onChange={(e) => setFilters({ ...filters, company_id: e.target.value })}
          className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
        >
          <option value="">All companies</option>
          {companies.map((c) => (
            <option key={c.id} value={c.id}>
              {c.name}
            </option>
          ))}
        </select>
        <select
          value={filters.work_mode}
          onChange={(e) => setFilters({ ...filters, work_mode: e.target.value })}
          className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
        >
          <option value="">Any work mode</option>
          <option value="remote">Remote</option>
          <option value="hybrid">Hybrid</option>
          <option value="onsite">Onsite</option>
        </select>
        <input
          placeholder="Location..."
          value={filters.location}
          onChange={(e) => setFilters({ ...filters, location: e.target.value })}
          className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
        />
        <button
          onClick={loadJobs}
          className="rounded-lg bg-slate-900 px-4 py-2 text-sm font-medium text-white hover:bg-slate-800"
        >
          Apply Filters
        </button>
        <input
          placeholder="Skill filter (e.g. Python)"
          value={filters.skill}
          onChange={(e) => setFilters({ ...filters, skill: e.target.value })}
          className="rounded-lg border border-slate-300 px-3 py-2 text-sm md:col-span-2"
        />
        <input
          type="number"
          min={0}
          placeholder="Max req. exp (years)"
          value={filters.max_exp_years}
          onChange={(e) => setFilters({ ...filters, max_exp_years: e.target.value })}
          className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
        />
        <input
          type="number"
          min={0}
          max={100}
          placeholder="Min match score"
          value={filters.min_score}
          onChange={(e) => setFilters({ ...filters, min_score: Number(e.target.value) || 0 })}
          className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
        />
        <label className="flex items-center gap-2 text-xs text-slate-700 md:col-span-2">
          <input
            type="checkbox"
            checked={filters.hide_applied}
            onChange={(e) => setFilters({ ...filters, hide_applied: e.target.checked })}
          />
          Hide already-applied jobs
        </label>
      </div>

      {/* Results */}
      <div className="space-y-3">
        {jobs.length === 0 && (
          <div className="rounded-xl border border-slate-200 bg-white p-10 text-center">
            <p className="text-sm text-slate-600">No jobs stored matching your filters yet.</p>
            <p className="mt-1 text-xs text-slate-400">
              Select a company (or All 30) above and click <strong>Discover Live Jobs</strong> to pull openings from Greenhouse.
            </p>
          </div>
        )}
        {jobs.map((job) => (
          <div key={job.id} className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm transition hover:border-indigo-200">
            <div className="flex flex-wrap items-start justify-between gap-4">
              <div className="min-w-0 flex-1">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="text-xs font-semibold uppercase tracking-wide text-indigo-600">{job.company_name}</span>
                  <StatusBadge status={job.work_mode} />
                  <StatusBadge status={job.status} />
                  {job.match_score > 0 && (
                    <span className="badge bg-emerald-50 text-emerald-700 ring-1 ring-emerald-200">
                      Match {job.match_score}%
                    </span>
                  )}
                </div>
                <h3 className="mt-1 text-base font-semibold text-slate-900">{job.title}</h3>
                <div className="mt-1 flex flex-wrap gap-3 text-xs text-slate-500">
                  <span>{job.location || 'Location unspecified'}</span>
                  {job.department && <span>· {job.department}</span>}
                  {job.experience_required_years !== null && <span>· ~{job.experience_required_years}+ yrs</span>}
                  <span>· ID: {job.external_job_id}</span>
                </div>
                {job.skills_matched.length > 0 && (
                  <div className="mt-2 flex flex-wrap gap-1.5">
                    {job.skills_matched.slice(0, 8).map((s) => (
                      <span key={s} className="rounded bg-indigo-50 px-2 py-0.5 text-[11px] font-medium text-indigo-700">
                        {s}
                      </span>
                    ))}
                  </div>
                )}
              </div>

              <div className="flex flex-wrap items-center gap-2">
                <button
                  onClick={() => inspectForm(job)}
                  disabled={inspectingId === job.id}
                  className="inline-flex items-center gap-1 rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
                >
                  <Eye className="h-3.5 w-3.5" />
                  {inspectingId === job.id ? 'Checking...' : 'Inspect Form'}
                </button>
                <a
                  href={job.absolute_url}
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex items-center gap-1 rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
                >
                  <ExternalLink className="h-3.5 w-3.5" /> JD
                </a>
                {job.status !== 'shortlisted' && job.status !== 'applied' && job.status !== 'queued' && (
                  <button
                    onClick={() => shortlist(job.id)}
                    className="inline-flex items-center gap-1 rounded-lg border border-emerald-200 bg-emerald-50 px-3 py-1.5 text-xs font-medium text-emerald-700 hover:bg-emerald-100"
                  >
                    <BookmarkPlus className="h-3.5 w-3.5" /> Shortlist
                  </button>
                )}
                {job.status !== 'applied' && job.status !== 'queued' && (
                  <button
                    onClick={() => queueJob(job.id)}
                    className="inline-flex items-center gap-1 rounded-lg bg-indigo-600 px-3 py-1.5 text-xs font-medium text-white hover:bg-indigo-700"
                  >
                    <Send className="h-3.5 w-3.5" /> Queue Autofill
                  </button>
                )}
                {job.status !== 'dismissed' && job.status !== 'applied' && (
                  <button
                    onClick={() => dismiss(job.id)}
                    className="rounded-lg border border-slate-200 p-1.5 text-slate-400 hover:text-rose-600"
                    title="Dismiss"
                  >
                    <X className="h-3.5 w-3.5" />
                  </button>
                )}
              </div>
            </div>
          </div>
        ))}
      </div>

      {/* Live Form Schema Inspection Modal */}
      {inspectModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4">
          <div className="max-h-[85vh] w-full max-w-3xl overflow-hidden rounded-2xl bg-white shadow-xl flex flex-col">
            <div className="flex items-center justify-between border-b border-slate-200 px-6 py-4">
              <div>
                <h3 className="text-base font-semibold text-slate-900">
                  Live Form Schema · {inspectModal.job.company_name}
                </h3>
                <p className="text-xs text-slate-500">
                  {inspectModal.job.title} — {inspectModal.fields.length} field(s), {inspectModal.flaggedCount} flagged for manual review
                </p>
              </div>
              <button onClick={() => setInspectModal(null)} className="rounded-lg p-1.5 hover:bg-slate-100">
                <X className="h-5 w-5 text-slate-500" />
              </button>
            </div>
            <div className="overflow-y-auto p-6 space-y-3">
              {inspectModal.fields.map((f, idx) => (
                <div
                  key={`${f.field_key}-${idx}`}
                  className={`rounded-lg border p-3 text-sm ${
                    f.needs_manual_review ? 'border-amber-200 bg-amber-50/60' : 'border-slate-200 bg-slate-50/50'
                  }`}
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="font-medium text-slate-800">
                      {f.label} {f.required && <span className="text-rose-600">*</span>}
                    </span>
                    <div className="flex items-center gap-1.5 text-[11px]">
                      <span className="rounded bg-white px-2 py-0.5 text-slate-600 ring-1 ring-slate-200">{f.type}</span>
                      <span className="rounded bg-white px-2 py-0.5 text-slate-600 ring-1 ring-slate-200">{f.source}</span>
                      {f.needs_manual_review && (
                        <span className="inline-flex items-center gap-1 rounded bg-amber-100 px-2 py-0.5 text-amber-800">
                          <AlertTriangle className="h-3 w-3" /> Manual review
                        </span>
                      )}
                    </div>
                  </div>
                  <div className="mt-1 text-xs text-slate-700">
                    {f.value ? <span>Matched value: <strong>{f.value}</strong></span> : <span className="italic text-slate-500">{f.reason}</span>}
                  </div>
                </div>
              ))}
            </div>
            <div className="flex justify-end gap-2 border-t border-slate-200 px-6 py-3">
              <button
                onClick={() => setInspectModal(null)}
                className="rounded-lg border border-slate-300 px-4 py-2 text-sm text-slate-700"
              >
                Close
              </button>
              <button
                onClick={async () => {
                  const jid = inspectModal.job.id;
                  setInspectModal(null);
                  await queueJob(jid);
                }}
                className="inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700"
              >
                <Play className="h-4 w-4" /> Queue for Autofill
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
