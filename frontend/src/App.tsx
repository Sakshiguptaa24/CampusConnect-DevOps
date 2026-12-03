import React, { Suspense, lazy } from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { AuthProvider, useAuth } from './contexts/AuthContext';

// Layouts
import { Layout } from './components/layout/Layout';
import { AdminLayout } from './components/layout/AdminLayout';

// Lazy-loaded Auth Pages
const LoginPage = lazy(() => import('./pages/auth/LoginPage').then(m => ({ default: m.LoginPage })));
const RegisterPage = lazy(() => import('./pages/auth/RegisterPage').then(m => ({ default: m.RegisterPage })));

// Lazy-loaded Student & Campus Core Pages
const LandingPage = lazy(() => import('./pages/student/LandingPage').then(m => ({ default: m.LandingPage })));
const EventsPage = lazy(() => import('./pages/student/EventsPage').then(m => ({ default: m.EventsPage })));
const EventDetailPage = lazy(() => import('./pages/student/EventDetailPage').then(m => ({ default: m.EventDetailPage })));
const DashboardPage = lazy(() => import('./pages/student/DashboardPage').then(m => ({ default: m.DashboardPage })));
const MyRegistrationsPage = lazy(() => import('./pages/student/MyRegistrationsPage').then(m => ({ default: m.MyRegistrationsPage })));
const RegistrationConfirmPage = lazy(() => import('./pages/student/RegistrationConfirmPage').then(m => ({ default: m.RegistrationConfirmPage })));
const QRTicketPage = lazy(() => import('./pages/student/QRTicketPage').then(m => ({ default: m.QRTicketPage })));
const ProfilePage = lazy(() => import('./pages/student/ProfilePage').then(m => ({ default: m.ProfilePage })));

// Lazy-loaded CampusConnect 3.0 Multi-Tenant Module Pages
const CampusFeedPage = lazy(() => import('./pages/feed/CampusFeedPage').then(m => ({ default: m.CampusFeedPage })));
const ClubsPage = lazy(() => import('./pages/clubs/ClubsPage').then(m => ({ default: m.ClubsPage })));
const ResourceHubPage = lazy(() => import('./pages/resources/ResourceHubPage').then(m => ({ default: m.ResourceHubPage })));
const FacilityBookingPage = lazy(() => import('./pages/facilities/FacilityBookingPage').then(m => ({ default: m.FacilityBookingPage })));
const HelpdeskPage = lazy(() => import('./pages/helpdesk/HelpdeskPage').then(m => ({ default: m.HelpdeskPage })));
const LostFoundPage = lazy(() => import('./pages/lost-found/LostFoundPage').then(m => ({ default: m.LostFoundPage })));
const StudentNetworkPage = lazy(() => import('./pages/network/StudentNetworkPage').then(m => ({ default: m.StudentNetworkPage })));
const AcademicPlannerPage = lazy(() => import('./pages/planner/AcademicPlannerPage').then(m => ({ default: m.AcademicPlannerPage })));
const MarketplacePage = lazy(() => import('./pages/marketplace/MarketplacePage').then(m => ({ default: m.MarketplacePage })));
const PollsPage = lazy(() => import('./pages/polls/PollsPage').then(m => ({ default: m.PollsPage })));

// Lazy-loaded Admin Pages
const AdminDashboardPage = lazy(() => import('./pages/admin/AdminDashboardPage').then(m => ({ default: m.AdminDashboardPage })));
const EventManagementPage = lazy(() => import('./pages/admin/EventManagementPage').then(m => ({ default: m.EventManagementPage })));
const ParticipantManagementPage = lazy(() => import('./pages/admin/ParticipantManagementPage').then(m => ({ default: m.ParticipantManagementPage })));
const AttendanceManagementPage = lazy(() => import('./pages/admin/AttendanceManagementPage').then(m => ({ default: m.AttendanceManagementPage })));
const AnalyticsPage = lazy(() => import('./pages/admin/AnalyticsPage').then(m => ({ default: m.AnalyticsPage })));
const SuperAdminPage = lazy(() => import('./pages/admin/SuperAdminPage').then(m => ({ default: m.SuperAdminPage })));

const PageLoader: React.FC = () => (
  <div className="min-h-[50vh] flex flex-col items-center justify-center text-slate-400">
    <div className="w-8 h-8 rounded-full border-2 border-cyan-500/20 border-t-cyan-400 animate-spin mb-3"></div>
    <span className="text-[11px] font-mono tracking-widest text-slate-500 uppercase">Loading CampusConnect Module...</span>
  </div>
);

const ProtectedRoute: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { isAuthenticated, isLoading } = useAuth();
  if (isLoading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-[#070B14] text-xs font-semibold text-slate-400">
        Authenticating...
      </div>
    );
  }
  if (!isAuthenticated) {
    return <Navigate to="/login" replace />;
  }
  return <>{children}</>;
};

export const App: React.FC = () => {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Suspense fallback={<PageLoader />}>
          <Routes>
          {/* Main Layout (Navbar + Footer) */}
          <Route element={<Layout />}>
            <Route path="/" element={<LandingPage />} />
            <Route path="/events" element={<EventsPage />} />
            <Route path="/events/:eventId" element={<EventDetailPage />} />

            {/* CampusConnect 3.0 Platform Modules */}
            <Route path="/feed" element={<CampusFeedPage />} />
            <Route path="/clubs" element={<ClubsPage />} />
            <Route path="/resources" element={<ResourceHubPage />} />
            <Route
              path="/facilities"
              element={
                <ProtectedRoute>
                  <FacilityBookingPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="/helpdesk"
              element={
                <ProtectedRoute>
                  <HelpdeskPage />
                </ProtectedRoute>
              }
            />
            <Route path="/lost-found" element={<LostFoundPage />} />
            <Route path="/network" element={<StudentNetworkPage />} />
            <Route
              path="/planner"
              element={
                <ProtectedRoute>
                  <AcademicPlannerPage />
                </ProtectedRoute>
              }
            />
            <Route path="/marketplace" element={<MarketplacePage />} />
            <Route path="/polls" element={<PollsPage />} />

            {/* Student Protected Routes */}
            <Route
              path="/dashboard"
              element={
                <ProtectedRoute>
                  <DashboardPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="/my-registrations"
              element={
                <ProtectedRoute>
                  <MyRegistrationsPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="/registration/confirm/:regId"
              element={
                <ProtectedRoute>
                  <RegistrationConfirmPage />
                </ProtectedRoute>
              }
            />
            <Route path="/ticket/:qrCode" element={<QRTicketPage />} />
            <Route
              path="/profile"
              element={
                <ProtectedRoute>
                  <ProfilePage />
                </ProtectedRoute>
              }
            />

            {/* Super Admin Console */}
            <Route
              path="/super-admin"
              element={
                <ProtectedRoute>
                  <SuperAdminPage />
                </ProtectedRoute>
              }
            />
          </Route>

          {/* Auth Pages without Main Layout */}
          <Route path="/login" element={<LoginPage />} />
          <Route path="/register" element={<RegisterPage />} />

          {/* Admin Protected Routes */}
          <Route
            path="/admin"
            element={
              <ProtectedRoute>
                <AdminLayout />
              </ProtectedRoute>
            }
          >
            <Route index element={<AdminDashboardPage />} />
            <Route path="events" element={<EventManagementPage />} />
            <Route path="participants" element={<ParticipantManagementPage />} />
            <Route path="attendance" element={<AttendanceManagementPage />} />
            <Route path="analytics" element={<AnalyticsPage />} />
          </Route>

          {/* Fallback */}
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
        </Suspense>
      </BrowserRouter>
    </AuthProvider>
  );
};

export default App;
