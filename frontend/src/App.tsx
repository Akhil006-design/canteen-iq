import React from 'react';
import { Routes, Route, Navigate } from 'react-router-dom';
import { useAuth } from './context/AuthContext';
import LandingPage from './pages/LandingPage';
import AuthPage from './pages/AuthPage';
import StudentMenuPage from './pages/StudentMenuPage';
import AppLayout from './layouts/AppLayout';
import OverviewPage from './pages/OverviewPage';
import ForecastingPage from './pages/ForecastingPage';
import MenuPage from './pages/MenuPage';
import InventoryPage from './pages/InventoryPage';
import WastePage from './pages/WastePage';
import SalesPage from './pages/SalesPage';
import SimulatorPage from './pages/SimulatorPage';
import ReportsPage from './pages/ReportsPage';
import SettingsPage from './pages/SettingsPage';

function ProtectedStaff({ children }: { children: React.ReactNode }) {
  const { user, loading } = useAuth();
  if (loading) return <div className="py-20 text-center text-sm text-muted">Loading workspace...</div>;
  if (!user) return <Navigate to="/auth" replace />;
  if (user.role === 'student') return <Navigate to="/student" replace />;
  return <>{children}</>;
}

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<LandingPage />} />
      <Route path="/auth" element={<AuthPage />} />
      <Route path="/student" element={<StudentMenuPage />} />

      <Route
        path="/app"
        element={
          <ProtectedStaff>
            <AppLayout />
          </ProtectedStaff>
        }
      >
        <Route index element={<Navigate to="/app/overview" replace />} />
        <Route path="overview" element={<OverviewPage />} />
        <Route path="forecasting" element={<ForecastingPage />} />
        <Route path="menu" element={<MenuPage />} />
        <Route path="inventory" element={<InventoryPage />} />
        <Route path="waste" element={<WastePage />} />
        <Route path="sales" element={<SalesPage />} />
        <Route path="simulator" element={<SimulatorPage />} />
        <Route path="reports" element={<ReportsPage />} />
        <Route path="settings" element={<SettingsPage />} />
      </Route>

      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
