import { useEffect, useState } from 'react';
import { ExternalLink, RefreshCw, ShieldAlert, FileCheck, HelpCircle, CheckCircle2 } from 'lucide-react';
import { api } from '../api';
import type { CompanyItem } from '../types';
import { HostedBadge, StatusBadge } from './StatusBadge';

export function CompaniesSection({ onNotify }: { onNotify: (msg: string, type?: 'ok' | 'err') => void }) {
  const [companies, setCompanies] = useState<CompanyItem[]>([]);
  const [search, setSearch] = useState('');
  const [probingId, setProbingId] = useState<string | null>(null);
  const [probingAll, setProbingAll] = useState(false);

  const load = async () => {
    try {
      const res = await api.listCompanies();
      setCompanies(res.items);
    } catch (e) {
      onNotify(String(e), 'err');
    }
  };

  useEffect(() => {
    load();
  }, []);

  const probeOne = async (id: string) => {
    setProbingId(id);
    try {
      await api.probeCompany(id);
      await load();
      onNotify(`Re-probed ${id} portal live.`);
    } catch (e) {
      onNotify(String(e), 'err');
    } finally {
      setProbingId(null);
    }
  };

  const probeAll = async () => {
    setProbingAll(true);
    try {
      const res = await api.probeAllCompanies();
      await load();
      onNotify(`Probed ${res.probed} Greenhouse portals.`);
    } catch (e) {
      onNotify(String(e), 'err');
    } finally {
      setProbingAll(false);
    }
  };

  const toggle = async (c: CompanyItem) => {
    try {
      await api.toggleCompany(c.id, !c.adapter_enabled);
      await load();
    } catch (e) {
      onNotify(String(e), 'err');
    }
  };

  const filtered = companies.filter(
    (c) =>
      c.name.toLowerCase().includes(search.toLowerCase()) ||
      c.board_slug.toLowerCase().includes(search.toLowerCase()) ||
      c.hosted_type.toLowerCase().includes(search.toLowerCase())
  );

  const totalLive = companies.reduce((acc, c) => acc + c.live_job_count, 0);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-xl font-semibold text-slate-900">Company Portals ({companies.length})</h2>
          <p className="text-sm text-slate-500">
            30 independent Greenhouse adapters · {totalLive.toLocaleString()} live openings detected across accessible boards.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <input
            placeholder="Filter company or slug..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
          />
          <button
            onClick={probeAll}
            disabled={probingAll}
            className="inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700 disabled:opacity-50"
          >
            <RefreshCw className={`h-4 w-4 ${probingAll ? 'animate-spin' : ''}`} />
            {probingAll ? 'Probing 30 Portals...' : 'Probe All Live'}
          </button>
        </div>
      </div>

      <div className="overflow-x-auto rounded-xl border border-slate-200 bg-white shadow-sm">
        <table className="min-w-full divide-y divide-slate-200 text-sm">
          <thead className="bg-slate-50 text-left text-xs font-semibold uppercase tracking-wider text-slate-500">
            <tr>
              <th className="px-4 py-3">Company / Adapter Slug</th>
              <th className="px-4 py-3">ATS Variant</th>
              <th className="px-4 py-3">Classification</th>
              <th className="px-4 py-3 text-right">Live Jobs</th>
              <th className="px-4 py-3">Capabilities</th>
              <th className="px-4 py-3">Enabled</th>
              <th className="px-4 py-3 text-right">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {filtered.map((c) => (
              <tr key={c.id} className="hover:bg-slate-50/70">
                <td className="px-4 py-3">
                  <div className="font-medium text-slate-900">{c.name}</div>
                  <div className="flex flex-wrap items-center gap-1.5 text-xs text-slate-500">
                    <code className="rounded bg-slate-100 px-1.5 py-0.5 text-[11px]">{c.board_slug}</code>
                    {c.requested_slug !== c.board_slug && (
                      <span className="rounded bg-amber-50 px-1.5 py-0.5 text-[10px] text-amber-700 ring-1 ring-amber-200">
                        fixed from {c.requested_slug}
                      </span>
                    )}
                  </div>
                </td>
                <td className="px-4 py-3">
                  <HostedBadge hostedType={c.hosted_type} />
                </td>
                <td className="px-4 py-3">
                  <StatusBadge status={c.classification} />
                  {c.captcha_signals.length > 0 && (
                    <div className="mt-1 flex items-center gap-1 text-[11px] text-amber-700">
                      <ShieldAlert className="h-3 w-3" /> {c.captcha_signals.join(', ')}
                    </div>
                  )}
                </td>
                <td className="px-4 py-3 text-right font-semibold tabular-nums text-slate-800">
                  {c.live_job_count.toLocaleString()}
                </td>
                <td className="px-4 py-3">
                  <div className="flex flex-wrap gap-2 text-xs text-slate-600">
                    <span className="inline-flex items-center gap-1" title="No login required">
                      <CheckCircle2 className={`h-3.5 w-3.5 ${c.form_accessible_without_login ? 'text-emerald-600' : 'text-slate-300'}`} />
                      No login
                    </span>
                    <span className="inline-flex items-center gap-1" title="Resume upload">
                      <FileCheck className={`h-3.5 w-3.5 ${c.resume_upload_supported ? 'text-emerald-600' : 'text-slate-300'}`} />
                      Resume
                    </span>
                    <span className="inline-flex items-center gap-1" title="Custom questions">
                      <HelpCircle className="h-3.5 w-3.5 text-indigo-500" />
                      {c.custom_question_count} Qs
                    </span>
                  </div>
                </td>
                <td className="px-4 py-3">
                  <button
                    onClick={() => toggle(c)}
                    className={`rounded-full px-2.5 py-1 text-xs font-medium ${
                      c.adapter_enabled ? 'bg-emerald-50 text-emerald-700' : 'bg-slate-100 text-slate-500'
                    }`}
                  >
                    {c.adapter_enabled ? 'Active' : 'Paused'}
                  </button>
                </td>
                <td className="px-4 py-3 text-right">
                  <div className="inline-flex items-center gap-2">
                    <a
                      href={c.job_listing_url}
                      target="_blank"
                      rel="noreferrer"
                      className="rounded-md border border-slate-200 p-1.5 text-slate-600 hover:bg-slate-100"
                      title="Open Greenhouse Board"
                    >
                      <ExternalLink className="h-3.5 w-3.5" />
                    </a>
                    <button
                      onClick={() => probeOne(c.id)}
                      disabled={probingId === c.id}
                      className="inline-flex items-center gap-1 rounded-md border border-slate-200 px-2.5 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-100 disabled:opacity-50"
                    >
                      <RefreshCw className={`h-3 w-3 ${probingId === c.id ? 'animate-spin' : ''}`} />
                      Probe
                    </button>
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
