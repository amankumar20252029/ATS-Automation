import { useState, useEffect } from 'react';
import { Plus, Save, Trash2, AlertCircle, CheckCircle2 } from 'lucide-react';
import { api } from '../api';
import type { CandidateProfile, EducationItem, QuestionBankItem, ValidationIssue } from '../types';

const EMPTY_EDU: EducationItem = { degree: '', field: '', institution: '', graduation_year: '', gpa: '' };

export function ProfileSection({ onNotify }: { onNotify: (msg: string, type?: 'ok' | 'err') => void }) {
  const [profile, setProfile] = useState<CandidateProfile | null>(null);
  const [issues, setIssues] = useState<ValidationIssue[]>([]);
  const [skillsText, setSkillsText] = useState('');
  const [locsText, setLocsText] = useState('');
  const [qb, setQb] = useState<QuestionBankItem[]>([]);
  const [newQb, setNewQb] = useState({ category: 'motivation', question_pattern: '', approved_answer: '', notes: '' });
  const [saving, setSaving] = useState(false);

  const load = async () => {
    try {
      const [p, q] = await Promise.all([api.getProfile(), api.listQuestionBank()]);
      setProfile(p.profile);
      setIssues(p.validation_errors);
      setSkillsText((p.profile.skills || []).join(', '));
      setLocsText((p.profile.preferred_locations || []).join(', '));
      setQb(q.items);
    } catch (e) {
      onNotify(String(e), 'err');
    }
  };

  useEffect(() => {
    load();
  }, []);

  if (!profile) return <div className="p-6 text-sm text-slate-500">Loading candidate profile...</div>;

  const saveProfile = async () => {
    setSaving(true);
    try {
      const payload: CandidateProfile = {
        ...profile,
        skills: skillsText.split(',').map((s) => s.trim()).filter(Boolean),
        preferred_locations: locsText.split(',').map((s) => s.trim()).filter(Boolean),
      };
      const res = await api.updateProfile(payload);
      setProfile(res.profile);
      setIssues(res.validation_errors);
      onNotify(`Profile saved locally and ${res.jobs_rescored} job(s) rescored.`);
    } catch (e) {
      onNotify(String(e), 'err');
    } finally {
      setSaving(false);
    }
  };

  const toggleWorkMode = (mode: string) => {
    const cur = new Set(profile.preferred_work_modes || []);
    if (cur.has(mode)) cur.delete(mode);
    else cur.add(mode);
    setProfile({ ...profile, preferred_work_modes: Array.from(cur) });
  };

  const addQuestion = async () => {
    if (!newQb.question_pattern.trim() || !newQb.approved_answer.trim()) {
      onNotify('Enter both a question pattern and an approved answer.', 'err');
      return;
    }
    try {
      await api.createQuestionBank(newQb);
      setNewQb({ category: 'motivation', question_pattern: '', approved_answer: '', notes: '' });
      const q = await api.listQuestionBank();
      setQb(q.items);
      onNotify('Approved reusable answer added.');
    } catch (e) {
      onNotify(String(e), 'err');
    }
  };

  const deleteQb = async (id: number) => {
    try {
      await api.deleteQuestionBank(id);
      setQb((prev) => prev.filter((item) => item.id !== id));
      onNotify('Removed reusable answer.');
    } catch (e) {
      onNotify(String(e), 'err');
    }
  };

  const field = (label: string, key: keyof CandidateProfile, placeholder = '', type = 'text') => (
    <label className="block">
      <span className="text-xs font-medium text-slate-600">{label}</span>
      <input
        type={type}
        value={String(profile[key] || '')}
        placeholder={placeholder}
        onChange={(e) => setProfile({ ...profile, [key]: e.target.value })}
        className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-100"
      />
    </label>
  );

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-xl font-semibold text-slate-900">Candidate Master Profile</h2>
          <p className="text-sm text-slate-500">Saved locally in SQLite. Automation never fabricates missing fields.</p>
        </div>
        <button
          onClick={saveProfile}
          disabled={saving}
          className="inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white shadow-sm hover:bg-indigo-700 disabled:opacity-50"
        >
          <Save className="h-4 w-4" />
          {saving ? 'Saving...' : 'Save Profile'}
        </button>
      </div>

      {issues.length > 0 ? (
        <div className="rounded-xl border border-amber-200 bg-amber-50 p-4">
          <div className="flex items-center gap-2 text-sm font-medium text-amber-800">
            <AlertCircle className="h-4 w-4" />
            Profile fields needed before autofilling applications:
          </div>
          <ul className="mt-2 list-disc space-y-1 pl-6 text-xs text-amber-700">
            {issues.map((i, idx) => (
              <li key={idx}>{i.message}</li>
            ))}
          </ul>
        </div>
      ) : (
        <div className="flex items-center gap-2 rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-800">
          <CheckCircle2 className="h-4 w-4" />
          Core contact details validated and ready for autofill.
        </div>
      )}

      <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
        <h3 className="mb-4 text-sm font-semibold uppercase tracking-wide text-slate-500">Personal & Experience Details</h3>
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">
          {field('Full Name *', 'full_name', 'Jane Doe')}
          {field('Email *', 'email', 'jane@example.com', 'email')}
          {field('Phone Number', 'phone', '+91 9876543210', 'tel')}
          {field('Current Location', 'current_location', 'Bengaluru, India')}
          {field('Current Company', 'current_company', 'Acme Corp')}
          {field('Total Experience', 'total_experience', '4 years')}
          {field('Relevant Experience', 'relevant_experience', '3.5 years')}
          {field('Current Salary', 'current_salary', 'e.g. 24 LPA / $120k')}
          {field('Expected Salary', 'expected_salary', 'e.g. 32 LPA / $150k')}
          {field('Notice Period', 'notice_period', '30 days / Immediate')}
          {field('LinkedIn URL', 'linkedin_url', 'https://linkedin.com/in/...', 'url')}
          {field('GitHub URL', 'github_url', 'https://github.com/...', 'url')}
          {field('Portfolio URL', 'portfolio_url', 'https://...', 'url')}
          {field('Work Authorization', 'work_authorization', 'Yes / Citizen / Work Permit')}
          {field('Requires Visa Sponsorship?', 'requires_sponsorship', 'No / Yes')}
          {field('Willing to Relocate?', 'willing_to_relocate', 'Yes / No / Open to discussion')}
        </div>

        <div className="mt-4 grid grid-cols-1 gap-4 md:grid-cols-2">
          <label className="block">
            <span className="text-xs font-medium text-slate-600">Technical Skills (comma separated)</span>
            <input
              value={skillsText}
              onChange={(e) => setSkillsText(e.target.value)}
              placeholder="Python, React, TypeScript, Go, Kubernetes, SQL"
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-100"
            />
          </label>
          <label className="block">
            <span className="text-xs font-medium text-slate-600">Preferred Locations (comma separated)</span>
            <input
              value={locsText}
              onChange={(e) => setLocsText(e.target.value)}
              placeholder="Bengaluru, Hyderabad, Remote, San Francisco"
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-100"
            />
          </label>
        </div>

        <div className="mt-4">
          <span className="text-xs font-medium text-slate-600">Preferred Work Modes</span>
          <div className="mt-2 flex gap-2">
            {['remote', 'hybrid', 'onsite'].map((m) => {
              const active = (profile.preferred_work_modes || []).includes(m);
              return (
                <button
                  key={m}
                  type="button"
                  onClick={() => toggleWorkMode(m)}
                  className={`rounded-lg border px-3 py-1.5 text-xs font-medium capitalize ${
                    active ? 'border-indigo-600 bg-indigo-50 text-indigo-700' : 'border-slate-200 bg-white text-slate-600'
                  }`}
                >
                  {m}
                </button>
              );
            })}
          </div>
        </div>

        <label className="mt-4 block">
          <span className="text-xs font-medium text-slate-600">Professional Summary (used as draft for experience questions — flagged for review)</span>
          <textarea
            rows={3}
            value={profile.summary || ''}
            onChange={(e) => setProfile({ ...profile, summary: e.target.value })}
            placeholder="Concise factual summary of your experience and domain strengths..."
            className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-100"
          />
        </label>
      </div>

      {/* Education */}
      <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
        <div className="mb-3 flex items-center justify-between">
          <h3 className="text-sm font-semibold uppercase tracking-wide text-slate-500">Educational Qualifications</h3>
          <button
            type="button"
            onClick={() => setProfile({ ...profile, education: [...(profile.education || []), { ...EMPTY_EDU }] })}
            className="inline-flex items-center gap-1 rounded-lg border border-slate-300 px-3 py-1 text-xs font-medium text-slate-700 hover:bg-slate-50"
          >
            <Plus className="h-3.5 w-3.5" /> Add Education
          </button>
        </div>
        {(profile.education || []).length === 0 && (
          <p className="text-sm text-slate-400">No education entries added yet.</p>
        )}
        <div className="space-y-3">
          {(profile.education || []).map((edu, idx) => (
            <div key={idx} className="grid grid-cols-1 gap-3 rounded-lg border border-slate-100 bg-slate-50 p-3 md:grid-cols-6">
              {(['degree', 'field', 'institution', 'graduation_year', 'gpa'] as Array<keyof EducationItem>).map((k) => (
                <input
                  key={k}
                  placeholder={k.replace('_', ' ')}
                  value={edu[k]}
                  onChange={(e) => {
                    const next = [...profile.education];
                    next[idx] = { ...next[idx], [k]: e.target.value };
                    setProfile({ ...profile, education: next });
                  }}
                  className="rounded-md border border-slate-300 bg-white px-2.5 py-1.5 text-sm"
                />
              ))}
              <button
                type="button"
                onClick={() => setProfile({ ...profile, education: profile.education.filter((_, i) => i !== idx) })}
                className="inline-flex items-center justify-center rounded-md border border-rose-200 bg-white px-2 py-1.5 text-xs text-rose-600 hover:bg-rose-50"
              >
                <Trash2 className="h-3.5 w-3.5" />
              </button>
            </div>
          ))}
        </div>
      </div>

      {/* Approved Question Bank */}
      <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
        <h3 className="text-sm font-semibold uppercase tracking-wide text-slate-500">Approved Reusable Answers (Question Bank)</h3>
        <p className="mt-1 text-xs text-slate-500">
          Templates support placeholders: <code>{'{company}'}</code>, <code>{'{role}'}</code>, <code>{'{total_experience}'}</code>, <code>{'{notice_period}'}</code>, <code>{'{expected_salary}'}</code>.
        </p>

        <div className="mt-4 grid grid-cols-1 gap-3 rounded-lg border border-slate-200 bg-slate-50 p-4 md:grid-cols-4">
          <select
            value={newQb.category}
            onChange={(e) => setNewQb({ ...newQb, category: e.target.value })}
            className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
          >
            <option value="motivation">Motivation</option>
            <option value="experience">Experience</option>
            <option value="compensation">Compensation</option>
            <option value="logistics">Logistics / Relocation</option>
            <option value="referral">How did you hear</option>
            <option value="custom">Custom</option>
          </select>
          <input
            placeholder="Question pattern (e.g. why do you want to join)"
            value={newQb.question_pattern}
            onChange={(e) => setNewQb({ ...newQb, question_pattern: e.target.value })}
            className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm md:col-span-2"
          />
          <button
            type="button"
            onClick={addQuestion}
            className="inline-flex items-center justify-center gap-1 rounded-lg bg-slate-900 px-3 py-2 text-sm font-medium text-white hover:bg-slate-800"
          >
            <Plus className="h-4 w-4" /> Add Answer
          </button>
          <textarea
            rows={2}
            placeholder="Approved factual answer..."
            value={newQb.approved_answer}
            onChange={(e) => setNewQb({ ...newQb, approved_answer: e.target.value })}
            className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm md:col-span-4"
          />
        </div>

        <div className="mt-4 divide-y divide-slate-100">
          {qb.length === 0 && <p className="py-3 text-sm text-slate-400">No reusable answers saved yet.</p>}
          {qb.map((item) => (
            <div key={item.id} className="flex items-start justify-between gap-4 py-3">
              <div>
                <div className="flex items-center gap-2">
                  <span className="badge bg-indigo-50 text-indigo-700">{item.category}</span>
                  <span className="text-sm font-medium text-slate-800">{item.question_pattern}</span>
                </div>
                <p className="mt-1 text-sm text-slate-600">{item.approved_answer}</p>
              </div>
              <button onClick={() => deleteQb(item.id)} className="text-rose-500 hover:text-rose-700">
                <Trash2 className="h-4 w-4" />
              </button>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
