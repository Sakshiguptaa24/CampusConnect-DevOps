import React, { useEffect, useState } from 'react';
import { useParams, Link, useLocation } from 'react-router-dom';
import QRCode from 'qrcode';
import { CheckCircle2, Clock, QrCode, ArrowRight, Calendar, MapPin, Sparkles } from 'lucide-react';
import { formatDate, formatTime } from '@/lib/utils';
import api from '@/lib/api';

export const RegistrationConfirmPage: React.FC = () => {
  const { regId } = useParams<{ regId: string }>();
  const location = useLocation();

  const stateData = (location.state as any) || {};
  const [event, setEvent] = useState<any>(stateData.event || null);
  const [registration, setRegistration] = useState<any>(stateData.registration || null);
  const [qrDataUrl, setQrDataUrl] = useState<string>('');

  useEffect(() => {
    if (!registration && regId) {
      api.get('/registrations/my').then((res) => {
        const found = res.data.find((r: any) => r.id === parseInt(regId));
        if (found) {
          setRegistration(found);
          setEvent({
            title: found.event_title,
            date: found.event_date,
            time: found.event_time,
            location: found.event_location,
          });
        }
      });
    }
  }, [regId, registration]);

  useEffect(() => {
    if (registration?.qr_code) {
      QRCode.toDataURL(registration.qr_code, {
        width: 256,
        margin: 2,
        color: {
          dark: '#090D16',
          light: '#FFFFFF',
        },
      })
        .then((url) => setQrDataUrl(url))
        .catch(console.error);
    }
  }, [registration]);

  const isWaitlisted = registration?.status === 'waitlisted';

  return (
    <div className="max-w-2xl mx-auto px-4 py-16 text-center animate-fadeIn">
      {/* Icon badge */}
      <div
        className={`w-20 h-20 rounded-3xl mx-auto flex items-center justify-center mb-6 shadow-2xl border ${
          isWaitlisted
            ? 'bg-amber-950/80 border-amber-700/60 text-amber-400'
            : 'bg-emerald-950/80 border-emerald-700/60 text-emerald-400 shadow-glow-primary'
        }`}
      >
        {isWaitlisted ? <Clock className="w-10 h-10" /> : <CheckCircle2 className="w-10 h-10" />}
      </div>

      <h1 className="text-3xl font-black text-dark-text tracking-tight">
        {isWaitlisted ? 'Added to Priority Waitlist!' : 'Registration Confirmed!'}
      </h1>

      <p className="mt-2 text-xs sm:text-sm text-dark-muted max-w-md mx-auto leading-relaxed">
        {isWaitlisted
          ? `You are in position #${registration?.waitlist_position} on the queue. If a confirmed attendee cancels, your pass will automatically be promoted to confirmed.`
          : 'Your digital entrance pass is ready. Present your QR ticket at the gate on event day.'}
      </p>

      {/* Ticket Preview Card */}
      <div className="mt-8 bg-dark-card rounded-3xl border border-dark-border p-8 shadow-2xl text-left max-w-md mx-auto">
        <div className="flex items-center justify-between pb-4 border-b border-dark-border">
          <div>
            <span className="text-[10px] font-bold uppercase tracking-wider text-dark-muted">
              CampusConnect Pass
            </span>
            <h3 className="text-base font-bold text-dark-text line-clamp-1">
              {event?.title || 'Event Registration'}
            </h3>
          </div>
          <span
            className={`px-2.5 py-1 rounded-full text-xs font-bold border ${
              isWaitlisted
                ? 'bg-amber-950/80 border-amber-700/60 text-amber-300'
                : 'bg-emerald-950/80 border-emerald-700/60 text-emerald-300'
            }`}
          >
            {registration?.status?.toUpperCase()}
          </span>
        </div>

        {/* QR Code */}
        {qrDataUrl && (
          <div className="py-6 flex flex-col items-center justify-center bg-dark-surface/60 rounded-2xl my-4 border border-dashed border-dark-border">
            <div className="p-3 bg-white rounded-xl shadow-md">
              <img src={qrDataUrl} alt="Event QR Ticket" className="w-44 h-44 rounded-lg" />
            </div>
            <span className="mt-3 text-[10px] font-mono text-dark-muted">
              Pass Token: {registration?.qr_code?.slice(0, 16)}...
            </span>
          </div>
        )}

        <div className="space-y-2 text-xs text-dark-muted pt-2">
          {event?.date && (
            <div className="flex items-center gap-2">
              <Calendar className="w-4 h-4 text-primary-400" />
              <span className="text-dark-text font-medium">
                {formatDate(event.date)} at {formatTime(event.time)}
              </span>
            </div>
          )}
          {event?.location && (
            <div className="flex items-center gap-2">
              <MapPin className="w-4 h-4 text-accent-sky" />
              <span>{event.location}</span>
            </div>
          )}
        </div>
      </div>

      {/* Actions */}
      <div className="mt-8 flex flex-col sm:flex-row items-center justify-center gap-4">
        {registration?.qr_code && (
          <Link
            to={`/ticket/${registration.qr_code}`}
            className="w-full sm:w-auto px-6 py-3 rounded-xl bg-gradient-to-r from-primary-600 to-indigo-600 hover:from-primary-500 hover:to-indigo-500 text-white font-bold text-xs shadow-glow-primary flex items-center justify-center gap-2 transition-all active:scale-95"
          >
            <QrCode className="w-4 h-4" />
            <span>Open Full QR Ticket</span>
          </Link>
        )}
        <Link
          to="/dashboard"
          className="w-full sm:w-auto px-6 py-3 rounded-xl bg-dark-card border border-dark-border hover:bg-dark-surface text-dark-text font-bold text-xs transition-colors"
        >
          Go to Student Dashboard
        </Link>
      </div>
    </div>
  );
};
