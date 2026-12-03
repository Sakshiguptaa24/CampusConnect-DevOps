import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import api from '@/lib/api';
import { LoadingSpinner } from '@/components/shared/LoadingSpinner';
import { EmptyState } from '@/components/shared/EmptyState';
import { ConfirmDialog } from '@/components/shared/ConfirmDialog';
import {
  Ticket,
  QrCode,
  Calendar,
  Clock,
  MapPin,
  XCircle,
  CheckCircle2,
  AlertTriangle,
  ArrowRight,
} from 'lucide-react';
import { formatDate, formatTime } from '@/lib/utils';

export const MyRegistrationsPage: React.FC = () => {
  const [registrations, setRegistrations] = useState<any[]>([]);
  const [activeTab, setActiveTab] = useState<'all' | 'confirmed' | 'waitlisted' | 'attended' | 'cancelled'>('all');
  const [isLoading, setIsLoading] = useState(true);
  const [cancelModalOpen, setCancelModalOpen] = useState(false);
  const [selectedReg, setSelectedReg] = useState<any>(null);
  const [actionError, setActionError] = useState<string | null>(null);

  const fetchRegistrations = () => {
    setIsLoading(true);
    api
      .get('/registrations/my')
      .then((res) => setRegistrations(res.data))
      .catch(() => setRegistrations([]))
      .finally(() => setIsLoading(false));
  };

  useEffect(() => {
    fetchRegistrations();
  }, []);

  const handleCancelClick = (reg: any) => {
    setSelectedReg(reg);
    setCancelModalOpen(true);
  };

  const handleConfirmCancel = async () => {
    if (!selectedReg) return;
    setCancelModalOpen(false);
    setActionError(null);
    try {
      await api.delete(`/registrations/${selectedReg.event_id}`);
      fetchRegistrations();
    } catch (err: any) {
      setActionError(err.response?.data?.detail || 'Failed to cancel registration.');
    }
  };

  const filteredRegistrations = registrations.filter((reg) => {
    if (activeTab === 'all') return true;
    return reg.status === activeTab;
  });

  const tabCounts = {
    all: registrations.length,
    confirmed: registrations.filter((r) => r.status === 'confirmed').length,
    waitlisted: registrations.filter((r) => r.status === 'waitlisted').length,
    attended: registrations.filter((r) => r.status === 'attended').length,
    cancelled: registrations.filter((r) => r.status === 'cancelled').length,
  };

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-10 space-y-8 animate-fadeIn">
      {/* Header */}
      <div className="pb-6 border-b border-dark-border">
        <h1 className="text-3xl font-black text-dark-text tracking-tight">My Event Passes</h1>
        <p className="text-xs sm:text-sm text-dark-muted mt-1">
          Manage your confirmed registrations, waitlist status, and digital QR passes
        </p>
      </div>

      {actionError && (
        <div className="p-4 rounded-2xl bg-rose-950/60 border border-rose-800/40 text-rose-300 text-xs flex items-center gap-2 animate-fadeIn">
          <AlertTriangle className="w-4 h-4 flex-shrink-0 text-rose-400" />
          <span>{actionError}</span>
        </div>
      )}

      {/* Filter Tabs */}
      <div className="flex items-center gap-2 overflow-x-auto border-b border-dark-border pb-px scrollbar-none">
        {(
          [
            { id: 'all', label: 'All Passes' },
            { id: 'confirmed', label: 'Confirmed' },
            { id: 'waitlisted', label: 'Waitlisted' },
            { id: 'attended', label: 'Attended' },
            { id: 'cancelled', label: 'Cancelled' },
          ] as const
        ).map((tab) => {
          const active = activeTab === tab.id;
          return (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`pb-3 px-4 text-xs font-bold transition-all relative whitespace-nowrap flex items-center gap-2 ${active
                ? 'text-primary-400 border-b-2 border-primary-500'
                : 'text-dark-muted hover:text-dark-text'
                }`}
            >
              <span>{tab.label}</span>
              <span
                className={`text-[10px] px-2 py-0.5 rounded-full font-mono ${active
                  ? 'bg-primary-950/80 text-primary-300 border border-primary-700/50'
                  : 'bg-dark-surface text-dark-muted'
                  }`}
              >
                {tabCounts[tab.id]}
              </span>
            </button>
          );
        })}
      </div>

      {/* Content Grid */}
      {isLoading ? (
        <LoadingSpinner text="Retrieving your passes..." className="py-20" />
      ) : filteredRegistrations.length === 0 ? (
        <EmptyState
          title={`No ${activeTab === 'all' ? '' : activeTab} passes found`}
          description="You don't have any passes in this category. Explore upcoming campus events to get tickets."
          actionLabel="Browse Events Catalog"
          onAction={() => { }}
        />
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {filteredRegistrations.map((reg) => {
            const isConfirmed = reg.status === 'confirmed';
            const isWaitlisted = reg.status === 'waitlisted';
            const isAttended = reg.status === 'attended';
            const isCancelled = reg.status === 'cancelled';

            return (
              <div
                key={reg.id}
                className="bg-dark-card rounded-3xl border border-dark-border p-6 shadow-card hover:border-primary-500/40 transition-all flex flex-col justify-between"
              >
                <div>
                  <div className="flex items-center justify-between mb-4">
                    <span
                      className={`px-3 py-1 rounded-full text-xs font-bold tracking-wide border uppercase ${isConfirmed
                        ? 'bg-emerald-950/70 border-emerald-700/50 text-emerald-300'
                        : isWaitlisted
                          ? 'bg-amber-950/70 border-amber-700/50 text-amber-300'
                          : isAttended
                            ? 'bg-cyan-950/70 border-cyan-700/50 text-cyan-300'
                            : 'bg-rose-950/70 border-rose-700/50 text-rose-300'
                        }`}
                    >
                      {isWaitlisted
                        ? `Waitlist #${reg.waitlist_position}`
                        : isConfirmed
                          ? 'Confirmed Pass'
                          : isAttended
                            ? 'Attended'
                            : 'Cancelled'}
                    </span>
                    <span className="text-[10px] text-dark-muted font-mono">
                      ID #{reg.id}
                    </span>
                  </div>

                  <h3 className="text-base font-bold text-dark-text line-clamp-1 mb-2">
                    {reg.event_title}
                  </h3>

                  <div className="space-y-2 text-xs text-dark-muted">
                    <div className="flex items-center gap-2">
                      <Calendar className="w-3.5 h-3.5 text-primary-400" />
                      <span className="text-dark-text/90">{formatDate(reg.event_date)}</span>
                      <span>•</span>
                      <Clock className="w-3.5 h-3.5 text-primary-400" />
                      <span>{formatTime(reg.event_time)}</span>
                    </div>
                    {reg.event_location && (
                      <div className="flex items-center gap-2">
                        <MapPin className="w-3.5 h-3.5 text-accent-sky" />
                        <span className="truncate">{reg.event_location}</span>
                      </div>
                    )}
                  </div>
                </div>

                <div className="mt-6 pt-4 border-t border-dark-border flex items-center justify-between gap-2">
                  {reg.qr_code && !isCancelled ? (
                    <Link
                      to={`/ticket/${reg.qr_code}`}
                      className="inline-flex items-center gap-1.5 px-3.5 py-2 bg-primary-600 hover:bg-primary-500 text-white rounded-xl text-xs font-bold shadow-sm transition-all"
                    >
                      <QrCode className="w-4 h-4" />
                      <span>Open Pass</span>
                    </Link>
                  ) : (
                    <span className="text-xs text-dark-muted font-mono">Pass Void</span>
                  )}

                  {!isCancelled && !isAttended && (
                    <button
                      onClick={() => handleCancelClick(reg)}
                      className="px-3 py-2 text-xs font-semibold text-rose-400 hover:text-rose-300 hover:bg-rose-950/40 border border-transparent hover:border-rose-900/50 rounded-xl transition-colors"
                    >
                      Cancel
                    </button>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      )}

      {/* Cancel Confirmation Dialog */}
      <ConfirmDialog
        isOpen={cancelModalOpen}
        title="Cancel This Pass?"
        message={`Are you sure you want to cancel your pass for "${selectedReg?.event_title}"? Your seat will be returned to the pool and promoted to the waitlist immediately.`}
        confirmLabel="Yes, Cancel Pass"
        cancelLabel="Keep Pass"
        isDestructive={true}
        onConfirm={handleConfirmCancel}
        onCancel={() => setCancelModalOpen(false)}
      />
    </div>
  );
};
