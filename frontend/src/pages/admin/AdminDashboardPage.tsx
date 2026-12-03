import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import api from '@/lib/api';
import { LoadingSpinner } from '@/components/shared/LoadingSpinner';
import { StatsCard } from '@/components/shared/StatsCard';
import {
  Calendar,
  Users,
  CheckCircle2,
  TrendingUp,
  Plus,
  QrCode,
  FileDown,
  ArrowRight,
  Shield,
  Layers,
  Sparkles,
} from 'lucide-react';
import {
  ResponsiveContainer,
  AreaChart,
  Area,
  XAxis,
  YAxis,
  Tooltip,
  PieChart,
  Pie,
  Cell,
} from 'recharts';
import { formatDate, getCategoryColor } from '@/lib/utils';

export const AdminDashboardPage: React.FC = () => {
  const [stats, setStats] = useState<any>(null);
  const [trends, setTrends] = useState<any[]>([]);
  const [categories, setCategories] = useState<any[]>([]);
  const [recentEvents, setRecentEvents] = useState<any[]>([]);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    Promise.all([
      api.get('/analytics/dashboard'),
      api.get('/analytics/trends'),
      api.get('/analytics/categories'),
      api.get('/events?page=1&page_size=5'),
    ])
      .then(([dashRes, trendsRes, catRes, eventsRes]) => {
        setStats(dashRes.data);
        setTrends(trendsRes.data.trends || trendsRes.data || []);
        setCategories(catRes.data.categories || catRes.data || []);
        const evItems = eventsRes.data.events || eventsRes.data.items || [];
        setRecentEvents(evItems);
      })
      .catch(console.error)
      .finally(() => setIsLoading(false));
  }, []);

  const COLORS = ['#8B5CF6', '#22D3EE', '#3B82F6', '#D946EF', '#22C55E', '#F59E0B'];

  if (isLoading) {
    return <LoadingSpinner text="Aggregating admin telemetry..." className="py-24" />;
  }

  return (
    <div className="space-y-8 animate-fadeIn max-w-7xl mx-auto">
      {/* Page Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 pb-6 border-b border-white/10">
        <div>
          <div className="flex items-center gap-2 text-futuristic-cyan text-xs font-bold uppercase tracking-wider mb-1">
            <Sparkles className="w-3.5 h-3.5 text-futuristic-violet" />
            <span>Campus Operations & Analytics</span>
          </div>
          <h1 className="text-3xl font-extrabold text-white tracking-tight">
            Executive <span className="ai-gradient-text">Overview</span>
          </h1>
          <p className="text-xs sm:text-sm text-dark-muted mt-1">
            Real-time telemetry, registration momentum, and attendee verification stats across all departments.
          </p>
        </div>

        <div className="flex items-center gap-3">
          <Link
            to="/admin/events"
            className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-gradient-to-r from-futuristic-violet to-futuristic-cyan text-white text-xs font-bold shadow-glow-violet/30 hover:brightness-110 transition"
          >
            <Plus className="w-4 h-4" />
            <span>Create New Event</span>
          </Link>
          <Link
            to="/admin/attendance"
            className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-dark-card hover:bg-dark-surface border border-white/10 text-white text-xs font-semibold transition"
          >
            <QrCode className="w-4 h-4 text-futuristic-cyan" />
            <span>Gate Scanner</span>
          </Link>
        </div>
      </div>

      {/* 4 KPI Metrics */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5">
        <StatsCard
          title="Total Events"
          value={stats?.total_events || stats?.active_events || 0}
          icon={Calendar}
          color="indigo"
          description="Active and scheduled"
        />
        <StatsCard
          title="Total Registrations"
          value={stats?.total_registrations || 0}
          icon={Users}
          color="sky"
          description="Confirmed student seats"
        />
        <StatsCard
          title="Gate Validations"
          value={stats?.total_attended || 0}
          icon={CheckCircle2}
          color="emerald"
          description="Verified attendance check-ins"
        />
        <StatsCard
          title="Waitlist Queue"
          value={stats?.total_waitlisted || 0}
          icon={TrendingUp}
          color="amber"
          description="Pending promotion queue"
        />
      </div>

      {/* Analytics Charts Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Registration Momentum Area Chart */}
        <div className="lg:col-span-8 bg-dark-card border border-white/10 rounded-2xl p-6 shadow-card">
          <div className="flex items-center justify-between mb-6">
            <div>
              <h3 className="text-base font-bold text-white">Registration Momentum</h3>
              <p className="text-xs text-dark-muted">Velocity of student bookings over time</p>
            </div>
            <span className="text-[11px] font-semibold px-2.5 py-1 rounded-full bg-futuristic-violet/20 text-futuristic-cyan border border-futuristic-violet/30">
              Live Flow
            </span>
          </div>

          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={trends}>
                <defs>
                  <linearGradient id="regGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#8B5CF6" stopOpacity={0.6} />
                    <stop offset="95%" stopColor="#22D3EE" stopOpacity={0.0} />
                  </linearGradient>
                </defs>
                <XAxis
                  dataKey="date"
                  stroke="#64748B"
                  fontSize={11}
                  tickLine={false}
                  axisLine={{ stroke: 'rgba(148, 163, 184, 0.15)' }}
                />
                <YAxis
                  stroke="#64748B"
                  fontSize={11}
                  tickLine={false}
                  axisLine={{ stroke: 'rgba(148, 163, 184, 0.15)' }}
                />
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#101A2C',
                    borderColor: 'rgba(139, 92, 246, 0.3)',
                    borderRadius: '12px',
                    color: '#F8FAFC',
                    fontSize: '12px',
                  }}
                />
                <Area
                  type="monotone"
                  dataKey="registrations"
                  stroke="#8B5CF6"
                  strokeWidth={2}
                  fillOpacity={1}
                  fill="url(#regGrad)"
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Category Distribution Pie Chart */}
        <div className="lg:col-span-4 bg-dark-card border border-white/10 rounded-2xl p-6 shadow-card flex flex-col justify-between">
          <div>
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-base font-bold text-white">Categories</h3>
              <span className="text-xs text-dark-muted">{categories.length} total</span>
            </div>
            <p className="text-xs text-dark-muted mb-4">Event distribution by campus department</p>
          </div>

          <div className="h-52 w-full flex items-center justify-center">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={categories}
                  dataKey="count"
                  nameKey="category"
                  cx="50%"
                  cy="50%"
                  innerRadius={50}
                  outerRadius={75}
                  paddingAngle={4}
                >
                  {categories.map((_, index) => (
                    <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#101A2C',
                    borderColor: 'rgba(34, 211, 238, 0.3)',
                    borderRadius: '12px',
                    color: '#F8FAFC',
                    fontSize: '12px',
                  }}
                />
              </PieChart>
            </ResponsiveContainer>
          </div>

          <div className="grid grid-cols-2 gap-2 pt-2 border-t border-white/10">
            {categories.slice(0, 4).map((c, i) => (
              <div key={i} className="flex items-center gap-1.5 text-xs text-dark-muted">
                <span
                  className="w-2.5 h-2.5 rounded-full shrink-0"
                  style={{ backgroundColor: COLORS[i % COLORS.length] }}
                />
                <span className="truncate">{c.category}</span>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Recent Events Operational Table */}
      <div className="bg-dark-card border border-white/10 rounded-2xl p-6 shadow-card">
        <div className="flex items-center justify-between mb-6">
          <div>
            <h3 className="text-base font-bold text-white">Recent Events Management</h3>
            <p className="text-xs text-dark-muted">Quick monitoring of ongoing and upcoming venues</p>
          </div>
          <Link
            to="/admin/events"
            className="inline-flex items-center gap-1 text-xs font-bold text-futuristic-cyan hover:underline"
          >
            <span>Manage All Events</span>
            <ArrowRight className="w-3.5 h-3.5" />
          </Link>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-white/10 text-dark-muted uppercase tracking-wider text-[10px]">
                <th className="pb-3 font-semibold">Title</th>
                <th className="pb-3 font-semibold">Category</th>
                <th className="pb-3 font-semibold">Date</th>
                <th className="pb-3 font-semibold">Capacity</th>
                <th className="pb-3 font-semibold text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-white/5">
              {recentEvents.map((evt) => (
                <tr key={evt.id} className="hover:bg-dark-surface/50 transition">
                  <td className="py-3.5 pr-4 font-bold text-white">{evt.title}</td>
                  <td className="py-3.5 pr-4">
                    <span className={`px-2.5 py-0.5 rounded-full text-[10px] font-bold border ${getCategoryColor(evt.category)}`}>
                      {evt.category}
                    </span>
                  </td>
                  <td className="py-3.5 pr-4 text-dark-muted">{formatDate(evt.date)}</td>
                  <td className="py-3.5 pr-4 font-mono">
                    <span className="text-white font-bold">{evt.registered_count}</span>
                    <span className="text-dark-muted"> / {evt.capacity}</span>
                  </td>
                  <td className="py-3.5 text-right">
                    <Link
                      to={`/admin/participants?event=${evt.id}`}
                      className="inline-flex items-center gap-1 text-futuristic-cyan hover:underline font-semibold"
                    >
                      <span>Roster</span>
                      <ArrowRight className="w-3 h-3" />
                    </Link>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
