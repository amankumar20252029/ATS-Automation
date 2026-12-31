import { useEffect, useState } from 'react';
import { CheckCircle2, Download, FileText, Trash2, Upload } from 'lucide-react';
import { api } from '../api';
import type { ResumeItem } from '../types';

export function ResumeSection({ onNotify }: { onNotify: (msg: string, type?: 'ok' | 'err') => void }) {
  const [resumes, setResumes] = useState<ResumeItem[]>([]);
  const [uploading, setUploading] = useState(false);

  const load = async () => {
    try {
      const res = await api.listResumes();
      setResumes(res.items);
    } catch (e) {
      onNotify(String(e), 'err');
    }
  };

  useEffect(() => {
    load();
  }, []);

  const handleUpload = async (file?: File) => {
    if (!file) return;
    setUploading(true);
    try {
      await api.uploadResume(file);
      await load();
      onNotify(`Uploaded resume "${file.name}".`);
    } catch (e) {
      onNotify(String(e), 'err');
    } finally {
      setUploading(false);
    }
  };

  const activate = async (id: number) => {
    try {
      await api.activateResume(id);
      await load();
      onNotify('Active resume updated.');
    } catch (e) {
      onNotify(String(e), 'err');
    }
  };

  const remove = async (id: number) => {
    try {
      await api.deleteResume(id);
      await load();
      onNotify('Resume removed.');
    } catch (e) {
      onNotify(String(e), 'err');
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-semibold text-slate-900">Resume Manager</h2>
        <p className="text-sm text-slate-500">Local secure storage (PDF, DOC, DOCX up to 10 MB). Active resume is attached during autofill.</p>
      </div>

      <label className="flex cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed border-slate-300 bg-white p-10 text-center transition hover:border-indigo-400 hover:bg-indigo-50/30">
        <Upload className="h-8 w-8 text-indigo-500" />
        <span className="mt-2 text-sm font-medium text-slate-800">
          {uploading ? 'Uploading...' : 'Click to upload resume PDF, DOC, or DOCX'}
        </span>
        <span className="mt-1 text-xs text-slate-500">Stored locally with randomized UUID filename & SHA-256 verification</span>
        <input
          type="file"
          accept=".pdf,.doc,.docx"
          className="hidden"
          disabled={uploading}
          onChange={(e) => handleUpload(e.target.files?.[0])}
        />
      </label>

      <div className="space-y-4">
        {resumes.length === 0 && (
          <div className="rounded-xl border border-slate-200 bg-white p-6 text-center text-sm text-slate-400">
            No resumes uploaded yet.
          </div>
        )}
        {resumes.map((r) => (
          <div key={r.id} className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div className="flex items-center gap-3">
                <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-indigo-50 text-indigo-600">
                  <FileText className="h-5 w-5" />
                </div>
                <div>
                  <div className="flex items-center gap-2">
                    <span className="font-medium text-slate-900">{r.original_filename}</span>
                    {Boolean(r.is_active) && (
                      <span className="badge bg-emerald-50 text-emerald-700 ring-1 ring-emerald-200">
                        <CheckCircle2 className="h-3 w-3" /> Active
                      </span>
                    )}
                  </div>
                  <div className="text-xs text-slate-500">
                    {(r.size_bytes / 1024).toFixed(1)} KB · {r.extension.toUpperCase()} · SHA-256: {r.sha256.slice(0, 12)}...
                  </div>
                </div>
              </div>
              <div className="flex items-center gap-2">
                {!r.is_active && (
                  <button
                    onClick={() => activate(r.id)}
                    className="rounded-lg border border-indigo-200 bg-indigo-50 px-3 py-1.5 text-xs font-medium text-indigo-700 hover:bg-indigo-100"
                  >
                    Set Active
                  </button>
                )}
                <a
                  href={`/api/resumes/${r.id}/download`}
                  className="inline-flex items-center gap-1 rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
                >
                  <Download className="h-3.5 w-3.5" /> Download
                </a>
                <button
                  onClick={() => remove(r.id)}
                  className="inline-flex items-center gap-1 rounded-lg border border-rose-200 px-3 py-1.5 text-xs font-medium text-rose-600 hover:bg-rose-50"
                >
                  <Trash2 className="h-3.5 w-3.5" /> Delete
                </button>
              </div>
            </div>
            {r.parsed_text_preview && (
              <pre className="mt-4 max-h-36 overflow-auto rounded-lg bg-slate-50 p-3 text-xs text-slate-600 whitespace-pre-wrap">
                {r.parsed_text_preview}
              </pre>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}
