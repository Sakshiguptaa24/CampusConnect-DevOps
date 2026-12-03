import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { useAuth } from '@/contexts/AuthContext';
import api from '@/lib/api';
import { LoadingSpinner } from '@/components/shared/LoadingSpinner';
import { StatsCard } from '@/components/shared/StatsCard';
import { EmptyState } from '@/components/shared/EmptyState';
import {
  Ticket,
  CalendarCheck,
  Clock,
  CheckCircle2,
  Calendar,
  MapPin,
  ArrowRight,
  QrCode,
  Sparkles,
  Zap,
} from 'lucide-react';
import { formatDate, formatTime } from '@/lib/utils';

export const DashboardPage: React.FC = () => {
  const { user } = useAuth();
  const [registrations, setRegistrations] = useState<any[]>([]);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    api
      .get('/registrations/my')
      .then((res) => setRegistrations(res.data))
      .catch(() => setRegistrations([]))
      .finally(() => setIsLoading(false));
  }, []);

  const confirmedCount = registrations.filter((r) => r.status === 'confirmed').length;
  const attendedCount = registrations.filter((r) => r.status === 'attended').length;
  const waitlistedCount = registrations.filter((r) => r.status === 'waitlisted').length;
  const totalCount = registrations.filter((r) => r.status !== 'cancelled').length;

  const upcomingPasses = registrations.filter(
    (r) => r.status === 'confirmed' || r.status === 'waitlisted'
  );

  if (isLoading) {
    return <LoadingSpinner text="Loading student portal..." className="py-24" />;
  }

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-10 space-y-10 animate-fadeIn">
      {/* Welcome Hero Banner */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-6 border-b border-white/10">
        <div>
          <span className="text-xs font-bold uppercase tracking-wider text-futuristic-cyan flex items-center gap-1.5">
            <Sparkles className="w-3.5 h-3.5 text-futuristic-violet" />
            Student Space 2.0
          </span>
          <h1 className="text-3xl font-extrabold text-white tracking-tight mt-1">
            Welcome back, <span className="ai-gradient-text">{user?.full_name?.split(' ')[0] || 'Student'}</span>! 👋
          </h1>
          <p className="text-xs text-dark-muted mt-1">
            Department of {user?.department || 'Engineering'} • {user?.email}
          </p>
        </div>

        <Link
          to="/events"
          className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-gradient-to-r from-futuristic-violet via-futuristic-blue to-futuristic-cyan text-white font-bold text-xs shadow-glow-violet/30 hover:shadow-glow-cyan/50 hover:brightness-110 transition-all self-start sm:self-auto"
        >
          <Calendar className="w-4 h-4" />
          <span>Discover New Experiences</span>
        </Link>
      </div>

      {/* KPI Stats Grid */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6">
        <StatsCard
          title="Active Passes"
          value={totalCount}
          subtitle="Non-cancelled registrations"
          icon={Ticket}
          colorScheme="violet"
        />
        <StatsCard
          title="Confirmed Seats"
          value={confirmedCount}
          subtitle="Guaranteed Entry"
          icon={CalendarCheck}
          colorScheme="emerald"
        />
        <StatsCard
          title="Waitlisted"
          value={waitlistedCount}
          subtitle="In chronological queue"
          icon={Clock}
          colorScheme="amber"
        />
        <StatsCard
          title="Attended"
          value={attendedCount}
          subtitle="Verified check-ins"
          icon={CheckCircle2}
          colorScheme="cyan"
        />
      </div>

      {/* Upcoming Event Passes */}
      <div className="space-y-6">
        <div className="flex items-center justify-between">
          <div>
            <h2 className="text-xl font-bold text-white">Your Upcoming Passes</h2>
            <p className="text-xs text-dark-muted">Active tickets ready for venue gate verification</p>
          </div>
          <Link
            to="/my-registrations"
            className="text-xs font-bold text-futuristic-cyan hover:underline inline-flex items-center gap-1"
          >
            <span>View All Pass History</span>
            <ArrowRight className="w-3.5 h-3.5" />
          </Link>
        </div>

        {upcomingPasses.length === 0 ? (
          <EmptyState
            title="No Upcoming Events"
            description="You don't have any confirmed or waitlisted passes right now. Explore what is happening on campus!"
            actionLabel="Discover Events"
            onAction={() => (window.location.href = '/events')}
          />
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {upcomingPasses.map((reg) => {
              const isWaitlisted = reg.status === 'waitlisted';
              return (
                <div
                  key={reg.id}
                  className="bg-dark-card border border-white/10 rounded-2xl p-6 shadow-card hover:border-futuristic-violet/50 hover:shadow-glow-violet/20 transition-all flex flex-col justify-between"
                >
                  <div>
                    <div className="flex items-center justify-between mb-3">
                      <span className="px-2.5 py-0.5 rounded-full text-[10px] font-bold bg-futuristic-violet/20 text-futuristic-cyan border border-futuristic-violet/30">
                        {reg.event?.category || 'Event'}
                      </span>
                      <span
                        className={`px-2.5 py-0.5 rounded-full text-[10px] font-bold border ${
                          isWaitlisted
                            ? 'bg-amber-950/80 border-amber-500/50 text-amber-300'
                            : 'bg-emerald-950/80 border-emerald-500/50 text-emerald-300'
                        }`}
                      >
                        {isWaitlisted ? `Waitlist #${reg.waitlist_position || 1}` : 'Confirmed'}
                      </span>
                    </div>

                    <h3 className="text-base font-bold text-white mb-2 line-clamp-1">
                      {reg.event?.title}
                    </h3>

                    <div className="space-y-1.5 text-xs text-dark-muted mb-4">
                      <div className="flex items-center gap-2">
                        <Calendar className="w-3.5 h-3.5 text-futuristic-cyan shrink-0" />
                        <span className="text-white font-medium">
                          {formatDate(reg.event?.date)}
                        </span>
                        <span>•</span>
                        <Clock className="w-3.5 h-3.5 text-futuristic-violet shrink-0" />
                        <span>{formatTime(reg.event?.time)}</span>
                      </div>
                      <div className="flex items-center gap-2">
                        <MapPin className="w-3.5 h-3.5 text-futuristic-pink shrink-0" />
                        <span className="truncate">{reg.event?.location || 'Campus Center'}</span>
                      </div>
                    </div>
                  </div>

                  <div className="pt-4 border-t border-white/10 flex items-center justify-between">
                    <span className="text-[11px] font-mono text-dark-muted truncate max-w-[140px]">
                      {reg.qr_code?.slice(0, 10)}...
                    </span>
                    <Link
                      to={`/ticket/${reg.qr_code}`}
                      className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-xl bg-gradient-to-r from-futuristic-violet to-futuristic-cyan text-white text-xs font-bold shadow-glow-violet/20 hover:brightness-110 transition"
                    >
                      <QrCode className="w-3.5 h-3.5" />
                      <span>View Pass</span>
                    </Link>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
};
