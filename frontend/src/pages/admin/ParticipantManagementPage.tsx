import React, { useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import api from '@/lib/api';
import { LoadingSpinner } from '@/components/shared/LoadingSpinner';
import { EmptyState } from '@/components/shared/EmptyState';
import { Users, FileDown, Search, CheckCircle2, Clock, XCircle, AlertCircle } from 'lucide-react';
import { formatDate } from '@/lib/utils';
import type { Event } from '@/types';

export const ParticipantManagementPage: React.FC = () => {
  const [searchParams, setSearchParams] = useSearchParams();
  const selectedEventId = searchParams.get('eventId') || '';

  const [events, setEvents] = useState<Event[]>([]);
  const [participants, setParticipants] = useState<any[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [searchTerm, setSearchTerm] = useState('');
  const [exportLoading, setExportLoading] = useState(false);

  useEffect(() => {
    api
      .get('/events?page=1&page_size=100')
      .then((res) => {
        const evs = res.data.events || res.data.items || [];
        setEvents(evs);
        if (!selectedEventId && evs.length > 0) {
          setSearchParams({ eventId: evs[0].id.toString() });
        }
      })
      .catch(console.error);
  }, []);

  useEffect(() => {
    if (!selectedEventId) return;
    setIsLoading(true);
    api
      .get(`/registrations/events/${selectedEventId}/participants`)
      .then((res) => setParticipants(res.data))
      .catch(() => setParticipants([]))
      .finally(() => setIsLoading(false));
  }, [selectedEventId]);

  const handleExportCSV = async () => {
    if (!selectedEventId) return;
    setExportLoading(true);
    try {
      const response = await api.get(`/admin/events/${selectedEventId}/export-csv`, {
        responseType: 'blob',
      });
      const url = window.URL.createObjectURL(new Blob([response.data]));
      const link = document.createElement('a');
      link.href = url;
      link.setAttribute('download', `participants_event_${selectedEventId}.csv`);
      document.body.appendChild(link);
      link.click();
      link.remove();
    } catch (err) {
      alert('Failed to export CSV');
    } finally {
      setExportLoading(false);
    }
  };

  const filteredParticipants = participants.filter(
    (p) =>
      p.user_name?.toLowerCase().includes(searchTerm.toLowerCase()) ||
      p.user_email?.toLowerCase().includes(searchTerm.toLowerCase()) ||
      p.user_department?.toLowerCase().includes(searchTerm.toLowerCase())
  );

  const currentEvent = events.find((e) => e.id.toString() === selectedEventId);

  return (
    <div className="space-y-6 animate-fadeIn">
      {/* Header & Event Selector */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-6 border-b border-dark-border">
        <div>
          <h1 className="text-2xl font-black text-dark-text tracking-tight">Participant Roster</h1>
          <p className="text-xs text-dark-muted mt-1">
            Track confirmed registrations, waitlist standings, and export attendance records
          </p>
        </div>

        <div className="flex items-center gap-3">
          {/* Event Picker Dropdown */}
          <select
            value={selectedEventId}
            onChange={(e) => setSearchParams({ eventId: e.target.value })}
            className="px-3.5 py-2.5 bg-dark-card border border-dark-border rounded-xl text-xs font-bold text-dark-text focus:outline-none focus:ring-2 focus:ring-primary-500/30 shadow-card"
          >
            {events.map((ev) => (
              <option key={ev.id} value={ev.id} className="bg-dark-card text-dark-text">
                {ev.title} ({ev.registered_count}/{ev.capacity})
              </option>
            ))}
          </select>

          <button
            onClick={handleExportCSV}
            disabled={exportLoading || participants.length === 0}
            className="inline-flex items-center gap-1.5 px-4 py-2.5 bg-emerald-600 hover:bg-emerald-500 text-white rounded-xl text-xs font-bold shadow-md transition-all disabled:opacity-40"
          >
            <FileDown className="w-4 h-4" />
            <span>{exportLoading ? 'Exporting...' : 'Export CSV'}</span>
          </button>
        </div>
      </div>

      {/* Summary Chips */}
      {currentEvent && (
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
          <div className="bg-dark-card p-4 rounded-2xl border border-dark-border shadow-card">
            <span className="text-[10px] uppercase font-bold text-dark-muted tracking-wider">Total Registered</span>
            <p className="text-2xl font-black text-dark-text mt-1">{participants.length}</p>
          </div>
          <div className="bg-dark-card p-4 rounded-2xl border border-dark-border shadow-card">
            <span className="text-[10px] uppercase font-bold text-dark-muted tracking-wider">Confirmed</span>
            <p className="text-2xl font-black text-emerald-400 mt-1">
              {participants.filter((p) => p.status === 'confirmed').length}
            </p>
          </div>
          <div className="bg-dark-card p-4 rounded-2xl border border-dark-border shadow-card">
            <span className="text-[10px] uppercase font-bold text-dark-muted tracking-wider">Waitlisted</span>
            <p className="text-2xl font-black text-amber-400 mt-1">
              {participants.filter((p) => p.status === 'waitlisted').length}
            </p>
          </div>
          <div className="bg-dark-card p-4 rounded-2xl border border-dark-border shadow-card">
            <span className="text-[10px] uppercase font-bold text-dark-muted tracking-wider">Attended</span>
            <p className="text-2xl font-black text-accent-sky mt-1">
              {participants.filter((p) => p.status === 'attended').length}
            </p>
          </div>
        </div>
      )}

      {/* Search Input */}
      <div className="relative">
        <Search className="absolute left-3.5 top-1/2 -translate-y-1/2 w-4 h-4 text-dark-muted" />
        <input
          type="text"
          value={searchTerm}
          onChange={(e) => setSearchTerm(e.target.value)}
          placeholder="Search by student name, email, or department..."
          className="w-full pl-10 pr-4 py-2.5 bg-dark-card border border-dark-border rounded-xl text-xs text-dark-text placeholder:text-dark-muted/60 focus:outline-none focus:ring-2 focus:ring-primary-500/30"
        />
      </div>

      {/* Participants Table */}
      {isLoading ? (
        <LoadingSpinner text="Retrieving participant roster..." className="py-20" />
      ) : filteredParticipants.length === 0 ? (
        <EmptyState
          title="No registered participants yet"
          description="Participants will appear here once students reserve passes for this event."
        />
      ) : (
        <div className="bg-dark-card rounded-3xl border border-dark-border overflow-hidden shadow-card">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-dark-border text-dark-muted uppercase font-bold text-[10px] tracking-wider bg-dark-surface/40">
                  <th className="py-3.5 px-4">Attendee Name</th>
                  <th className="py-3.5 px-4">Email</th>
                  <th className="py-3.5 px-4">Department</th>
                  <th className="py-3.5 px-4">Status</th>
                  <th className="py-3.5 px-4 text-right">Pass Token</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-dark-border">
                {filteredParticipants.map((p) => (
                  <tr key={p.id} className="hover:bg-dark-surface/40 transition-colors">
                    <td className="py-3.5 px-4 font-bold text-dark-text">
                      {p.user_name || 'Student Attendee'}
                    </td>
                    <td className="py-3.5 px-4 text-dark-muted">{p.user_email}</td>
                    <td className="py-3.5 px-4 text-dark-muted">
                      {p.user_department || 'Computer Science'}
                    </td>
                    <td className="py-3.5 px-4">
                      <span
                        className={`px-2.5 py-0.5 rounded-full text-[10px] font-bold border ${p.status === 'confirmed'
                          ? 'bg-emerald-950/70 border-emerald-700/50 text-emerald-300'
                          : p.status === 'waitlisted'
                            ? 'bg-amber-950/70 border-amber-700/50 text-amber-300'
                            : p.status === 'attended'
                              ? 'bg-cyan-950/70 border-cyan-700/50 text-cyan-300'
                              : 'bg-rose-950/70 border-rose-700/50 text-rose-300'
                          }`}
                      >
                        {p.status === 'waitlisted' ? `Waitlist #${p.waitlist_position}` : p.status}
                      </span>
                    </td>
                    <td className="py-3.5 px-4 text-right font-mono text-[11px] text-dark-muted">
                      {p.qr_code ? `${p.qr_code.slice(0, 12)}...` : 'N/A'}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
};
