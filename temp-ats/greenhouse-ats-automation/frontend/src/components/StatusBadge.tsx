export function StatusBadge({ status }: { status: string }) {
  const s = (status || '').toLowerCase();
  let cls = 'bg-slate-100 text-slate-700';
  if (['submitted', 'accessible_no_login', 'shortlisted', 'ok'].includes(s)) {
    cls = 'bg-emerald-50 text-emerald-700 ring-1 ring-emerald-200';
  } else if (['pending_approval', 'accessible_with_verification', 'hybrid'].includes(s)) {
    cls = 'bg-amber-50 text-amber-700 ring-1 ring-amber-200';
  } else if (['failed', 'blocked_verification', 'login_required', 'board_not_accessible'].includes(s)) {
    cls = 'bg-rose-50 text-rose-700 ring-1 ring-rose-200';
  } else if (['queued', 'filling', 'autofilled', 'remote', 'applied'].includes(s)) {
    cls = 'bg-indigo-50 text-indigo-700 ring-1 ring-indigo-200';
  }
  return <span className={`badge ${cls}`}>{status.replace(/_/g, ' ')}</span>;
}

export function HostedBadge({ hostedType }: { hostedType: string }) {
  const map: Record<string, string> = {
    'job-boards.greenhouse.io': 'bg-sky-50 text-sky-700 ring-1 ring-sky-200',
    'boards.greenhouse.io': 'bg-violet-50 text-violet-700 ring-1 ring-violet-200',
    embedded_gh_jid: 'bg-teal-50 text-teal-700 ring-1 ring-teal-200',
    custom_domain: 'bg-orange-50 text-orange-700 ring-1 ring-orange-200',
  };
  return (
    <span className={`badge ${map[hostedType] || 'bg-slate-100 text-slate-600'}`}>
      {hostedType}
    </span>
  );
}
