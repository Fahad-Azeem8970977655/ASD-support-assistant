// frontend/src/pages/DashboardPage.jsx
import React, { useState, useEffect } from 'react';
import { dashboardAPI, emotionAPI } from '../utils/api';

const EMOTION_COLORS = {
  joy: '#22c55e', sadness: '#3b82f6', anger: '#ef4444',
  fear: '#f97316', neutral: '#6b7280', anxiety: '#f59e0b',
  frustration: '#dc2626', surprise: '#06b6d4', disgust: '#8b5cf6',
};

function StatCard({ icon, label, value, color = 'blue', sub }) {
  const colors = {
    blue:   'from-blue-500 to-blue-700',
    green:  'from-green-500 to-green-700',
    purple: 'from-purple-500 to-purple-700',
    orange: 'from-orange-400 to-orange-600',
  };
  return (
    <div className={`bg-gradient-to-br ${colors[color]} rounded-2xl p-5 text-white shadow-lg`}>
      <div className="text-3xl mb-1">{icon}</div>
      <div className="text-3xl font-bold">{value}</div>
      <div className="text-sm opacity-80 mt-1">{label}</div>
      {sub && <div className="text-xs opacity-60 mt-0.5">{sub}</div>}
    </div>
  );
}

export default function DashboardPage({ user }) {
  const [data, setData] = useState(null);
  const [emotionHistory, setEmotionHistory] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!user?.id) { setLoading(false); return; }
    Promise.all([
      dashboardAPI.getStats(user.id).catch(() => null),
      emotionAPI.getHistory(user.id, 14).catch(() => null),
    ]).then(([stats, emotions]) => {
      setData(stats);
      setEmotionHistory(emotions);
    }).finally(() => setLoading(false));
  }, [user?.id]);

  if (loading) return (
    <div className="flex items-center justify-center h-full">
      <div className="text-center">
        <div className="text-5xl mb-4">📊</div>
        <p className="text-gray-500">Loading dashboard…</p>
      </div>
    </div>
  );

  const stats = data?.stats || {};
  const emotions = data?.emotions || {};
  const recommendations = data?.recommendations || [];

  return (
    <div className="h-full overflow-y-auto bg-gray-50 p-6">
      <div className="max-w-5xl mx-auto space-y-6">
        {/* Header */}
        <div>
          <h1 className="text-2xl font-bold text-gray-800">Progress Dashboard</h1>
          <p className="text-gray-500">Welcome back, {user?.name || 'User'}! Here's your overview.</p>
        </div>

        {/* Progress score */}
        <div className="bg-white rounded-2xl p-6 shadow-sm border border-gray-100">
          <div className="flex items-center justify-between mb-3">
            <h3 className="font-semibold text-gray-700">Overall Progress Score</h3>
            <span className="text-2xl font-bold text-blue-600">{stats.progress_score || 0}/100</span>
          </div>
          <div className="w-full bg-gray-100 rounded-full h-4">
            <div
              className="bg-gradient-to-r from-blue-500 to-green-500 h-4 rounded-full transition-all duration-1000"
              style={{ width: `${stats.progress_score || 0}%` }}
            />
          </div>
        </div>

        {/* Stat cards */}
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          <StatCard icon="💬" label="Chat Sessions" value={stats.total_sessions || 0} color="blue" />
          <StatCard icon="✅" label="Activities Done" value={stats.activities_completed || 0} color="green" />
          <StatCard icon="📄" label="Documents" value={stats.documents_uploaded || 0} color="purple" />
          <StatCard icon="😊" label="Mood (7 days)" value={emotions.dominant_7days || '—'} color="orange" />
        </div>

        {/* Emotion breakdown */}
        {emotions.emotion_breakdown && Object.keys(emotions.emotion_breakdown).length > 0 && (
          <div className="bg-white rounded-2xl p-6 shadow-sm border border-gray-100">
            <h3 className="font-semibold text-gray-700 mb-4">Emotion Breakdown (Last 7 Days)</h3>
            <div className="space-y-2">
              {Object.entries(emotions.emotion_breakdown).map(([emotion, count]) => {
                const total = emotions.recent_count || 1;
                const pct = Math.round((count / total) * 100);
                return (
                  <div key={emotion} className="flex items-center gap-3">
                    <span className="w-24 text-sm capitalize text-gray-600">{emotion}</span>
                    <div className="flex-1 bg-gray-100 rounded-full h-3">
                      <div
                        className="h-3 rounded-full transition-all duration-700"
                        style={{ width: `${pct}%`, backgroundColor: EMOTION_COLORS[emotion] || '#6b7280' }}
                      />
                    </div>
                    <span className="text-sm text-gray-500 w-10 text-right">{pct}%</span>
                  </div>
                );
              })}
            </div>
          </div>
        )}

        {/* Recommendations */}
        {recommendations.length > 0 && (
          <div className="bg-white rounded-2xl p-6 shadow-sm border border-gray-100">
            <h3 className="font-semibold text-gray-700 mb-3">💡 Recommendations</h3>
            <div className="space-y-2">
              {recommendations.map((rec, i) => (
                <div key={i} className="flex items-start gap-2 p-3 bg-blue-50 rounded-xl">
                  <span className="text-blue-500 mt-0.5">→</span>
                  <p className="text-sm text-gray-700">{rec}</p>
                </div>
              ))}
            </div>
          </div>
        )}

        {!data && (
          <div className="text-center py-12 text-gray-400">
            <div className="text-5xl mb-3">📊</div>
            <p>Start chatting to see your progress here!</p>
          </div>
        )}
      </div>
    </div>
  );
}
