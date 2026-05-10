// frontend/src/components/Sidebar.jsx
import React from 'react';
import { NavLink, useLocation } from 'react-router-dom';

const navItems = [
  { path: '/chat',      icon: '💬', label: 'Chat Assistant',    roles: ['all'] },
  { path: '/dashboard', icon: '📊', label: 'Dashboard',         roles: ['all'] },
  { path: '/documents', icon: '📄', label: 'Documents / RAG',   roles: ['parent','therapist','teacher'] },
  { path: '/routine',   icon: '📅', label: 'Routine Planner',   roles: ['all'] },
  { path: '/social',    icon: '🤝', label: 'Social Skills',     roles: ['all'] },
  { path: '/profile',   icon: '👤', label: 'Profile',           roles: ['all'] },
];

const roleColors = {
  parent:    'bg-blue-600',
  child:     'bg-purple-600',
  therapist: 'bg-green-600',
  teacher:   'bg-orange-600',
  general:   'bg-gray-600',
};

export default function Sidebar({ user, isOpen, onToggle }) {
  const role = user?.role || 'general';
  const headerColor = roleColors[role] || 'bg-gray-600';

  const visibleItems = navItems.filter(item =>
    item.roles.includes('all') || item.roles.includes(role)
  );

  return (
    <aside className={`fixed left-0 top-0 h-full ${headerColor} text-white flex flex-col shadow-xl z-40 transition-all duration-300 ${isOpen ? 'w-64' : 'w-16'}`}>
      {/* Header */}
      <div className="flex items-center justify-between p-4 border-b border-white/20">
        {isOpen && (
          <div>
            <h1 className="font-bold text-lg leading-tight">ASD Assistant</h1>
            <p className="text-xs text-white/70 capitalize">{role} Mode</p>
          </div>
        )}
        <button onClick={onToggle} className="p-1 rounded hover:bg-white/20 transition-colors ml-auto">
          {isOpen ? '◀' : '▶'}
        </button>
      </div>

      {/* User info */}
      {isOpen && user && (
        <div className="p-4 border-b border-white/20">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-full bg-white/20 flex items-center justify-center text-xl">
              {role === 'child' ? '🌟' : role === 'therapist' ? '🧑‍⚕️' : role === 'teacher' ? '📚' : '👨‍👩‍👦'}
            </div>
            <div>
              <p className="font-semibold text-sm">{user.name}</p>
              {user.age && <p className="text-xs text-white/70">Age {user.age}</p>}
            </div>
          </div>
        </div>
      )}

      {/* Navigation */}
      <nav className="flex-1 p-2 space-y-1 overflow-y-auto">
        {visibleItems.map(item => (
          <NavLink
            key={item.path}
            to={item.path}
            className={({ isActive }) =>
              `flex items-center gap-3 px-3 py-3 rounded-lg transition-all duration-200 text-sm font-medium
              ${isActive ? 'bg-white/25 shadow-inner' : 'hover:bg-white/15'}`
            }
          >
            <span className="text-xl flex-shrink-0">{item.icon}</span>
            {isOpen && <span className="truncate">{item.label}</span>}
          </NavLink>
        ))}
      </nav>

      {/* Footer */}
      {isOpen && (
        <div className="p-4 border-t border-white/20 text-xs text-white/50 text-center">
          ASD Support v1.0 • FYP 2024
        </div>
      )}
    </aside>
  );
}
