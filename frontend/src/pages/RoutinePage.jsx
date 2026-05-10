// frontend/src/pages/RoutinePage.jsx
import React, { useState } from 'react';
import { routineAPI } from '../utils/api';

export default function RoutinePage({ user }) {
  const [loading, setLoading] = useState(false);
  const [routine, setRoutine] = useState(null);
  const [scheduleType, setScheduleType] = useState('daily');
  const [dayType, setDayType] = useState('school');
  const [notes, setNotes] = useState('');

  const generate = async () => {
    if (!user?.id) { alert('Please set up your profile first.'); return; }
    setLoading(true);
    setRoutine(null);
    try {
      const result = await routineAPI.generate({ user_id: user.id, schedule_type: scheduleType, day_type: dayType, notes });
      setRoutine(result);
    } catch (err) {
      alert('Could not generate routine. Check your API key and backend connection.');
    } finally { setLoading(false); }
  };

  const logActivity = async (name) => {
    try {
      await routineAPI.logActivity({ user_id: user?.id || 1, activity_type: 'routine', activity_name: name, completed: true });
      alert('✅ Activity logged!');
    } catch { /* ignore */ }
  };

  return (
    <div className="h-full overflow-y-auto bg-gray-50 p-6">
      <div className="max-w-3xl mx-auto space-y-6">
        <div>
          <h1 className="text-2xl font-bold text-gray-800">📅 Routine Planner</h1>
          <p className="text-gray-500">Generate a personalised ASD-friendly schedule for {user?.name || 'your child'}.</p>
        </div>

        <div className="bg-white rounded-2xl p-6 shadow-sm border border-gray-100">
          <div className="grid grid-cols-2 gap-4 mb-4">
            <div>
              <label className="text-sm font-medium text-gray-700 block mb-1">Schedule Type</label>
              <select value={scheduleType} onChange={e => setScheduleType(e.target.value)}
                className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-blue-500 outline-none">
                <option value="daily">Full Day</option>
                <option value="morning">Morning Only</option>
                <option value="afternoon">Afternoon Only</option>
                <option value="evening">Evening/Bedtime</option>
                <option value="weekend">Weekend</option>
              </select>
            </div>
            <div>
              <label className="text-sm font-medium text-gray-700 block mb-1">Day Type</label>
              <select value={dayType} onChange={e => setDayType(e.target.value)}
                className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-blue-500 outline-none">
                <option value="school">School Day</option>
                <option value="home">Home Day</option>
                <option value="therapy">Therapy Day</option>
                <option value="weekend">Weekend</option>
              </select>
            </div>
          </div>
          <div className="mb-4">
            <label className="text-sm font-medium text-gray-700 block mb-1">Additional Notes (optional)</label>
            <textarea value={notes} onChange={e => setNotes(e.target.value)} rows={2}
              placeholder="e.g. Child has swimming lessons on Tuesdays, prefers visual schedules"
              className="w-full border border-gray-300 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-blue-500 outline-none resize-none" />
          </div>
          <button onClick={generate} disabled={loading}
            className="w-full py-3 bg-blue-600 text-white rounded-xl hover:bg-blue-700 disabled:opacity-50 font-semibold transition-all">
            {loading ? '⏳ Generating personalised routine…' : '✨ Generate Routine'}
          </button>
        </div>

        {routine && (
          <div className="bg-white rounded-2xl p-6 shadow-sm border border-gray-100">
            <div className="flex items-center justify-between mb-4">
              <h3 className="font-bold text-gray-800">
                📋 {routine.child_name}'s {routine.schedule_type} Schedule
              </h3>
              <button onClick={() => window.print()} className="text-xs text-blue-500 hover:underline">🖨️ Print</button>
            </div>
            <div className="prose prose-sm max-w-none">
              <pre className="whitespace-pre-wrap font-sans text-sm text-gray-700 leading-relaxed bg-gray-50 rounded-xl p-4">
                {routine.routine}
              </pre>
            </div>
            <div className="mt-4 pt-4 border-t border-gray-100">
              <button onClick={() => logActivity(`Generated ${routine.schedule_type} routine`)}
                className="text-sm text-green-600 hover:underline">
                ✅ Log as completed activity
              </button>
            </div>
          </div>
        )}

        {/* Tips */}
        <div className="bg-amber-50 rounded-2xl p-5 border border-amber-100">
          <h3 className="font-semibold text-amber-800 mb-2">💡 Routine Tips for ASD</h3>
          <ul className="text-sm text-amber-700 space-y-1">
            {[
              'Post the schedule visually where the child can see it',
              'Give 5-minute warnings before transitions',
              'Use picture symbols alongside text',
              'Build in sensory breaks every 60-90 minutes',
              'Include preferred activities as motivation',
              'Keep the routine consistent — predictability = safety',
            ].map((t, i) => <li key={i} className="flex gap-2"><span>•</span>{t}</li>)}
          </ul>
        </div>
      </div>
    </div>
  );
}
