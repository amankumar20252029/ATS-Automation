import { useEffect, useState } from 'react';
import {
  AlertTriangle,
  CheckCircle2,
  ExternalLink,
  Image as ImageIcon,
  Play,
  RotateCcw,
  Send,
  ShieldAlert,
  Trash2,
} from 'lucide-react';
import { api } from '../api';
import type { ApplicationItem } from '../types';
import { StatusBadge } from './StatusBadge';

export function ApplicationsSection({
  mode,
  onNotify,
  onNavigate,
}: {
  mode: 'queue' | 'progress' | 'approval' | 'submitted' | 'failed';
  onNotify: (msg: string, type?: 'ok' | 'err') => void;
  onNavigate: (section: 'approval' | 'submitted' | 'failed') => void;
}) {
  const [apps, setApps] = useState<ApplicationItem[]>([]);
  const [selected, setSelected] = useState<ApplicationItem | null>(null);
  const [draftAnswers, setDraftAnswers] = useState<Record<string, string>>({});
  const [approvedChecked, setApprovedChecked] = useState(false);
  const [busyId, setBusyId] = useState<number | null>(null);
  const [usePlaywright, setUsePlaywright] = useState(true);

  const statusFilter =
    mode === 'queue'
      ? 'queued'
      : mode === 'progress'
      ? 'filling,autofilled,pending_approval'
      : mode === 'approval'
      ? 'pending_approval'
      : mode === 'submitted'
      ? 'submitted'
      : 'failed,blocked_verification,incomplete';

  const titles: Record<typeof mode, { h: string; sub: string }> = {
    queue: { h: 'Application Queue', sub: 'Queued jobs ready for Mode A (Auto Fill). Always stops before clicking Submit.' },
    progress: { h: 'Autofill Progress', sub: 'Track form completion, ATS variant detection, and Playwright field coverage.' },
    approval: { h: 'Pending Approval (Mode B)', sub: 'Review completed forms, resolve flagged answers, and grant explicit approval before Submit.' },
    submitted: { h: 'Successfully Submitted', sub: 'Only applications with verified portal confirmation appear here.' },
    failed: { h: 'Failed & Blocked Applications', sub: 'Review verification gates, login walls, or transient errors and retry safely.' },
  };

  const load = async () => {
    try {
      const res = await api.listApplications(statusFilter);
      setApps(res.items);
      if (selected) {
        const refreshed = res.items.find((a) => a.id === selected.id) || null;
        setSelected(refreshed);
      } else if (mode === 'approval' && res.items.length > 0) {
        selectApp(res.items[0]);
      }
    } catch (e) {
      onNotify(String(e), 'err');
    }
  };

  const selectApp = (a: ApplicationItem) => {
    setSelected(a);
    const map: Record<string, string> = {};
    (a.filled_fields || []).forEach((f) => {
      map[f.field_key] = String(f.value ?? '');
    });
    setDraftAnswers(map);
    setApprovedChecked(false);
  };

  useEffect(() => {
    setSelected(null);
    load();
  }, [mode]);

  const runAutofill = async (id: number) => {
    setBusyId(id);
    try {
      const updated = await api.runAutofill(id, { use_playwright: usePlaywright, headless: true });
      onNotify(
        `Autofill finished (${updated.status}): ${updated.filled_fields.length} fields analyzed, ${updated.flagged_questions.length} flagged.`
      );
      await load();
      if (updated.status === 'pending_approval') onNavigate('approval');
      else if (['failed', 'blocked_verification'].includes(updated.status)) onNavigate('failed');
    } catch (e) {
      onNotify(String(e), 'err');
    } finally {
      setBusyId(null);
    }
  };

  const saveDraftAnswers = async () => {
    if (!selected) return;
    setBusyId(selected.id);
    try {
      const payload = Object.entries(draftAnswers).map(([field_key, value]) => ({ field_key, value }));
      const updated = await api.updateAnswers(selected.id, payload);
      selectApp(updated);
      await load();
      onNotify('Draft answers saved and re-validated.');
    } catch (e) {
      onNotify(String(e), 'err');
    } finally {
      setBusyId(null);
    }
  };

  const submitApproved = async (dryRun: boolean) => {
    if (!selected) return;
    if (!approvedChecked) {
      onNotify('Please tick the explicit approval checkbox first.', 'err');
      return;
    }
    setBusyId(selected.id);
    try {
      const answers = Object.entries(draftAnswers).map(([field_key, value]) => ({ field_key, value }));
      const updated = await api.approveAndSubmit(selected.id, {
        explicit_approval: true,
        answers,
        headless: true,
        dry_run_preview_only: dryRun,
      });
      if (dryRun) {
        onNotify('Dry-run validation passed. NOT submitted to portal.');
        selectApp(updated);
      } else if (updated.status === 'submitted') {
        onNotify(`Confirmed submitted! ${updated.confirmation_text || ''}`);
        onNavigate('submitted');
      } else {
        onNotify(updated.error_message || `Ended with status: ${updated.status}`, 'err');
        onNavigate('failed');
      }
      await load();
    } catch (e) {
      onNotify(String(e), 'err');
    } finally {
      setBusyId(null);
    }
  };

  const retry = async (id: number) => {
    try {
      await api.retryApplication(id);
      onNotify('Moved back to Application Queue for safe retry.');
      await load();
    } catch (e) {
      onNotify(String(e), 'err');
    }
  };

  const remove = async (id: number) => {
    try {
      await api.deleteApplication(id);
      onNotify('Removed application record.');
      setSelected(null);
      await load();
    } catch (e) {
      onNotify(String(e), 'err');
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-xl font-semibold text-slate-900">{titles[mode].h}</h2>
          <p className="text-sm text-slate-500">{titles[mode].sub}</p>
        </div>
        {mode === 'queue' && (
          <label className="inline-flex items-center gap-2 rounded-lg border border-slate-200 bg-white px-3 py-2 text-xs font-medium text-slate-700">
            <input
              type="checkbox"
              checked={usePlaywright}
              onChange={(e) => setUsePlaywright(e.target.checked)}
            />
            Use live Playwright browser (screenshot + upload)
          </label>
        )}
      </div>

      {apps.length === 0 && (
        <div className="rounded-xl border border-slate-200 bg-white p-10 text-center text-sm text-slate-400">
          No applications in this stage right now.
        </div>
      )}

      {/* Pending Approval Split Studio */}
      {mode === 'approval' && apps.length > 0 && (
        <div className="grid grid-cols-1 gap-6 xl:grid-cols-12">
          <div className="space-y-2 xl:col-span-4">
            {apps.map((a) => (
              <button
                key={a.id}
                onClick={() => selectApp(a)}
                className={`w-full rounded-xl border p-4 text-left transition ${
                  selected?.id === a.id
                    ? 'border-indigo-500 bg-indigo-50/40 ring-1 ring-indigo-500'
                    : 'border-slate-200 bg-white hover:border-indigo-200'
                }`}
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="text-xs font-semibold uppercase text-indigo-600">{a.company_name}</span>
                  <StatusBadge status={a.status} />
                </div>
                <div className="mt-1 font-medium text-slate-900">{a.job_title}</div>
                <div className="mt-1 text-xs text-slate-500">
                  {a.filled_fields.length} fields · {a.flagged_questions.length} flagged · {a.validation_errors.length} validation issue(s)
                </div>
              </button>
            ))}
          </div>

          {selected && (
            <div className="space-y-5 rounded-xl border border-slate-200 bg-white p-6 shadow-sm xl:col-span-8">
              <div className="flex flex-wrap items-start justify-between gap-3 border-b border-slate-200 pb-4">
                <div>
                  <div className="text-xs font-semibold uppercase text-indigo-600">{selected.company_name}</div>
                  <h3 className="text-lg font-semibold text-slate-900">{selected.job_title}</h3>
                  <div className="mt-1 text-xs text-slate-500">
                    Variant: <code>{selected.form_variant}</code> · Resume: {selected.resume_filename || 'None attached'}
                  </div>
                </div>
                <a
                  href={selected.form_url}
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex items-center gap-1 rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
                >
                  <ExternalLink className="h-3.5 w-3.5" /> Open Portal Form
                </a>
              </div>

              {selected.error_message && (
                <div className="flex items-start gap-2 rounded-lg border border-amber-200 bg-amber-50 p-3 text-xs text-amber-800">
                  <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0" />
                  <span>{selected.error_message}</span>
                </div>
              )}

              {selected.validation_errors.length > 0 && (
                <div className="rounded-lg border border-rose-200 bg-rose-50 p-3">
                  <div className="flex items-center gap-2 text-xs font-semibold text-rose-800">
                    <AlertTriangle className="h-4 w-4" />
                    {selected.validation_errors.length} validation issue(s) must be resolved before Submit:
                  </div>
                  <ul className="mt-1.5 list-disc pl-5 text-xs text-rose-700">
                    {selected.validation_errors.map((e, i) => (
                      <li key={i}>{e.message}</li>
                    ))}
                  </ul>
                </div>
              )}

              {selected.screenshot_url && (
                <div>
                  <div className="mb-2 flex items-center gap-1.5 text-xs font-semibold text-slate-600">
                    <ImageIcon className="h-4 w-4" /> Captured Autofill Screenshot
                  </div>
                  <img
                    src={selected.screenshot_url}
                    alt="Autofilled form screenshot"
                    className="max-h-96 w-full rounded-lg border border-slate-200 object-contain bg-slate-50"
                  />
                </div>
              )}

              <div className="space-y-3">
                <div className="flex items-center justify-between">
                  <h4 className="text-sm font-semibold text-slate-800">Review & Edit Application Answers</h4>
                  <button
                    onClick={saveDraftAnswers}
                    disabled={busyId === selected.id}
                    className="rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
                  >
                    Save & Re-validate
                  </button>
                </div>
                {selected.filled_fields.map((f, idx) => (
                  <div
                    key={`${f.field_key}-${idx}`}
                    className={`rounded-lg border p-3 ${
                      f.needs_manual_review ? 'border-amber-300 bg-amber-50/40' : 'border-slate-200'
                    }`}
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <label className="text-xs font-medium text-slate-800">
                        {f.label} {f.required && <span className="text-rose-600">*</span>}
                      </label>
                      <span className="text-[11px] text-slate-500">
                        {f.source} ({Math.round((f.confidence || 0) * 100)}%)
                      </span>
                    </div>
                    {f.type === 'input_file' || f.type === 'file' ? (
                      <div className="mt-1.5 text-xs text-slate-600">
                        {f.file_attached ? `Attached: ${selected.resume_filename}` : 'No resume attached — upload in Resume Manager'}
                      </div>
                    ) : f.options && f.options.length > 0 ? (
                      <select
                        value={draftAnswers[f.field_key] ?? ''}
                        onChange={(e) => setDraftAnswers({ ...draftAnswers, [f.field_key]: e.target.value })}
                        className="mt-1.5 w-full rounded-md border border-slate-300 bg-white px-2.5 py-1.5 text-sm"
                      >
                        <option value="">— Select option —</option>
                        {f.options.map((opt) => (
                          <option key={opt} value={opt}>
                            {opt}
                          </option>
                        ))}
                      </select>
                    ) : f.type === 'textarea' ? (
                      <textarea
                        rows={2}
                        value={draftAnswers[f.field_key] ?? ''}
                        onChange={(e) => setDraftAnswers({ ...draftAnswers, [f.field_key]: e.target.value })}
                        className="mt-1.5 w-full rounded-md border border-slate-300 bg-white px-2.5 py-1.5 text-sm"
                      />
                    ) : (
                      <input
                        value={draftAnswers[f.field_key] ?? ''}
                        onChange={(e) => setDraftAnswers({ ...draftAnswers, [f.field_key]: e.target.value })}
                        className="mt-1.5 w-full rounded-md border border-slate-300 bg-white px-2.5 py-1.5 text-sm"
                      />
                    )}
                    {f.reason && <div className="mt-1 text-[11px] text-slate-500">{f.reason}</div>}
                  </div>
                ))}
              </div>

              <div className="rounded-xl border border-indigo-200 bg-indigo-50/50 p-4 space-y-3">
                <label className="flex items-start gap-2 text-sm text-slate-800">
                  <input
                    type="checkbox"
                    className="mt-1"
                    checked={approvedChecked}
                    onChange={(e) => setApprovedChecked(e.target.checked)}
                  />
                  <span>
                    I have reviewed every answer above for <strong>{selected.job_title}</strong> at <strong>{selected.company_name}</strong> and explicitly approve submission.
                  </span>
                </label>
                <div className="flex flex-wrap gap-2">
                  <button
                    onClick={() => submitApproved(true)}
                    disabled={!approvedChecked || busyId === selected.id}
                    className="rounded-lg border border-indigo-300 bg-white px-4 py-2 text-sm font-medium text-indigo-700 hover:bg-indigo-50 disabled:opacity-50"
                  >
                    Dry-Run Verify Only
                  </button>
                  <button
                    onClick={() => submitApproved(false)}
                    disabled={!approvedChecked || busyId === selected.id}
                    className="inline-flex items-center gap-2 rounded-lg bg-emerald-600 px-4 py-2 text-sm font-medium text-white shadow-sm hover:bg-emerald-700 disabled:opacity-50"
                  >
                    <Send className="h-4 w-4" />
                    {busyId === selected.id ? 'Submitting...' : 'Approve & Submit Application'}
                  </button>
                </div>
              </div>
            </div>
          )}
        </div>
      )}

      {/* Standard list view for Queue / Progress / Submitted / Failed */}
      {mode !== 'approval' && apps.length > 0 && (
        <div className="space-y-3">
          {apps.map((a) => (
            <div key={a.id} className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
              <div className="flex flex-wrap items-start justify-between gap-4">
                <div>
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="text-xs font-semibold uppercase text-indigo-600">{a.company_name}</span>
                    <StatusBadge status={a.status} />
                    <span className="text-xs text-slate-400">#{a.id}</span>
                  </div>
                  <h3 className="mt-1 font-semibold text-slate-900">{a.job_title}</h3>
                  <div className="mt-1 text-xs text-slate-500">
                    {a.job_location} · {a.work_mode} · Variant: {a.form_variant} · Retries: {a.retry_count}
                  </div>
                  {a.confirmation_text && (
                    <div className="mt-2 inline-flex items-center gap-1.5 rounded-lg bg-emerald-50 px-3 py-1.5 text-xs text-emerald-800">
                      <CheckCircle2 className="h-3.5 w-3.5" /> {a.confirmation_text}
                    </div>
                  )}
                  {a.error_message && (
                    <div className="mt-2 flex items-center gap-1.5 rounded-lg bg-rose-50 px-3 py-1.5 text-xs text-rose-700">
                      <ShieldAlert className="h-3.5 w-3.5" /> {a.error_category}: {a.error_message}
                    </div>
                  )}
                </div>

                <div className="flex flex-wrap items-center gap-2">
                  <a
                    href={a.form_url}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center gap-1 rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
                  >
                    <ExternalLink className="h-3.5 w-3.5" /> Portal
                  </a>
                  {mode === 'queue' && (
                    <button
                      onClick={() => runAutofill(a.id)}
                      disabled={busyId === a.id}
                      className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-600 px-3 py-1.5 text-xs font-medium text-white hover:bg-indigo-700 disabled:opacity-50"
                    >
                      <Play className="h-3.5 w-3.5" />
                      {busyId === a.id ? 'Filling...' : 'Run Mode A Autofill'}
                    </button>
                  )}
                  {mode === 'failed' && (
                    <button
                      onClick={() => retry(a.id)}
                      className="inline-flex items-center gap-1 rounded-lg border border-indigo-200 bg-indigo-50 px-3 py-1.5 text-xs font-medium text-indigo-700 hover:bg-indigo-100"
                    >
                      <RotateCcw className="h-3.5 w-3.5" /> Retry
                    </button>
                  )}
                  {mode !== 'submitted' && (
                    <button
                      onClick={() => remove(a.id)}
                      className="rounded-lg border border-slate-200 p-1.5 text-slate-400 hover:text-rose-600"
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  )}
                </div>
              </div>
              {(a.screenshot_url || a.submit_screenshot_url) && (
                <div className="mt-4 flex flex-wrap gap-3">
                  {a.screenshot_url && (
                    <a
                      href={a.screenshot_url}
                      target="_blank"
                      rel="noreferrer"
                      className="inline-flex items-center gap-1 text-xs font-medium text-indigo-600 hover:underline"
                    >
                      <ImageIcon className="h-3.5 w-3.5" /> View Autofill Screenshot
                    </a>
                  )}
                  {a.submit_screenshot_url && (
                    <a
                      href={a.submit_screenshot_url}
                      target="_blank"
                      rel="noreferrer"
                      className="inline-flex items-center gap-1 text-xs font-medium text-emerald-700 hover:underline"
                    >
                      <ImageIcon className="h-3.5 w-3.5" /> View Confirmation Screenshot
                    </a>
                  )}
                </div>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
