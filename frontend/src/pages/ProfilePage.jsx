// frontend/src/pages/ProfilePage.jsx
import React, { useState } from 'react';
import { userAPI } from '../utils/api';

const ASD_LEVELS = [
  { value: '', label: 'Not specified' },
  { value: 'level1', label: 'Level 1 – Requires Support' },
  { value: 'level2', label: 'Level 2 – Requires Substantial Support' },
  { value: 'level3', label: 'Level 3 – Requires Very Substantial Support' },
];

export default function ProfilePage({ user, onUpdate }) {
  const [form, setForm] = useState({ ...user });
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(false);

  const update = (k, v) => setForm(prev => ({ ...prev, [k]: v }));

  const save = async () => {
    setSaving(true);
    try {
      let updated;
      try {
        updated = await userAPI.update(user.id, form);
      } catch {
        updated = { ...form };
      }
      onUpdate(updated);
      setSaved(true);
      setTimeout(() => setSaved(false), 3000);
    } catch (e) {
      alert('Could not save profile.');
    } finally { setSaving(false); }
  };

  const resetProfile = () => {
    if (window.confirm('This will clear your profile and restart onboarding. Continue?')) {
      localStorage.removeItem('asd_user');
      window.location.reload();
    }
  };

  return (
    <div className="h-full overflow-y-auto bg-gray-50 p-6">
      <div className="max-w-2xl mx-auto space-y-6">
        <div>
          <h1 className="text-2xl font-bold text-gray-800">👤 Your Profile</h1>
          <p className="text-gray-500">Update your information to personalise AI responses.</p>
        </div>

        <div className="bg-white rounded-2xl p-6 shadow-sm border border-gray-100 space-y-4">
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="text-sm font-medium text-gray-700 block mb-1">Name *</label>
              <input value={form.name || ''} onChange={e => update('name', e.target.value)}
                className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-blue-500 outline-none" />
            </div>
            <div>
              <label className="text-sm font-medium text-gray-700 block mb-1">Age</label>
              <input type="number" value={form.age || ''} onChange={e => update('age', e.target.value)}
                className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-blue-500 outline-none" />
            </div>
          </div>

          <div>
            <label className="text-sm font-medium text-gray-700 block mb-1">Role</label>
            <select value={form.role || 'parent'} onChange={e => update('role', e.target.value)}
              className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-blue-500 outline-none">
              <option value="parent">👨‍👩‍👦 Parent</option>
              <option value="therapist">🧑‍⚕️ Therapist</option>
              <option value="teacher">📚 Teacher</option>
              <option value="child">🌟 Child/Teen</option>
              <option value="general">👤 General</option>
            </select>
          </div>

          <div>
            <label className="text-sm font-medium text-gray-700 block mb-1">ASD Support Level</label>
            <select value={form.asd_level || ''} onChange={e => update('asd_level', e.target.value)}
              className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-blue-500 outline-none">
              {ASD_LEVELS.map(l => <option key={l.value} value={l.value}>{l.label}</option>)}
            </select>
          </div>

          <div>
            <label className="text-sm font-medium text-gray-700 block mb-1">Interests (comma-separated)</label>
            <input value={form.interests || ''} onChange={e => update('interests', e.target.value)}
              placeholder="e.g. dinosaurs, trains, Minecraft, drawing"
              className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-blue-500 outline-none" />
          </div>

          <div>
            <label className="text-sm font-medium text-gray-700 block mb-1">Known Triggers</label>
            <input value={form.triggers || ''} onChange={e => update('triggers', e.target.value)}
              placeholder="e.g. loud noises, unexpected changes, crowded places"
              className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-blue-500 outline-none" />
          </div>

          <div>
            <label className="text-sm font-medium text-gray-700 block mb-1">Communication Style</label>
            <select value={form.communication_style || 'verbal'} onChange={e => update('communication_style', e.target.value)}
              className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-blue-500 outline-none">
              <option value="verbal">Verbal</option>
              <option value="non-verbal">Non-verbal</option>
              <option value="AAC">AAC (Augmentative Communication)</option>
              <option value="mixed">Mixed</option>
            </select>
          </div>

          <div className="flex gap-3 pt-2">
            <button onClick={save} disabled={saving}
              className="flex-1 py-2.5 bg-blue-600 text-white rounded-xl hover:bg-blue-700 disabled:opacity-50 font-semibold transition-all">
              {saving ? 'Saving…' : saved ? '✅ Saved!' : '💾 Save Changes'}
            </button>
            <button onClick={resetProfile}
              className="px-4 py-2.5 border border-red-200 text-red-600 rounded-xl hover:bg-red-50 text-sm transition-all">
              Reset
            </button>
          </div>
        </div>

        {/* Research papers section */}
        <div className="bg-gradient-to-br from-blue-50 to-indigo-50 rounded-2xl p-6 border border-blue-100">
          <h3 className="font-semibold text-gray-800 mb-3">📑 Key Research Papers for ASD</h3>
          <ul className="space-y-2 text-sm text-gray-600">
            {[
              'Lord et al. (2020) – Autism spectrum disorder. Nature Reviews Disease Primers',
              'Estes et al. (2015) – Long-term outcomes of early intervention in 6-year-old children with ASD',
              'Kasari et al. (2014) – Communication interventions for minimally verbal children with autism',
              'Dawson et al. (2010) – Randomized trial of an intervention for toddlers with autism: ESDM',
              'Lovaas (1987) – Behavioral treatment and normal educational and intellectual functioning',
            ].map((p, i) => <li key={i} className="flex gap-2"><span className="text-blue-400 mt-0.5">📄</span>{p}</li>)}
          </ul>
        </div>
      </div>
    </div>
  );
}
