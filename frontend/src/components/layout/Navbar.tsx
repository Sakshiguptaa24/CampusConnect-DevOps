import React, { useState } from 'react';
import { Link, useNavigate, useLocation } from 'react-router-dom';
import { useAuth } from '@/contexts/AuthContext';
import {
  Sparkles,
  Compass,
  Ticket,
  LayoutDashboard,
  Shield,
  User,
  LogOut,
  Menu,
  X,
  Bell,
  Users,
  BookOpen,
  Building2,
  LifeBuoy,
  ChevronDown,
  Building,
  CalendarDays,
  ShoppingBag,
  Vote,
  HelpCircle,
  Users2,
  Search,
} from 'lucide-react';

export const Navbar: React.FC = () => {
  const {
    user,
    isAuthenticated,
    isAdmin,
    isSuperAdmin,
    institutions,
    currentInstitution,
    switchInstitution,
    logout,
  } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [userDropdownOpen, setUserDropdownOpen] = useState(false);
  const [tenantDropdownOpen, setTenantDropdownOpen] = useState(false);
  const [moreDropdownOpen, setMoreDropdownOpen] = useState(false);

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  const isActive = (path: string) => {
    if (path === '/events' && (location.pathname === '/events' || location.pathname.startsWith('/events/'))) {
      return true;
    }
    return location.pathname === path;
  };

  return (
    <header className="sticky top-0 z-40 w-full backdrop-blur-2xl bg-[#070B14]/90 border-b border-white/10 transition-all">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between gap-2">
        {/* Left: Brand Logo & Tenant Badge */}
        <div className="flex items-center gap-3">
          <Link to="/" className="flex items-center gap-2.5 group shrink-0">
            <div className="w-9 h-9 rounded-xl bg-gradient-to-tr from-violet-600 via-blue-500 to-cyan-400 flex items-center justify-center text-white shadow-lg shadow-violet-600/30 group-hover:scale-105 transition-all">
              <Sparkles className="w-5 h-5 text-white" />
            </div>
            <div className="flex items-center gap-1.5">
              <span className="text-lg font-black tracking-tight text-white">
                Campus<span className="text-transparent bg-clip-text bg-gradient-to-r from-violet-400 to-cyan-400">Connect</span>
              </span>
              <span className="hidden sm:inline-block px-1.5 py-0.5 rounded text-[10px] font-bold bg-violet-500/20 border border-violet-500/40 text-cyan-300">
                3.0 SaaS
              </span>
            </div>
          </Link>

          {/* Tenant Switcher Pill */}
          {institutions.length > 0 && (
            <div className="relative">
              <button
                onClick={() => setTenantDropdownOpen(!tenantDropdownOpen)}
                className="flex items-center gap-1.5 px-2.5 py-1 rounded-xl bg-[#101A2C] border border-white/10 hover:border-cyan-400/50 text-[11px] font-semibold text-slate-200 transition-all"
              >
                <div
                  className="w-2 h-2 rounded-full shadow-sm"
                  style={{ backgroundColor: currentInstitution?.primary_color || '#8B5CF6' }}
                />
                <span className="max-w-[130px] truncate">{currentInstitution?.name || 'Institution'}</span>
                <ChevronDown className="w-3 h-3 text-slate-400" />
              </button>

              {tenantDropdownOpen && (
                <div className="absolute left-0 mt-2 w-64 rounded-2xl bg-[#101A2C] border border-white/15 shadow-2xl py-2 z-50 animate-slideUp">
                  <div className="px-3.5 py-2 border-b border-white/10 text-[10px] uppercase font-bold text-slate-400 tracking-wider">
                    Select University Tenant
                  </div>
                  {institutions.map((inst) => (
                    <button
                      key={inst.id}
                      onClick={() => {
                        setTenantDropdownOpen(false);
                        switchInstitution(inst.id);
                      }}
                      className={`w-full text-left px-3.5 py-2 text-xs flex items-center justify-between hover:bg-white/5 transition ${
                        currentInstitution?.id === inst.id
                          ? 'bg-violet-600/20 text-cyan-300 font-bold'
                          : 'text-slate-300'
                      }`}
                    >
                      <div className="flex items-center gap-2">
                        <div
                          className="w-2.5 h-2.5 rounded-full"
                          style={{ backgroundColor: inst.primary_color || '#8B5CF6' }}
                        />
                        <span className="truncate">{inst.name}</span>
                      </div>
                      <span className="text-[10px] uppercase px-1.5 py-0.5 rounded bg-white/5 border border-white/10 text-slate-400">
                        {inst.plan}
                      </span>
                    </button>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>

        {/* Desktop Navigation Links */}
        <nav className="hidden xl:flex items-center gap-1 text-xs font-semibold">
          <Link
            to="/events"
            className={`flex items-center gap-1 px-3 py-1.5 rounded-xl transition-all ${
              isActive('/events')
                ? 'text-cyan-400 bg-violet-600/20 border border-cyan-400/40 shadow-sm'
                : 'text-slate-300 hover:text-white hover:bg-white/5'
            }`}
          >
            <Compass className="w-3.5 h-3.5 text-cyan-400" />
            <span>Events</span>
          </Link>

          <Link
            to="/feed"
            className={`flex items-center gap-1 px-3 py-1.5 rounded-xl transition-all ${
              isActive('/feed')
                ? 'text-cyan-400 bg-violet-600/20 border border-cyan-400/40 shadow-sm'
                : 'text-slate-300 hover:text-white hover:bg-white/5'
            }`}
          >
            <Bell className="w-3.5 h-3.5 text-amber-400" />
            <span>Feed</span>
          </Link>

          <Link
            to="/clubs"
            className={`flex items-center gap-1 px-3 py-1.5 rounded-xl transition-all ${
              isActive('/clubs')
                ? 'text-cyan-400 bg-violet-600/20 border border-cyan-400/40 shadow-sm'
                : 'text-slate-300 hover:text-white hover:bg-white/5'
            }`}
          >
            <Users className="w-3.5 h-3.5 text-violet-400" />
            <span>Clubs</span>
          </Link>

          <Link
            to="/resources"
            className={`flex items-center gap-1 px-3 py-1.5 rounded-xl transition-all ${
              isActive('/resources')
                ? 'text-cyan-400 bg-violet-600/20 border border-cyan-400/40 shadow-sm'
                : 'text-slate-300 hover:text-white hover:bg-white/5'
            }`}
          >
            <BookOpen className="w-3.5 h-3.5 text-emerald-400" />
            <span>Resources</span>
          </Link>

          <Link
            to="/facilities"
            className={`flex items-center gap-1 px-3 py-1.5 rounded-xl transition-all ${
              isActive('/facilities')
                ? 'text-cyan-400 bg-violet-600/20 border border-cyan-400/40 shadow-sm'
                : 'text-slate-300 hover:text-white hover:bg-white/5'
            }`}
          >
            <Building2 className="w-3.5 h-3.5 text-cyan-400" />
            <span>Facilities</span>
          </Link>

          <Link
            to="/helpdesk"
            className={`flex items-center gap-1 px-3 py-1.5 rounded-xl transition-all ${
              isActive('/helpdesk')
                ? 'text-cyan-400 bg-violet-600/20 border border-cyan-400/40 shadow-sm'
                : 'text-slate-300 hover:text-white hover:bg-white/5'
            }`}
          >
            <LifeBuoy className="w-3.5 h-3.5 text-pink-400" />
            <span>Helpdesk</span>
          </Link>

          {/* More Modules Dropdown */}
          <div className="relative">
            <button
              onClick={() => setMoreDropdownOpen(!moreDropdownOpen)}
              className="flex items-center gap-1 px-2.5 py-1.5 rounded-xl text-slate-300 hover:text-white hover:bg-white/5 transition-all"
            >
              <span>More Modules</span>
              <ChevronDown className="w-3 h-3 text-slate-400" />
            </button>

            {moreDropdownOpen && (
              <div className="absolute left-0 mt-2 w-52 rounded-2xl bg-[#101A2C] border border-white/15 shadow-2xl py-2 z-50 animate-slideUp">
                <Link
                  to="/planner"
                  onClick={() => setMoreDropdownOpen(false)}
                  className="flex items-center gap-2 px-3.5 py-2 text-xs text-slate-200 hover:bg-white/5 hover:text-cyan-300"
                >
                  <CalendarDays className="w-4 h-4 text-cyan-400" />
                  <span>Academic Planner</span>
                </Link>
                <Link
                  to="/marketplace"
                  onClick={() => setMoreDropdownOpen(false)}
                  className="flex items-center gap-2 px-3.5 py-2 text-xs text-slate-200 hover:bg-white/5 hover:text-emerald-300"
                >
                  <ShoppingBag className="w-4 h-4 text-emerald-400" />
                  <span>Student Marketplace</span>
                </Link>
                <Link
                  to="/polls"
                  onClick={() => setMoreDropdownOpen(false)}
                  className="flex items-center gap-2 px-3.5 py-2 text-xs text-slate-200 hover:bg-white/5 hover:text-violet-300"
                >
                  <Vote className="w-4 h-4 text-violet-400" />
                  <span>Polls & Feedback</span>
                </Link>
                <Link
                  to="/network"
                  onClick={() => setMoreDropdownOpen(false)}
                  className="flex items-center gap-2 px-3.5 py-2 text-xs text-slate-200 hover:bg-white/5 hover:text-blue-300"
                >
                  <Users2 className="w-4 h-4 text-blue-400" />
                  <span>Student Network</span>
                </Link>
                <Link
                  to="/lost-found"
                  onClick={() => setMoreDropdownOpen(false)}
                  className="flex items-center gap-2 px-3.5 py-2 text-xs text-slate-200 hover:bg-white/5 hover:text-amber-300"
                >
                  <HelpCircle className="w-4 h-4 text-amber-400" />
                  <span>Lost & Found</span>
                </Link>
              </div>
            )}
          </div>

          {/* Super Admin Direct Link */}
          {isSuperAdmin && (
            <Link
              to="/super-admin"
              className="flex items-center gap-1 px-2.5 py-1 rounded-xl text-xs font-bold bg-red-500/20 text-red-400 border border-red-500/40 hover:bg-red-500/30 transition-all ml-1"
            >
              <Building className="w-3.5 h-3.5" />
              <span>SaaS Console</span>
            </Link>
          )}

          {/* Event Admin Link */}
          {isAdmin && (
            <Link
              to="/admin"
              className="flex items-center gap-1 px-2.5 py-1 rounded-xl text-xs font-bold bg-violet-600/20 text-cyan-300 border border-violet-500/40 hover:bg-violet-600/30 transition-all"
            >
              <Shield className="w-3.5 h-3.5" />
              <span>Admin</span>
            </Link>
          )}
        </nav>

        {/* Right Area: User Menu / Auth Buttons */}
        <div className="hidden md:flex items-center gap-3">
          {isAuthenticated ? (
            <div className="relative">
              <button
                onClick={() => setUserDropdownOpen(!userDropdownOpen)}
                className="flex items-center gap-2.5 p-1.5 pr-3 rounded-full bg-[#101A2C] border border-white/10 hover:border-violet-500/50 transition-all"
              >
                <div className="w-7 h-7 rounded-full bg-gradient-to-tr from-violet-600 to-cyan-400 flex items-center justify-center text-white text-xs font-bold">
                  {user?.full_name?.charAt(0).toUpperCase() || 'U'}
                </div>
                <div className="text-left hidden lg:block">
                  <p className="text-xs font-semibold text-white leading-tight truncate max-w-[110px]">
                    {user?.full_name?.split(' ')[0]}
                  </p>
                  <p className="text-[10px] text-cyan-400 leading-none capitalize">
                    {user?.role ? user.role.replace('_', ' ') : 'Student'}
                  </p>
                </div>
                <ChevronDown className="w-3.5 h-3.5 text-slate-400" />
              </button>

              {userDropdownOpen && (
                <div className="absolute right-0 mt-2 w-52 rounded-2xl bg-[#101A2C] border border-white/15 shadow-2xl py-2 z-50 animate-slideUp">
                  <div className="px-4 py-2 border-b border-white/10">
                    <p className="text-xs font-bold text-white truncate">{user?.full_name}</p>
                    <p className="text-[11px] text-slate-400 truncate">{user?.email}</p>
                  </div>

                  <Link
                    to="/profile"
                    onClick={() => setUserDropdownOpen(false)}
                    className="flex items-center gap-2 px-4 py-2 text-xs font-medium text-slate-200 hover:bg-white/5 hover:text-white"
                  >
                    <User className="w-4 h-4 text-cyan-400" />
                    <span>My Profile</span>
                  </Link>
                  <Link
                    to="/dashboard"
                    onClick={() => setUserDropdownOpen(false)}
                    className="flex items-center gap-2 px-4 py-2 text-xs font-medium text-slate-200 hover:bg-white/5 hover:text-white"
                  >
                    <LayoutDashboard className="w-4 h-4 text-violet-400" />
                    <span>Dashboard</span>
                  </Link>
                  <Link
                    to="/my-registrations"
                    onClick={() => setUserDropdownOpen(false)}
                    className="flex items-center gap-2 px-4 py-2 text-xs font-medium text-slate-200 hover:bg-white/5 hover:text-white"
                  >
                    <Ticket className="w-4 h-4 text-pink-400" />
                    <span>My Tickets</span>
                  </Link>

                  {isSuperAdmin && (
                    <Link
                      to="/super-admin"
                      onClick={() => setUserDropdownOpen(false)}
                      className="flex items-center gap-2 px-4 py-2 text-xs font-medium text-red-400 hover:bg-red-500/10"
                    >
                      <Building className="w-4 h-4" />
                      <span>SaaS Master Console</span>
                    </Link>
                  )}

                  <div className="border-t border-white/10 my-1" />

                  <button
                    onClick={() => {
                      setUserDropdownOpen(false);
                      handleLogout();
                    }}
                    className="w-full flex items-center gap-2 px-4 py-2 text-xs font-medium text-red-400 hover:bg-red-500/10 transition"
                  >
                    <LogOut className="w-4 h-4" />
                    <span>Sign Out</span>
                  </button>
                </div>
              )}
            </div>
          ) : (
            <div className="flex items-center gap-2">
              <Link
                to="/login"
                className="px-3.5 py-1.5 rounded-xl text-xs font-semibold text-white hover:text-cyan-300 hover:bg-white/5 transition"
              >
                Sign In
              </Link>
              <Link
                to="/register"
                className="px-3.5 py-1.5 rounded-xl text-xs font-bold text-white bg-gradient-to-r from-violet-600 to-cyan-500 shadow-md hover:opacity-90 transition"
              >
                Join Campus
              </Link>
            </div>
          )}
        </div>

        {/* Mobile menu button */}
        <div className="xl:hidden flex items-center">
          <button
            onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
            className="p-2 rounded-xl text-slate-400 hover:text-white hover:bg-white/5 transition"
          >
            {mobileMenuOpen ? <X className="w-6 h-6" /> : <Menu className="w-6 h-6" />}
          </button>
        </div>
      </div>

      {/* Mobile drawer */}
      {mobileMenuOpen && (
        <div className="xl:hidden bg-[#070B14]/95 backdrop-blur-2xl border-b border-white/10 px-4 pt-3 pb-6 space-y-2 max-h-[80vh] overflow-y-auto">
          <Link
            to="/events"
            onClick={() => setMobileMenuOpen(false)}
            className="flex items-center gap-2 px-3 py-2 rounded-xl text-sm font-semibold text-white hover:bg-white/5"
          >
            <Compass className="w-4 h-4 text-cyan-400" />
            <span>Discover Events</span>
          </Link>
          <Link
            to="/feed"
            onClick={() => setMobileMenuOpen(false)}
            className="flex items-center gap-2 px-3 py-2 rounded-xl text-sm font-semibold text-white hover:bg-white/5"
          >
            <Bell className="w-4 h-4 text-amber-400" />
            <span>Campus Feed</span>
          </Link>
          <Link
            to="/clubs"
            onClick={() => setMobileMenuOpen(false)}
            className="flex items-center gap-2 px-3 py-2 rounded-xl text-sm font-semibold text-white hover:bg-white/5"
          >
            <Users className="w-4 h-4 text-violet-400" />
            <span>Clubs & Societies</span>
          </Link>
          <Link
            to="/resources"
            onClick={() => setMobileMenuOpen(false)}
            className="flex items-center gap-2 px-3 py-2 rounded-xl text-sm font-semibold text-white hover:bg-white/5"
          >
            <BookOpen className="w-4 h-4 text-emerald-400" />
            <span>Resource Hub</span>
          </Link>
          <Link
            to="/facilities"
            onClick={() => setMobileMenuOpen(false)}
            className="flex items-center gap-2 px-3 py-2 rounded-xl text-sm font-semibold text-white hover:bg-white/5"
          >
            <Building2 className="w-4 h-4 text-cyan-400" />
            <span>Facility Bookings</span>
          </Link>
          <Link
            to="/helpdesk"
            onClick={() => setMobileMenuOpen(false)}
            className="flex items-center gap-2 px-3 py-2 rounded-xl text-sm font-semibold text-white hover:bg-white/5"
          >
            <LifeBuoy className="w-4 h-4 text-pink-400" />
            <span>Helpdesk Support</span>
          </Link>
          <Link
            to="/planner"
            onClick={() => setMobileMenuOpen(false)}
            className="flex items-center gap-2 px-3 py-2 rounded-xl text-sm font-semibold text-white hover:bg-white/5"
          >
            <CalendarDays className="w-4 h-4 text-cyan-400" />
            <span>Academic Planner</span>
          </Link>
          <Link
            to="/marketplace"
            onClick={() => setMobileMenuOpen(false)}
            className="flex items-center gap-2 px-3 py-2 rounded-xl text-sm font-semibold text-white hover:bg-white/5"
          >
            <ShoppingBag className="w-4 h-4 text-emerald-400" />
            <span>Student Marketplace</span>
          </Link>
          <Link
            to="/polls"
            onClick={() => setMobileMenuOpen(false)}
            className="flex items-center gap-2 px-3 py-2 rounded-xl text-sm font-semibold text-white hover:bg-white/5"
          >
            <Vote className="w-4 h-4 text-violet-400" />
            <span>Polls & Feedback</span>
          </Link>
          <Link
            to="/network"
            onClick={() => setMobileMenuOpen(false)}
            className="flex items-center gap-2 px-3 py-2 rounded-xl text-sm font-semibold text-white hover:bg-white/5"
          >
            <Users2 className="w-4 h-4 text-blue-400" />
            <span>Student Network</span>
          </Link>
          <Link
            to="/lost-found"
            onClick={() => setMobileMenuOpen(false)}
            className="flex items-center gap-2 px-3 py-2 rounded-xl text-sm font-semibold text-white hover:bg-white/5"
          >
            <HelpCircle className="w-4 h-4 text-amber-400" />
            <span>Lost & Found</span>
          </Link>

          {isSuperAdmin && (
            <Link
              to="/super-admin"
              onClick={() => setMobileMenuOpen(false)}
              className="flex items-center gap-2 px-3 py-2 rounded-xl text-sm font-bold text-red-400 bg-red-500/10"
            >
              <Building className="w-4 h-4" />
              <span>SaaS Master Console</span>
            </Link>
          )}

          {isAuthenticated ? (
            <button
              onClick={() => {
                setMobileMenuOpen(false);
                handleLogout();
              }}
              className="w-full text-left flex items-center gap-2 px-3 py-2 rounded-xl text-sm font-semibold text-red-400 hover:bg-white/5"
            >
              <LogOut className="w-4 h-4" />
              <span>Sign Out</span>
            </button>
          ) : (
            <div className="pt-2 flex flex-col gap-2">
              <Link
                to="/login"
                onClick={() => setMobileMenuOpen(false)}
                className="w-full text-center py-2 rounded-xl text-sm font-semibold bg-[#101A2C] text-white border border-white/10"
              >
                Sign In
              </Link>
            </div>
          )}
        </div>
      )}
    </header>
  );
};
