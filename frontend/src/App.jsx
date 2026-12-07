import React, { useState, useEffect } from 'react';
import Sidebar from './components/Sidebar';
import OverviewDashboard from './components/OverviewDashboard';
import MaterialsView from './components/MaterialsView';
import TopicMapView from './components/TopicMapView';
import DiagnosticQuizView from './components/DiagnosticQuizView';
import GapReportView from './components/GapReportView';
import AdaptiveRevisionPlannerView from './components/AdaptiveRevisionPlannerView';
import GroundedAITutorView from './components/GroundedAITutorView';
import LoginModal from './components/LoginModal';
import { authService } from './services/api';

export default function App() {
  const [activeTab, setActiveTab] = useState('gap-report');
  const [user, setUser] = useState(null);
  const [showLogin, setShowLogin] = useState(false);

  useEffect(() => {
    const savedUser = localStorage.getItem('gapfinder_user');
    const token = localStorage.getItem('gapfinder_token');
    if (savedUser && token) {
      setUser(JSON.parse(savedUser));
    } else {
      setShowLogin(true);
    }
  }, []);

  const handleLogout = () => {
    localStorage.removeItem('gapfinder_token');
    localStorage.removeItem('gapfinder_user');
    setUser(null);
    setShowLogin(true);
  };

  const handleLoginSuccess = (userData) => {
    setUser(userData);
    setShowLogin(false);
  };

  return (
    <div className="flex min-h-screen bg-slate-50 font-sans antialiased text-slate-800">
      {/* Login Modal */}
      {showLogin && <LoginModal onLoginSuccess={handleLoginSuccess} />}

      {/* Persistent Academic SaaS Navigation Sidebar */}
      <Sidebar
        activeTab={activeTab}
        setActiveTab={setActiveTab}
        user={user}
        onLogout={handleLogout}
      />

      {/* Main Content Area */}
      <main className="flex-1 p-8 max-w-7xl mx-auto overflow-y-auto">
        {activeTab === 'overview' && (
          <OverviewDashboard onNavigate={(tab) => setActiveTab(tab)} />
        )}
        {activeTab === 'materials' && <MaterialsView />}
        {activeTab === 'topic-map' && <TopicMapView />}
        {activeTab === 'quiz' && (
          <DiagnosticQuizView onRetestComplete={() => setActiveTab('gap-report')} />
        )}
        {activeTab === 'gap-report' && (
          <GapReportView onJumpToQuiz={(topic) => setActiveTab('quiz')} />
        )}
        {activeTab === 'planner' && <AdaptiveRevisionPlannerView />}
        {activeTab === 'tutor' && <GroundedAITutorView />}
      </main>
    </div>
  );
}
