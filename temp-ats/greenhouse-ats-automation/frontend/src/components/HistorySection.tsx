import { useEffect, useState } from 'react';
import { RefreshCw } from 'lucide-react';
import { api } from '../api';
import type { ApplicationEvent } from '../types';
import { StatusBadge } from './StatusBadge';

export function HistorySection() {
  const [events, setEvents] = useState<ApplicationEvent[]>([]);
  const [logs, setLogs] = useState<Array<Record<string, unknown>>>([]);
  const [tab, setTab] = useState<'events' | 'logs'>('events');

  const load = async () => {
    const [h, l] = await Promise.all([api.history(150), api.logs(100)]);
    setEvents(h.items);
    setLogs(l.items);
  };

  useEffect(() => {
    load().catch(() => {});
  }, []);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-xl font-semibold text-slate-900">Application History & Logs</h2>
          <p className="text-sm text-slate-500">Immutable record of every autofill attempt, validation check, approval, and error.</p>
        </div>
        <div className="flex items-center gap-2">
          <button
            onClick={() => setTab('events')}
            className={`rounded-lg px-3 py-1.5 text-xs font-medium ${tab === 'events' ? 'bg-slate-900 text-white' : 'bg-white border border-slate-200 text-slate-700'}`}
          >
            Attempt Events ({events.length})
          </button>
          <button
            onClick={() => setTab('logs')}
            className={`rounded-lg px-3 py-1.5 text-xs font-medium ${tab === 'logs' ? 'bg-slate-900 text-white' : 'bg-white border border-slate-200 text-slate-700'}`}
          >
            Structured Logs ({logs.length})
          </button>
          <button
            onClick={() => load()}
            className="inline-flex items-center gap-1 rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-700"
          >
            <RefreshCw className="h-3.5 w-3.5" /> Refresh
          </button>
        </div>
      </div>

      {tab === 'events' ? (
        <div className="overflow-x-auto rounded-xl border border-slate-200 bg-white shadow-sm">
          <table className="min-w-full divide-y divide-slate-200 text-sm">
            <thead className="bg-slate-50 text-left text-xs font-semibold uppercase text-slate-500">
              <tr>
                <th className="px-4 py-3">Time</th>
                <th className="px-4 py-3">Company / Role</th>
                <th className="px-4 py-3">Event</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3">Message</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {events.length === 0 && (
                <tr>
                  <td colSpan={5} className="px-4 py-8 text-center text-slate-400">
                    No application events recorded yet.
                  </td>
                </tr>
              )}
              {events.map((e) => (
                <tr key={e.id}>
                  <td className="whitespace-nowrap px-4 py-3 text-xs text-slate-500">
                    {new Date(e.created_at).toLocaleString()}
                  </td>
                  <td className="px-4 py-3">
                    <div className="font-medium text-slate-900">{e.company_name}</div>
                    <div className="text-xs text-slate-500">{e.job_title}</div>
                  </td>
                  <td className="px-4 py-3 text-xs font-mono text-slate-600">{e.event_type}</td>
                  <td className="px-4 py-3">
                    <StatusBadge status={e.status} />
                  </td>
                  <td className="px-4 py-3 text-xs text-slate-700">{e.message}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : (
        <pre className="max-h-[600px] overflow-auto rounded-xl border border-slate-200 bg-slate-950 p-4 text-xs text-slate-200">
          {logs.length === 0 ? 'No structured logs yet.' : logs.map((l) => JSON.stringify(l)).join('\n')}
        </pre>
      )}
    </div>
  );
}
