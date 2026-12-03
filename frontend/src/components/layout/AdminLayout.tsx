import React, { useState } from 'react';
import { Link, Outlet, useLocation, useNavigate } from 'react-router-dom';
import { useAuth } from '@/contexts/AuthContext';
import {
  LayoutDashboard,
  CalendarCheck,
  Users,
  QrCode,
  BarChart3,
  ArrowLeft,
  LogOut,
  ShieldAlert,
  Menu,
  X,
  Sparkles,
  Shield,
  ExternalLink,
  ChevronRight,
} from 'lucide-react';

export const AdminLayout: React.FC = () => {
  const { user, isAdmin, logout } = useAuth();
  const location = useLocation();
  const navigate = useNavigate();
  const [sidebarOpen, setSidebarOpen] = useState(false);

  const navItems = [
    { label: 'Overview', path: '/admin', icon: LayoutDashboard },
    { label: 'Events Hub', path: '/admin/events', icon: CalendarCheck },
    { label: 'Participants', path: '/admin/participants', icon: Users },
    { label: 'Check-In & QR', path: '/admin/attendance', icon: QrCode },
    { label: 'Analytics', path: '/admin/analytics', icon: BarChart3 },
  ];

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  if (!isAdmin) {
    return (
      <div className="min-h-screen flex items-center justify-center p-4 bg-dark-bg">
        <div className="max-w-md w-full bg-dark-card rounded-3xl p-8 border border-white/10 text-center shadow-2xl">
          <div className="w-14 h-14 rounded-2xl bg-status-danger/20 border border-status-danger/40 text-status-danger flex items-center justify-center mx-auto mb-4">
            <ShieldAlert className="w-7 h-7" />
          </div>
          <h2 className="text-xl font-bold text-white mb-2">Admin Access Required</h2>
          <p className="text-xs text-dark-muted mb-6 leading-relaxed">
            Your current account does not have administrative permissions. Please log in with an authorized campus administrator credential.
          </p>
          <div className="flex flex-col gap-2">
            <Link
              to="/events"
              className="inline-flex items-center justify-center gap-2 px-5 py-2.5 bg-dark-surface hover:bg-dark-hover border border-white/10 text-white rounded-xl text-xs font-semibold transition"
            >
              <ArrowLeft className="w-4 h-4" />
              Return to Student Portal
            </Link>
            <Link
              to="/login"
              className="inline-flex items-center justify-center gap-2 px-5 py-2.5 bg-gradient-to-r from-futuristic-violet to-futuristic-cyan text-white rounded-xl text-xs font-bold transition shadow-glow-violet/30"
            >
              Log in with Admin Account
            </Link>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen flex bg-dark-bg text-dark-text">
      {/* Mobile Sidebar Backdrop */}
      {sidebarOpen && (
        <div
          onClick={() => setSidebarOpen(false)}
          className="fixed inset-0 z-40 bg-black/70 backdrop-blur-sm lg:hidden"
        />
      )}

      {/* Sidebar */}
      <aside
        className={`fixed top-0 bottom-0 left-0 z-50 w-64 bg-dark-card border-r border-white/10 text-dark-muted flex flex-col transition-transform duration-300 ease-in-out lg:translate-x-0 ${
          sidebarOpen ? 'translate-x-0' : '-translate-x-full'
        }`}
      >
        {/* Sidebar Header */}
        <div className="h-16 px-6 flex items-center justify-between border-b border-white/10">
          <Link to="/" className="flex items-center gap-2.5">
            <div className="w-8 h-8 rounded-xl bg-gradient-to-tr from-futuristic-violet to-futuristic-cyan flex items-center justify-center text-white shadow-glow-violet/40">
              <Sparkles className="w-4 h-4 text-white" />
            </div>
            <div>
              <span className="text-sm font-black text-white tracking-tight">
                Campus<span className="ai-gradient-text">Connect</span>
              </span>
              <span className="block text-[10px] text-futuristic-cyan font-bold tracking-wider uppercase">
                Operations 2.0
              </span>
            </div>
          </Link>
          <button
            onClick={() => setSidebarOpen(false)}
            className="lg:hidden p-1.5 rounded-lg text-dark-muted hover:text-white"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Navigation items */}
        <nav className="p-4 space-y-1.5 flex-1">
          <p className="px-3 pb-2 text-[10px] font-bold uppercase tracking-wider text-dark-muted/60">
            Control Center
          </p>
          {navItems.map((item) => {
            const isActive =
              item.path === '/admin'
                ? location.pathname === '/admin'
                : location.pathname.startsWith(item.path);
            const Icon = item.icon;

            return (
              <Link
                key={item.path}
                to={item.path}
                onClick={() => setSidebarOpen(false)}
                className={`flex items-center justify-between px-3.5 py-2.5 rounded-xl text-xs font-semibold transition-all ${
                  isActive
                    ? 'bg-gradient-to-r from-futuristic-violet/25 to-futuristic-cyan/20 text-white border border-futuristic-cyan/40 shadow-glow-cyan/20'
                    : 'text-dark-muted hover:text-white hover:bg-dark-surface/60'
                }`}
              >
                <div className="flex items-center gap-3">
                  <Icon className={`w-4 h-4 ${isActive ? 'text-futuristic-cyan' : 'text-dark-muted'}`} />
                  <span>{item.label}</span>
                </div>
                {isActive && <ChevronRight className="w-3.5 h-3.5 text-futuristic-cyan" />}
              </Link>
            );
          })}

          <div className="pt-4 mt-4 border-t border-white/10">
            <p className="px-3 pb-2 text-[10px] font-bold uppercase tracking-wider text-dark-muted/60">
              Quick Links
            </p>
            <Link
              to="/events"
              className="flex items-center gap-3 px-3.5 py-2 rounded-xl text-xs font-semibold text-dark-muted hover:text-white hover:bg-dark-surface/60 transition"
            >
              <ExternalLink className="w-4 h-4 text-futuristic-violet" />
              <span>Public Event Catalog</span>
            </Link>
          </div>
        </nav>

        {/* Admin User Footer */}
        <div className="p-4 border-t border-white/10 bg-dark-bgSecondary/60">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2.5 min-w-0">
              <div className="w-8 h-8 rounded-full bg-status-danger/20 border border-status-danger/40 text-status-danger flex items-center justify-center font-bold text-xs">
                <Shield className="w-4 h-4" />
              </div>
              <div className="min-w-0">
                <p className="text-xs font-bold text-white truncate">{user?.full_name}</p>
                <p className="text-[10px] text-futuristic-cyan">Admin Console</p>
              </div>
            </div>
            <button
              onClick={handleLogout}
              className="p-1.5 rounded-lg text-dark-muted hover:text-status-danger hover:bg-dark-surface transition"
              title="Sign Out"
            >
              <LogOut className="w-4 h-4" />
            </button>
          </div>
        </div>
      </aside>

      {/* Main Content Area */}
      <div className="flex-1 lg:pl-64 flex flex-col min-h-screen">
        {/* Top Navbar */}
        <header className="h-16 px-6 bg-dark-card/90 backdrop-blur-xl border-b border-white/10 flex items-center justify-between sticky top-0 z-30">
          <div className="flex items-center gap-3">
            <button
              onClick={() => setSidebarOpen(true)}
              className="lg:hidden p-2 rounded-xl text-dark-muted hover:text-white hover:bg-dark-surface"
            >
              <Menu className="w-5 h-5" />
            </button>
            <span className="text-xs font-bold text-white uppercase tracking-wider hidden sm:inline">
              CampusConnect 2.0 Command Center
            </span>
          </div>

          <div className="flex items-center gap-3">
            <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-status-success/20 text-status-success border border-status-success/30 text-xs font-bold">
              <span className="w-1.5 h-1.5 rounded-full bg-status-success animate-pulse" />
              Live Operations
            </span>
          </div>
        </header>

        {/* Page Outlet */}
        <main className="flex-1 p-6 sm:p-8 lg:p-10">
          <Outlet />
        </main>
      </div>
    </div>
  );
};
