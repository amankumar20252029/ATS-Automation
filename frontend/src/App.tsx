import { useEffect, useState } from 'react';
import {
  Activity,
  AlertOctagon,
  Briefcase,
  Building2,
  CheckCircle2,
  ClipboardCheck,
  FileText,
  History,
  LayoutDashboard,
  ListChecks,
  Search,
  Sparkles,
  User,
} from 'lucide-react';
import { api } from './api';
import { ApplicationsSection } from './components/ApplicationsSection';
import { CompaniesSection } from './components/CompaniesSection';
import { HistorySection } from './components/HistorySection';
import { JobsSection } from './components/JobsSection';
import { ProfileSection } from './components/ProfileSection';
import { ResumeSection } from './components/ResumeSection';
import { HostedBadge, StatusBadge } from './components/StatusBadge';
import type { DashboardResponse, NavSection } from './types';

const NAV_ITEMS: Array<{ id: NavSection; label: string; icon: typeof LayoutDashboard }> = [
  { id: 'overview', label: 'Overview', icon: LayoutDashboard },
  { id: 'profile', label: 'Candidate Profile', icon: User },
  { id: 'resumes', label: 'Resume Manager', icon: FileText },
  { id: 'companies', label: 'Company Portals', icon: Building2 },
  { id: 'discovery', label: 'Job Discovery', icon: Search },
  { id: 'matching', label: 'Matching Jobs', icon: Sparkles },
  { id: 'queue', label: 'Application Queue', icon: ListChecks },
  { id: 'progress', label: 'Autofill Progress', icon: Activity },
  { id: 'approval', label: 'Pending Approval', icon: ClipboardCheck },
  { id: 'submitted', label: 'Successfully Submitted', icon: CheckCircle2 },
  { id: 'failed', label: 'Failed Applications', icon: AlertOctagon },
  { id: 'history', label: 'Application History', icon: History },
];

export default function App() {
  const [section, setSection] = useState<NavSection>('overview');
  const [stats, setStats] = useState<DashboardResponse | null>(null);
  const [playwrightOk, setPlaywrightOk] = useState<boolean | null>(null);
  const [toast, setToast] = useState<{ msg: string; type: 'ok' | 'err' } | null>(null);

  const notify = (msg: string, type: 'ok' | 'err' = 'ok') => {
    setToast({ msg, type });
    window.setTimeout(() => setToast(null), 5000);
  };

  const refreshStats = () => {
    api.dashboardStats().then(setStats).catch(() => {});
    api.health().then((h) => setPlaywrightOk(h.playwright_package_installed)).catch(() => {});
  };

  useEffect(() => {
    refreshStats();
  }, [section]);

  const s = stats?.summary;

  return (
    <div className="flex min-h-screen bg-slate-50">
      {/* Sidebar */}
      <aside className="sticky top-0 flex h-screen w-64 shrink-0 flex-col border-r border-slate-200 bg-white">
        <div className="flex items-center gap-2.5 border-b border-slate-200 px-5 py-4">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-indigo-600 text-white shadow-sm">
            <Briefcase className="h-5 w-5" />
          </div>
          <div>
            <div className="text-sm font-bold text-slate-900">Greenhouse ATS</div>
            <div className="text-[11px] text-slate-500">30-Company Automation</div>
          </div>
        </div>

        <nav className="flex-1 overflow-y-auto px-3 py-3 space-y-0.5">
          {NAV_ITEMS.map(({ id, label, icon: Icon }) => {
            const active = section === id;
            const badge =
              id === 'approval' && s?.pending_approval
                ? s.pending_approval
                : id === 'queue' && s?.queued
                ? s.queued
                : id === 'failed' && s?.failed
                ? s.failed
                : undefined;
            return (
              <button
                key={id}
                onClick={() => setSection(id)}
                className={`flex w-full items-center justify-between rounded-lg px-3 py-2 text-left text-sm font-medium transition ${
                  active ? 'bg-indigo-50 text-indigo-700' : 'text-slate-600 hover:bg-slate-100 hover:text-slate-900'
                }`}
              >
                <span className="flex items-center gap-2.5">
                  <Icon className="h-4 w-4" />
                  {label}
                </span>
                {badge !== undefined && badge > 0 && (
                  <span className="rounded-full bg-indigo-600 px-2 py-0.5 text-[10px] font-semibold text-white">
                    {badge}
                  </span>
                )}
              </button>
            );
          })}
        </nav>

        <div className="border-t border-slate-200 px-4 py-3 text-[11px] text-slate-500">
          <div className="flex items-center gap-1.5">
            <span className={`h-2 w-2 rounded-full ${playwrightOk ? 'bg-emerald-500' : 'bg-amber-400'}`} />
            {playwrightOk ? 'Playwright package ready' : 'Playwright optional / not installed'}
          </div>
          <div className="mt-1">Human-controlled submission</div>
        </div>
      </aside>

      {/* Main Content */}
      <main className="flex-1 overflow-y-auto p-6 lg:p-8">
        {toast && (
          <div
            className={`fixed bottom-5 right-5 z-50 max-w-md rounded-xl border px-4 py-3 text-sm font-medium shadow-lg ${
              toast.type === 'err'
                ? 'border-rose-200 bg-rose-50 text-rose-800'
                : 'border-emerald-200 bg-emerald-50 text-emerald-800'
            }`}
          >
            {toast.msg}
          </div>
        )}

        {section === 'overview' && (
          <div className="space-y-6">
            <div>
              <h1 className="text-2xl font-bold text-slate-900">Dashboard Overview</h1>
              <p className="text-sm text-slate-500">
                Centralized Greenhouse automation across 30 verified company portals with candidate-controlled submission.
              </p>
            </div>

            <div className="grid grid-cols-2 gap-4 md:grid-cols-4 xl:grid-cols-7">
              {[
                { label: 'Companies', val: s?.companies ?? 30, sub: `${s?.companies_no_login ?? 0} no-login`, color: 'text-slate-900' },
                { label: 'Live Openings', val: (s?.live_openings ?? 0).toLocaleString(), sub: 'across boards', color: 'text-indigo-700' },
                { label: 'Jobs Discovered', val: s?.jobs_discovered ?? 0, sub: 'stored locally', color: 'text-slate-900' },
                { label: 'Jobs Shortlisted', val: s?.jobs_shortlisted ?? 0, sub: 'selected', color: 'text-sky-700' },
                { label: 'Forms Completed', val: s?.forms_completed ?? 0, sub: 'autofilled', color: 'text-indigo-700' },
                { label: 'Pending Approval', val: s?.pending_approval ?? 0, sub: 'awaiting review', color: 'text-amber-600' },
                { label: 'Submitted', val: s?.submitted ?? 0, sub: `${s?.failed ?? 0} failed`, color: 'text-emerald-600' },
              ].map((card) => (
                <div key={card.label} className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
                  <div className="text-xs font-medium text-slate-500">{card.label}</div>
                  <div className={`mt-1 text-2xl font-bold tabular-nums ${card.color}`}>{card.val}</div>
                  <div className="mt-0.5 text-[11px] text-slate-400">{card.sub}</div>
                </div>
              ))}
            </div>

            <div className="overflow-x-auto rounded-xl border border-slate-200 bg-white shadow-sm">
              <div className="flex items-center justify-between border-b border-slate-200 px-5 py-3">
                <h2 className="text-sm font-semibold text-slate-900">Company-wise Statistics (30 Portals)</h2>
                <button onClick={() => setSection('discovery')} className="text-xs font-medium text-indigo-600 hover:underline">
                  Run Job Discovery →
                </button>
              </div>
              <table className="min-w-full divide-y divide-slate-200 text-sm">
                <thead className="bg-slate-50 text-left text-xs font-semibold uppercase text-slate-500">
                  <tr>
                    <th className="px-4 py-2.5">Company</th>
                    <th className="px-4 py-2.5">Variant</th>
                    <th className="px-4 py-2.5">Status</th>
                    <th className="px-4 py-2.5 text-right">Live</th>
                    <th className="px-4 py-2.5 text-right">Discovered</th>
                    <th className="px-4 py-2.5 text-right">Shortlisted</th>
                    <th className="px-4 py-2.5 text-right">Completed</th>
                    <th className="px-4 py-2.5 text-right">Pending</th>
                    <th className="px-4 py-2.5 text-right">Submitted</th>
                    <th className="px-4 py-2.5 text-right">Failed</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {(stats?.company_breakdown || []).map((c) => (
                    <tr key={c.id} className="hover:bg-slate-50">
                      <td className="px-4 py-2.5 font-medium text-slate-900">{c.name}</td>
                      <td className="px-4 py-2.5"><HostedBadge hostedType={c.hosted_type} /></td>
                      <td className="px-4 py-2.5"><StatusBadge status={c.classification} /></td>
                      <td className="px-4 py-2.5 text-right tabular-nums text-slate-600">{c.live_job_count}</td>
                      <td className="px-4 py-2.5 text-right tabular-nums">{c.jobs_discovered}</td>
                      <td className="px-4 py-2.5 text-right tabular-nums">{c.jobs_shortlisted}</td>
                      <td className="px-4 py-2.5 text-right tabular-nums">{c.forms_completed}</td>
                      <td className="px-4 py-2.5 text-right tabular-nums text-amber-600">{c.pending_approval}</td>
                      <td className="px-4 py-2.5 text-right tabular-nums text-emerald-600">{c.submitted}</td>
                      <td className="px-4 py-2.5 text-right tabular-nums text-rose-600">{c.failed}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {section === 'profile' && <ProfileSection onNotify={notify} />}
        {section === 'resumes' && <ResumeSection onNotify={notify} />}
        {section === 'companies' && <CompaniesSection onNotify={notify} />}
        {section === 'discovery' && <JobsSection mode="discovery" onNotify={notify} onNavigate={setSection} />}
        {section === 'matching' && <JobsSection mode="matching" onNotify={notify} onNavigate={setSection} />}
        {section === 'queue' && <ApplicationsSection mode="queue" onNotify={notify} onNavigate={setSection} />}
        {section === 'progress' && <ApplicationsSection mode="progress" onNotify={notify} onNavigate={setSection} />}
        {section === 'approval' && <ApplicationsSection mode="approval" onNotify={notify} onNavigate={setSection} />}
        {section === 'submitted' && <ApplicationsSection mode="submitted" onNotify={notify} onNavigate={setSection} />}
        {section === 'failed' && <ApplicationsSection mode="failed" onNotify={notify} onNavigate={setSection} />}
        {section === 'history' && <HistorySection />}
      </main>
    </div>
  );
}
