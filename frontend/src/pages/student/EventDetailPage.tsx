import React, { useState, useEffect } from 'react';
import { useParams, useNavigate, Link } from 'react-router-dom';
import api from '@/lib/api';
import { useAuth } from '@/contexts/AuthContext';
import { useRegistrations } from '@/hooks/useRegistrations';
import { LoadingSpinner } from '@/components/shared/LoadingSpinner';
import { ConfirmDialog } from '@/components/shared/ConfirmDialog';
import type { Event, Registration } from '@/types';
import {
  Calendar,
  Clock,
  MapPin,
  Users,
  ArrowLeft,
  CheckCircle2,
  AlertTriangle,
  QrCode,
  Share2,
  Sparkles,
  Zap,
  Info,
} from 'lucide-react';
import { formatDate, formatTime, getCategoryIcon, getCategoryColor, getEventImage } from '@/lib/utils';

export const EventDetailPage: React.FC = () => {
  const { eventId } = useParams<{ eventId: string }>();
  const navigate = useNavigate();
  const { isAuthenticated, user } = useAuth();
  const { registerForEvent, cancelRegistration } = useRegistrations();

  const [event, setEvent] = useState<Event | null>(null);
  const [existingReg, setExistingReg] = useState<Registration | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [cancelModalOpen, setCancelModalOpen] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);

  const fetchEventData = async () => {
    if (!eventId) return;
    setIsLoading(true);
    try {
      const res = await api.get<Event>(`/events/${eventId}`);
      setEvent(res.data);

      if (isAuthenticated) {
        const regsRes = await api.get<any[]>('/registrations/my');
        const userReg = regsRes.data.find(
          (r: any) => r.event_id === parseInt(eventId) && r.status !== 'cancelled'
        );
        setExistingReg(userReg || null);
      }
    } catch {
      setErrorMsg('Event could not be loaded.');
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchEventData();
  }, [eventId, isAuthenticated]);

  const handleRegister = async () => {
    if (!isAuthenticated) {
      navigate('/login', { state: { from: { pathname: `/events/${eventId}` } } });
      return;
    }
    if (!event) return;

    setIsSubmitting(true);
    setErrorMsg(null);
    try {
      const newReg = await registerForEvent(event.id);
      navigate(`/registration/confirm/${newReg.id}`, { state: { event, registration: newReg } });
    } catch (err: any) {
      setErrorMsg(err.response?.data?.detail || 'Registration failed.');
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleConfirmCancel = async () => {
    if (!event) return;
    setIsSubmitting(true);
    setCancelModalOpen(false);
    try {
      await cancelRegistration(event.id);
      setExistingReg(null);
      await fetchEventData();
    } catch (err: any) {
      setErrorMsg(err.response?.data?.detail || 'Failed to cancel registration.');
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleShare = () => {
    if (navigator.clipboard) {
      navigator.clipboard.writeText(window.location.href);
      setCopied(true);
      setTimeout(() => setCopied(false), 2500);
    }
  };

  if (isLoading) {
    return <LoadingSpinner text="Fetching event details..." className="py-24" />;
  }

  if (!event) {
    return (
      <div className="max-w-3xl mx-auto px-4 py-20 text-center">
        <h2 className="text-xl font-bold text-dark-text">Event Not Found</h2>
        <p className="text-xs text-dark-muted mt-2">The requested event does not exist or has ended.</p>
        <Link
          to="/events"
          className="mt-6 inline-flex items-center gap-2 px-5 py-2.5 bg-primary-600 text-white rounded-xl text-xs font-bold shadow-glow-primary"
        >
          <ArrowLeft className="w-4 h-4" /> Back to Events Catalog
        </Link>
      </div>
    );
  }

  const isFull = event.registered_count >= event.capacity;
  const remainingSeats = Math.max(0, event.capacity - event.registered_count);
  const fillPercentage = Math.min(100, Math.round((event.registered_count / event.capacity) * 100));

  return (
    <div className="max-w-5xl mx-auto px-4 sm:px-6 lg:px-8 py-10 space-y-8 animate-fadeIn">
      {/* Navigation Breadcrumb */}
      <div className="flex items-center justify-between">
        <Link
          to="/events"
          className="inline-flex items-center gap-2 text-xs font-bold text-dark-muted hover:text-primary-400 transition-colors"
        >
          <ArrowLeft className="w-4 h-4" />
          <span>Back to Events Catalog</span>
        </Link>
        <button
          onClick={handleShare}
          className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-dark-card border border-dark-border text-xs font-semibold text-dark-muted hover:text-dark-text transition-colors"
        >
          <Share2 className="w-3.5 h-3.5" />
          <span>{copied ? 'Link Copied!' : 'Share Event'}</span>
        </button>
      </div>

      {errorMsg && (
        <div className="p-4 rounded-2xl bg-rose-950/60 border border-rose-800/40 text-rose-300 text-xs flex items-center gap-2 animate-fadeIn">
          <AlertTriangle className="w-5 h-5 flex-shrink-0 text-rose-400" />
          <span>{errorMsg}</span>
        </div>
      )}

      {/* Main Grid: 2 cols left for details, 1 col right for registration card */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        {/* Left 2 Cols: Event Info */}
        <div className="lg:col-span-2 space-y-8">
          {/* Hero Banner Image */}
          <div className="h-72 sm:h-96 w-full rounded-3xl overflow-hidden bg-dark-card relative shadow-2xl border border-dark-border">
            <img
              src={getEventImage(event.title, event.category, event.image_url)}
              alt={event.title}
              className="w-full h-full object-cover"
            />
            <div className="absolute inset-0 bg-gradient-to-t from-dark-card via-transparent to-transparent opacity-90" />
            <div className="absolute top-4 left-4">
              <span
                className={`px-3.5 py-1.5 rounded-full text-xs font-bold border backdrop-blur-md shadow-sm ${getCategoryColor(
                  event.category
                )}`}
              >
                {getCategoryIcon(event.category)} {event.category}
              </span>
            </div>
            {isFull && (
              <div className="absolute top-4 right-4">
                <span className="px-3 py-1.5 bg-amber-950/80 border border-amber-700/60 text-amber-300 rounded-full text-xs font-bold backdrop-blur-md shadow-sm">
                  Priority Waitlist Active
                </span>
              </div>
            )}
          </div>

          {/* Description & Overview */}
          <div className="bg-dark-card border border-dark-border rounded-3xl p-6 sm:p-8 space-y-6">
            <div>
              <h1 className="text-2xl sm:text-3xl font-black text-dark-text tracking-tight">
                {event.title}
              </h1>
              <div className="mt-3 flex flex-wrap items-center gap-4 text-xs text-dark-muted">
                <div className="flex items-center gap-1.5">
                  <Calendar className="w-4 h-4 text-primary-400" />
                  <span className="font-semibold text-dark-text">{formatDate(event.date)}</span>
                </div>
                <span>•</span>
                <div className="flex items-center gap-1.5">
                  <Clock className="w-4 h-4 text-primary-400" />
                  <span>
                    {formatTime(event.time)}
                    {event.end_time ? ` - ${formatTime(event.end_time)}` : ''}
                  </span>
                </div>
                <span>•</span>
                <div className="flex items-center gap-1.5">
                  <MapPin className="w-4 h-4 text-accent-sky" />
                  <span className="truncate">{event.location}</span>
                </div>
              </div>
            </div>

            <div className="pt-6 border-t border-dark-border">
              <h3 className="text-sm font-bold text-dark-text uppercase tracking-wider mb-3">
                About This Event
              </h3>
              <p className="text-xs sm:text-sm text-dark-muted leading-relaxed whitespace-pre-line">
                {event.description}
              </p>
            </div>

            <div className="pt-6 border-t border-dark-border grid grid-cols-1 sm:grid-cols-2 gap-4 text-xs">
              <div className="bg-dark-surface/60 p-4 rounded-2xl border border-dark-border">
                <span className="text-dark-muted font-medium block mb-1">Entry Pass Policy</span>
                <p className="text-dark-text font-bold">1 Free Ticket per Student ID</p>
              </div>
              <div className="bg-dark-surface/60 p-4 rounded-2xl border border-dark-border">
                <span className="text-dark-muted font-medium block mb-1">Check-In Method</span>
                <p className="text-dark-text font-bold">Encrypted Digital QR Pass</p>
              </div>
            </div>
          </div>
        </div>

        {/* Right Col: Registration Card */}
        <div className="space-y-6">
          <div className="bg-dark-card border border-dark-border rounded-3xl p-6 shadow-2xl sticky top-24 space-y-6">
            <h3 className="text-base font-black text-dark-text tracking-tight">
              Registration Status
            </h3>

            {/* Capacity Meter */}
            <div className="space-y-2">
              <div className="flex items-center justify-between text-xs">
                <span className="text-dark-muted flex items-center gap-1">
                  <Users className="w-3.5 h-3.5 text-primary-400" />
                  <span>Seats Booked</span>
                </span>
                <span className="font-mono text-dark-text font-bold text-xs">
                  {event.registered_count} / {event.capacity}
                </span>
              </div>
              <div className="w-full h-2 bg-slate-800 rounded-full overflow-hidden">
                <div
                  className={`h-full rounded-full transition-all duration-500 ${fillPercentage >= 100
                      ? 'bg-amber-500'
                      : fillPercentage >= 80
                        ? 'bg-primary-500'
                        : 'bg-emerald-500'
                    }`}
                  style={{ width: `${fillPercentage}%` }}
                />
              </div>
              <p className="text-[11px] text-dark-muted">
                {isFull
                  ? 'All general seats are reserved. Registering now places you on the automated priority waitlist queue.'
                  : `${remainingSeats} guaranteed seats remaining.`}
              </p>
            </div>

            {/* If user is already registered */}
            {existingReg ? (
              <div className="space-y-4 pt-4 border-t border-dark-border">
                <div
                  className={`p-4 rounded-2xl border text-xs ${existingReg.status === 'confirmed'
                      ? 'bg-emerald-950/60 border-emerald-700/50 text-emerald-300'
                      : existingReg.status === 'waitlisted'
                        ? 'bg-amber-950/60 border-amber-700/50 text-amber-300'
                        : 'bg-cyan-950/60 border-cyan-700/50 text-cyan-300'
                    }`}
                >
                  <div className="flex items-center gap-2 font-bold mb-1">
                    <CheckCircle2 className="w-4 h-4" />
                    <span>
                      {existingReg.status === 'confirmed'
                        ? 'Confirmed Attendee Pass'
                        : existingReg.status === 'waitlisted'
                          ? `Waitlist Position #${existingReg.waitlist_position}`
                          : 'Attendance Verified'}
                    </span>
                  </div>
                  <p className="text-[11px] opacity-90 leading-relaxed">
                    {existingReg.status === 'confirmed'
                      ? 'You have a guaranteed entry seat for this event.'
                      : existingReg.status === 'waitlisted'
                        ? 'If another attendee cancels, you will automatically be promoted to confirmed status.'
                        : 'You checked in successfully at the venue gate.'}
                  </p>
                </div>

                {existingReg.qr_code && (
                  <Link
                    to={`/ticket/${existingReg.qr_code}`}
                    className="w-full py-3 px-4 rounded-xl bg-primary-600 hover:bg-primary-500 text-white font-bold text-xs flex items-center justify-center gap-2 shadow-glow-primary transition-all active:scale-[0.98]"
                  >
                    <QrCode className="w-4 h-4" />
                    <span>Open My Digital QR Pass</span>
                  </Link>
                )}

                {existingReg.status !== 'attended' && (
                  <button
                    onClick={() => setCancelModalOpen(true)}
                    disabled={isSubmitting}
                    className="w-full py-2.5 px-4 rounded-xl bg-dark-surface hover:bg-rose-950/40 border border-dark-border hover:border-rose-800/40 text-rose-400 font-semibold text-xs transition-colors"
                  >
                    Cancel Registration
                  </button>
                )}
              </div>
            ) : (
              /* Register Action */
              <div className="space-y-3 pt-4 border-t border-dark-border">
                <button
                  onClick={handleRegister}
                  disabled={isSubmitting}
                  className="w-full py-3.5 px-5 rounded-xl bg-gradient-to-r from-primary-600 to-indigo-600 hover:from-primary-500 hover:to-indigo-500 text-white font-bold text-xs shadow-md shadow-primary-950/60 hover:shadow-glow-primary transition-all active:scale-[0.98] disabled:opacity-50"
                >
                  {isSubmitting
                    ? 'Processing...'
                    : isFull
                      ? 'Join Priority Waitlist Queue'
                      : 'Confirm Event Registration'}
                </button>
                {!isAuthenticated && (
                  <p className="text-[10px] text-dark-muted text-center">
                    You will be redirected to sign in with your student email.
                  </p>
                )}
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Cancel Confirmation Modal */}
      <ConfirmDialog
        isOpen={cancelModalOpen}
        title="Cancel Event Registration?"
        message={`Are you sure you want to cancel your pass for "${event.title}"? Your seat will be released and automatically granted to the next student waiting on the waitlist.`}
        confirmLabel="Yes, Release My Seat"
        cancelLabel="Keep My Registration"
        isDestructive={true}
        onConfirm={handleConfirmCancel}
        onCancel={() => setCancelModalOpen(false)}
      />
    </div>
  );
};
