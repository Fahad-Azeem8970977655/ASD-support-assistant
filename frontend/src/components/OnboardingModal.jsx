// frontend/src/components/OnboardingModal.jsx
import React, { useState } from 'react';
import { userAPI } from '../utils/api';

const ROLES = [
  { value: 'parent',    emoji: '👨‍👩‍👦', label: 'Parent',     desc: 'I care for an autistic child' },
  { value: 'therapist', emoji: '🧑‍⚕️', label: 'Therapist',  desc: 'I provide clinical support' },
  { value: 'teacher',   emoji: '📚',   label: 'Teacher',    desc: 'I support students in school' },
  { value: 'child',     emoji: '🌟',   label: 'Child/Teen', desc: 'I want help for myself' },
];

const ASD_LEVELS = [
  { value: 'level1', label: 'Level 1 – Requires Support' },
  { value: 'level2', label: 'Level 2 – Requires Substantial Support' },
  { value: 'level3', label: 'Level 3 – Requires Very Substantial Support' },
];

export default function OnboardingModal({ onComplete }) {
  const [step, setStep] = useState(1);
  const [loading, setLoading] = useState(false);
  const [form, setForm] = useState({
    name: '', role: '', age: '', asd_level: '',
    interests: '', triggers: '', communication_style: 'verbal',
  });

  const update = (field, value) => setForm(prev => ({ ...prev, [field]: value }));

  const handleSubmit = async () => {
    setLoading(true);
    try {
      const payload = {
        name: form.name,
        role: form.role,
        age: form.age ? parseInt(form.age) : null,
        asd_level: form.asd_level || null,
        interests: form.interests || null,
        triggers: form.triggers || null,
        communication_style: form.communication_style,
      };

      let user;
      try {
        user = await userAPI.create(payload);
      } catch {
        // Backend not available – use local profile
        user = { ...payload, id: Date.now() };
      }
      onComplete(user);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="fixed inset-0 bg-black/60 z-50 flex items-center justify-center p-4">
      <div className="bg-white rounded-2xl shadow-2xl w-full max-w-lg overflow-hidden">
        {/* Progress bar */}
        <div className="h-1.5 bg-gray-100">
          <div
            className="h-full bg-blue-500 transition-all duration-500"
            style={{ width: `${(step / 3) * 100}%` }}
          />
        </div>

        <div className="p-8">
          {/* Step 1 – Role selection */}
          {step === 1 && (
            <div>
              <h2 className="text-2xl font-bold text-gray-800 mb-1">Welcome to ASD Assistant 🌟</h2>
              <p className="text-gray-500 mb-6">Who are you? This helps us personalise your experience.</p>
              <div className="grid grid-cols-2 gap-3">
                {ROLES.map(r => (
                  <button
                    key={r.value}
                    onClick={() => { update('role', r.value); setStep(2); }}
                    className={`p-4 rounded-xl border-2 text-left transition-all hover:shadow-md
                      ${form.role === r.value ? 'border-blue-500 bg-blue-50' : 'border-gray-200 hover:border-blue-300'}`}
                  >
                    <div className="text-3xl mb-2">{r.emoji}</div>
                    <div className="font-semibold text-gray-800">{r.label}</div>
                    <div className="text-xs text-gray-500 mt-1">{r.desc}</div>
                  </button>
                ))}
              </div>
            </div>
          )}

          {/* Step 2 – Basic info */}
          {step === 2 && (
            <div>
              <h2 className="text-2xl font-bold text-gray-800 mb-1">Tell us about yourself</h2>
              <p className="text-gray-500 mb-6">This information helps personalise responses.</p>
              <div className="space-y-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">
                    {form.role === 'child' ? 'Your name' : 'Your name'} *
                  </label>
                  <input
                    type="text"
                    value={form.name}
                    onChange={e => update('name', e.target.value)}
                    placeholder="Enter name"
                    className="w-full border border-gray-300 rounded-lg px-3 py-2 focus:ring-2 focus:ring-blue-500 outline-none"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Age</label>
                  <input
                    type="number"
                    value={form.age}
                    onChange={e => update('age', e.target.value)}
                    placeholder="Age in years"
                    className="w-full border border-gray-300 rounded-lg px-3 py-2 focus:ring-2 focus:ring-blue-500 outline-none"
                  />
                </div>
                {(form.role === 'parent' || form.role === 'therapist') && (
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">Child's ASD Support Level</label>
                    <select
                      value={form.asd_level}
                      onChange={e => update('asd_level', e.target.value)}
                      className="w-full border border-gray-300 rounded-lg px-3 py-2 focus:ring-2 focus:ring-blue-500 outline-none"
                    >
                      <option value="">Select level</option>
                      {ASD_LEVELS.map(l => <option key={l.value} value={l.value}>{l.label}</option>)}
                    </select>
                  </div>
                )}
                <div className="flex gap-3 pt-2">
                  <button onClick={() => setStep(1)} className="flex-1 px-4 py-2 border border-gray-300 rounded-lg text-gray-600 hover:bg-gray-50">
                    Back
                  </button>
                  <button
                    onClick={() => form.name ? setStep(3) : null}
                    disabled={!form.name}
                    className="flex-1 px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:opacity-50 font-medium"
                  >
                    Continue
                  </button>
                </div>
              </div>
            </div>
          )}

          {/* Step 3 – Preferences */}
          {step === 3 && (
            <div>
              <h2 className="text-2xl font-bold text-gray-800 mb-1">Personalise further (optional)</h2>
              <p className="text-gray-500 mb-6">Help the AI give more tailored advice.</p>
              <div className="space-y-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">
                    Interests / hobbies (comma-separated)
                  </label>
                  <input
                    type="text"
                    value={form.interests}
                    onChange={e => update('interests', e.target.value)}
                    placeholder="e.g. dinosaurs, trains, Minecraft"
                    className="w-full border border-gray-300 rounded-lg px-3 py-2 focus:ring-2 focus:ring-blue-500 outline-none"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Known triggers</label>
                  <input
                    type="text"
                    value={form.triggers}
                    onChange={e => update('triggers', e.target.value)}
                    placeholder="e.g. loud noises, unexpected changes"
                    className="w-full border border-gray-300 rounded-lg px-3 py-2 focus:ring-2 focus:ring-blue-500 outline-none"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Communication style</label>
                  <select
                    value={form.communication_style}
                    onChange={e => update('communication_style', e.target.value)}
                    className="w-full border border-gray-300 rounded-lg px-3 py-2 focus:ring-2 focus:ring-blue-500 outline-none"
                  >
                    <option value="verbal">Verbal</option>
                    <option value="non-verbal">Non-verbal</option>
                    <option value="AAC">AAC (Augmentative Communication)</option>
                    <option value="mixed">Mixed</option>
                  </select>
                </div>
                <div className="flex gap-3 pt-2">
                  <button onClick={() => setStep(2)} className="flex-1 px-4 py-2 border border-gray-300 rounded-lg text-gray-600 hover:bg-gray-50">
                    Back
                  </button>
                  <button
                    onClick={handleSubmit}
                    disabled={loading}
                    className="flex-1 px-4 py-2 bg-green-600 text-white rounded-lg hover:bg-green-700 font-medium disabled:opacity-50"
                  >
                    {loading ? 'Setting up…' : '🚀 Get Started'}
                  </button>
                </div>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
