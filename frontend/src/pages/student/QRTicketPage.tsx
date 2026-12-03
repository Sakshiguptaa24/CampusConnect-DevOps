import React, { useEffect, useState } from 'react';
import { useParams, Link } from 'react-router-dom';
import QRCode from 'qrcode';
import api from '@/lib/api';
import { LoadingSpinner } from '@/components/shared/LoadingSpinner';
import { Sparkles, ArrowLeft, Printer, Calendar, Clock, MapPin, CheckCircle, ShieldCheck, Download } from 'lucide-react';
import { formatDate, formatTime } from '@/lib/utils';

export const QRTicketPage: React.FC = () => {
  const { qrCode } = useParams<{ qrCode: string }>();
  const [ticketData, setTicketData] = useState<any>(null);
  const [qrDataUrl, setQrDataUrl] = useState<string>('');
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!qrCode) return;
    setIsLoading(true);
    api
      .get(`/attendance/verify/${qrCode}`)
      .then((res) => {
        setTicketData(res.data);
        return QRCode.toDataURL(qrCode, {
          width: 320,
          margin: 2,
          color: {
            dark: '#090D16',
            light: '#FFFFFF',
          },
        });
      })
      .then((url) => setQrDataUrl(url))
      .catch(() => setError('Unable to find or verify this ticket pass.'))
      .finally(() => setIsLoading(false));
  }, [qrCode]);

  const handlePrint = () => {
    window.print();
  };

  const handleDownload = () => {
    if (!qrDataUrl) return;
    const link = document.createElement('a');
    link.download = `CampusConnect_Pass_${qrCode?.slice(0, 8)}.png`;
    link.href = qrDataUrl;
    link.click();
  };

  if (isLoading) {
    return <LoadingSpinner text="Generating high-resolution pass..." className="py-24" />;
  }

  if (error || !ticketData) {
    return (
      <div className="max-w-md mx-auto px-4 py-20 text-center">
        <h2 className="text-xl font-bold text-dark-text">Invalid Pass</h2>
        <p className="text-xs text-dark-muted mt-2">{error || 'Ticket not found.'}</p>
        <Link
          to="/my-registrations"
          className="mt-6 inline-flex items-center gap-2 px-5 py-2.5 bg-primary-600 text-white rounded-xl text-xs font-bold shadow-glow-primary"
        >
          <ArrowLeft className="w-4 h-4" /> Back to My Passes
        </Link>
      </div>
    );
  }

  const isAttended = ticketData.status === 'attended';

  return (
    <div className="max-w-md mx-auto px-4 py-12 space-y-6 animate-fadeIn">
      {/* Top Bar Actions */}
      <div className="flex items-center justify-between no-print">
        <Link
          to="/my-registrations"
          className="inline-flex items-center gap-2 text-xs font-bold text-dark-muted hover:text-primary-400"
        >
          <ArrowLeft className="w-4 h-4" />
          <span>My Passes</span>
        </Link>
        <div className="flex items-center gap-2">
          <button
            onClick={handleDownload}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl border border-dark-border bg-dark-card text-xs font-bold text-dark-muted hover:text-dark-text hover:bg-dark-surface shadow-sm"
          >
            <Download className="w-3.5 h-3.5" />
            <span>Save QR</span>
          </button>
          <button
            onClick={handlePrint}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl border border-dark-border bg-dark-card text-xs font-bold text-dark-text hover:bg-dark-surface shadow-sm"
          >
            <Printer className="w-3.5 h-3.5" />
            <span>Print Pass</span>
          </button>
        </div>
      </div>

      {/* Ticket Pass Card Container */}
      <div className="bg-dark-card rounded-3xl border border-dark-border overflow-hidden shadow-2xl relative">
        {/* Ticket Header */}
        <div className="bg-gradient-to-r from-dark-surface to-dark-card text-white p-6 border-b border-dark-border relative">
          <div className="flex items-center justify-between mb-4">
            <div className="flex items-center gap-2">
              <div className="w-7 h-7 rounded-lg bg-gradient-to-tr from-primary-600 to-accent-sky flex items-center justify-center text-white shadow-glow-primary">
                <Sparkles className="w-3.5 h-3.5" />
              </div>
              <span className="text-xs font-black tracking-tight text-dark-text">CampusConnect</span>
            </div>
            <span
              className={`px-3 py-1 rounded-full text-[10px] font-black uppercase tracking-wider border ${isAttended
                ? 'bg-cyan-950/80 border-cyan-700/60 text-accent-sky'
                : 'bg-emerald-950/80 border-emerald-700/60 text-emerald-300'
                }`}
            >
              {isAttended ? 'CHECKED IN' : 'VALID GATE PASS'}
            </span>
          </div>

          <h2 className="text-xl font-black text-dark-text tracking-tight leading-snug">
            {ticketData.event_title}
          </h2>
        </div>

        {/* QR Section with ticket notch cutouts */}
        <div className="p-8 flex flex-col items-center justify-center bg-dark-surface/50 border-b-2 border-dashed border-dark-border relative">
          {/* Decorative Notch cutouts */}
          <div className="absolute -left-4 -bottom-4 w-8 h-8 rounded-full bg-dark-bg border border-dark-border z-10" />
          <div className="absolute -right-4 -bottom-4 w-8 h-8 rounded-full bg-dark-bg border border-dark-border z-10" />

          {qrDataUrl && (
            <div className="p-4 bg-white rounded-2xl shadow-2xl border-4 border-slate-100">
              <img src={qrDataUrl} alt="QR Access Pass" className="w-56 h-56" />
            </div>
          )}

          <div className="mt-4 flex items-center gap-1.5 text-xs font-mono text-dark-muted">
            <ShieldCheck className="w-4 h-4 text-emerald-400" />
            <span>Token: {qrCode?.slice(0, 18)}...</span>
          </div>
        </div>

        {/* Event Schedule & Venue */}
        <div className="p-6 space-y-3 bg-dark-card text-xs text-dark-muted">
          <div className="flex items-center gap-2.5">
            <Calendar className="w-4 h-4 text-primary-400" />
            <span className="font-semibold text-dark-text">
              {formatDate(ticketData.event_date)}
            </span>
          </div>
          <div className="flex items-center gap-2.5">
            <Clock className="w-4 h-4 text-primary-400" />
            <span>Time: {formatTime(ticketData.event_time)}</span>
          </div>
          <div className="flex items-center gap-2.5">
            <MapPin className="w-4 h-4 text-accent-sky" />
            <span>Venue: University Main Campus</span>
          </div>
        </div>

        {/* Ticket Footer */}
        <div className="px-6 py-4 bg-dark-surface border-t border-dark-border text-center">
          <p className="text-[11px] text-dark-muted font-medium">
            Present this QR code to the entrance gate staff for sub-second check-in.
          </p>
        </div>
      </div>
    </div>
  );
};
