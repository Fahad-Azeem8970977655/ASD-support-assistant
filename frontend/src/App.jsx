// frontend/src/App.jsx
// ====================
// Root React component. Sets up routing and global layout.
// 
// React Router v6 is used for client-side navigation.
// No page reload when navigating - smooth single-page app experience.

import React, { useState, useEffect } from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';
import Sidebar from './components/Sidebar';
import ChatPage from './pages/ChatPage';
import DashboardPage from './pages/DashboardPage';
import DocumentsPage from './pages/DocumentsPage';
import RoutinePage from './pages/RoutinePage';
import SocialPage from './pages/SocialPage';
import ProfilePage from './pages/ProfilePage';
import OnboardingModal from './components/OnboardingModal';

function App() {
  // Global user state - in production use Context API or Zustand
  const [currentUser, setCurrentUser] = useState(() => {
    // Persist user in localStorage so they don't re-setup on refresh
    const saved = localStorage.getItem('asd_user');
    return saved ? JSON.parse(saved) : null;
  });
  const [showOnboarding, setShowOnboarding] = useState(!localStorage.getItem('asd_user'));
  const [sidebarOpen, setSidebarOpen] = useState(true);

  const handleOnboardingComplete = (userProfile) => {
    setCurrentUser(userProfile);
    localStorage.setItem('asd_user', JSON.stringify(userProfile));
    setShowOnboarding(false);
  };

  // Child-friendly mode reduces complexity
  const isChildMode = currentUser?.role === 'child';

  return (
    <Router>
      <div className={`flex h-screen bg-gray-50 ${isChildMode ? 'child-mode' : ''}`}>
        {/* Onboarding modal for first-time users */}
        {showOnboarding && (
          <OnboardingModal onComplete={handleOnboardingComplete} />
        )}

        {/* Sidebar navigation */}
        {currentUser && (
          <Sidebar
            user={currentUser}
            isOpen={sidebarOpen}
            onToggle={() => setSidebarOpen(!sidebarOpen)}
          />
        )}

        {/* Main content area */}
        <main className={`flex-1 overflow-hidden transition-all duration-300 ${
          sidebarOpen ? 'ml-64' : 'ml-16'
        }`}>
          <Routes>
            <Route path="/" element={<Navigate to="/chat" replace />} />
            <Route
              path="/chat"
              element={
                currentUser ? (
                  <ChatPage user={currentUser} />
                ) : (
                  <Navigate to="/" replace />
                )
              }
            />
            <Route
              path="/dashboard"
              element={<DashboardPage user={currentUser} />}
            />
            <Route
              path="/documents"
              element={<DocumentsPage user={currentUser} />}
            />
            <Route
              path="/routine"
              element={<RoutinePage user={currentUser} />}
            />
            <Route
              path="/social"
              element={<SocialPage user={currentUser} />}
            />
            <Route
              path="/profile"
              element={
                <ProfilePage
                  user={currentUser}
                  onUpdate={(updated) => {
                    setCurrentUser(updated);
                    localStorage.setItem('asd_user', JSON.stringify(updated));
                  }}
                />
              }
            />
          </Routes>
        </main>
      </div>
    </Router>
  );
}

export default App;
