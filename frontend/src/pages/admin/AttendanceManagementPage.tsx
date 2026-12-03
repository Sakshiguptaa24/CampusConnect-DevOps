import React, { useState } from 'react';
import api from '@/lib/api';
import {
  QrCode,
  CheckCircle2,
  AlertTriangle,
  XCircle,
  Scan,
  User,
  Calendar,
  Clock,
  ArrowRight,
  ShieldCheck,
} from 'lucide-react';
import { formatDate, formatTime } from '@/lib/utils';

export const AttendanceManagementPage: React.FC = () => {
  const [qrInput, setQrInput] = useState('');
  const [isVerifying, setIsVerifying] = useState(false);
  const [result, setResult] = useState<{
    status: 'success' | 'error' | 'already_marked';
    message: string;
    data?: any;
  } | null>(null);

  const [recentScans, setRecentScans] = useState<any[]>([]);

  const handleScanSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!qrInput.trim()) return;

    setIsVerifying(true);
    setResult(null);

    try {
      const res = await api.post('/attendance/verify', { qr_code: qrInput.trim() });
      const scanData = res.data;

      setResult({
        status: 'success',
        message: 'Attendee Checked In Successfully! Entry Granted.',
        data: scanData,
      });

      setRecentScans((prev) => [
        {
          id: Date.now(),
          qr_code: qrInput.trim(),
          event_title: scanData.event_title || 'Campus Event',
          time: new Date().toLocaleTimeString(),
          status: 'verified',
        },
        ...prev.slice(0, 9),
      ]);

      setQrInput('');
    } catch (err: any) {
      const errorMsg =
        err.response?.data?.detail || 'Invalid QR ticket or pass verification failed.';
      const isAlready = errorMsg.toLowerCase().includes('already');

      setResult({
        status: isAlready ? 'already_marked' : 'error',
        message: errorMsg,
      });
    } finally {
      setIsVerifying(false);
    }
  };

  return (
    <div className="max-w-4xl mx-auto space-y-8 animate-fadeIn">
      {/* Header */}
      <div className="pb-6 border-b border-dark-border">
        <h1 className="text-2xl font-black text-dark-text tracking-tight">
          QR Check-In & Gate Verification
        </h1>
        <p className="text-xs text-dark-muted mt-1">
          Scan attendee QR passes or enter ticket UUIDs to grant entry and prevent duplicate access
        </p>
      </div>

      {/* Main Scanner Box */}
      <div className="bg-dark-card rounded-3xl border border-dark-border p-8 shadow-card text-center">
        <div className="w-16 h-16 rounded-2xl bg-primary-950/80 border border-primary-700/50 text-primary-400 flex items-center justify-center mx-auto mb-4 shadow-glow-primary">
          <Scan className="w-8 h-8 animate-pulse" />
        </div>

        <h2 className="text-lg font-bold text-dark-text mb-1">Gate Check-In Terminal</h2>
        <p className="text-xs text-dark-muted max-w-md mx-auto mb-6">
          Use a handheld barcode/QR scanner or paste the student pass token below
        </p>

        <form onSubmit={handleScanSubmit} className="max-w-md mx-auto flex gap-2">
          <div className="relative flex-1">
            <QrCode className="absolute left-3.5 top-1/2 -translate-y-1/2 w-4 h-4 text-dark-muted" />
            <input
              type="text"
              value={qrInput}
              onChange={(e) => setQrInput(e.target.value)}
              placeholder="Paste or scan QR code string..."
              autoFocus
              className="w-full pl-10 pr-4 py-3 bg-dark-surface border border-dark-border rounded-2xl text-xs text-dark-text placeholder:text-dark-muted/50 focus:outline-none focus:ring-2 focus:ring-primary-500/30 font-mono shadow-inner"
            />
          </div>
          <button
            type="submit"
            disabled={isVerifying || !qrInput.trim()}
            className="px-6 py-3 bg-gradient-to-r from-primary-600 to-indigo-600 hover:from-primary-500 hover:to-indigo-500 text-white font-bold text-xs rounded-2xl shadow-glow-primary transition-all disabled:opacity-40 active:scale-95 flex items-center gap-1.5"
          >
            <span>{isVerifying ? 'Checking...' : 'Verify Pass'}</span>
          </button>
        </form>

        {/* Scan Result Feedback Card */}
        {result && (
          <div
            className={`mt-6 p-6 rounded-2xl text-left border max-w-md mx-auto animate-fadeIn ${result.status === 'success'
                ? 'bg-emerald-950/70 border-emerald-700/50 text-emerald-300'
                : result.status === 'already_marked'
                  ? 'bg-amber-950/70 border-amber-700/50 text-amber-300'
                  : 'bg-rose-950/70 border-rose-700/50 text-rose-300'
              }`}
          >
            <div className="flex items-start gap-3">
              {result.status === 'success' ? (
                <CheckCircle2 className="w-6 h-6 text-emerald-400 flex-shrink-0 mt-0.5" />
              ) : result.status === 'already_marked' ? (
                <AlertTriangle className="w-6 h-6 text-amber-400 flex-shrink-0 mt-0.5" />
              ) : (
                <XCircle className="w-6 h-6 text-rose-400 flex-shrink-0 mt-0.5" />
              )}
              <div>
                <h4 className="font-black text-sm">
                  {result.status === 'success'
                    ? 'VERIFIED: ACCESS GRANTED'
                    : result.status === 'already_marked'
                      ? 'DUPLICATE: ALREADY CHECKED IN'
                      : 'ACCESS REJECTED'}
                </h4>
                <p className="text-xs mt-1 opacity-90 leading-relaxed">{result.message}</p>
                {result.data && (
                  <div className="mt-3 pt-3 border-t border-dark-border text-xs space-y-1">
                    <p>
                      <strong>Event:</strong> {result.data.event_title || 'Campus Event'}
                    </p>
                  </div>
                )}
              </div>
            </div>
          </div>
        )}
      </div>

      {/* Recent Scans Log */}
      {recentScans.length > 0 && (
        <div className="bg-dark-card rounded-3xl border border-dark-border p-6 shadow-card">
          <h3 className="text-xs font-bold uppercase tracking-wider text-dark-muted mb-4">
            Recent Session Check-Ins
          </h3>
          <div className="space-y-2">
            {recentScans.map((scan) => (
              <div
                key={scan.id}
                className="flex items-center justify-between p-3 rounded-xl bg-dark-surface/50 border border-dark-border text-xs"
              >
                <div className="flex items-center gap-2">
                  <ShieldCheck className="w-4 h-4 text-emerald-400" />
                  <span className="font-bold text-dark-text">{scan.event_title}</span>
                  <span className="text-dark-muted font-mono">({scan.qr_code.slice(0, 10)}...)</span>
                </div>
                <span className="text-[11px] text-dark-muted">{scan.time}</span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};
