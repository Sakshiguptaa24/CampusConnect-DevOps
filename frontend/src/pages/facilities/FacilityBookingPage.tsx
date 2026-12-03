import React, { useEffect, useState } from 'react';
import api from '@/lib/api';
import { useAuth } from '@/contexts/AuthContext';
import type { Facility, FacilityBooking } from '@/types';
import {
  Building2,
  Calendar,
  Clock,
  AlertCircle,
  CheckCircle2,
  XCircle,
  Plus,
  Users,
  MapPin,
  ShieldAlert,
} from 'lucide-react';

export const FacilityBookingPage: React.FC = () => {
  const { currentInstitution, user } = useAuth();
  const [facilities, setFacilities] = useState<Facility[]>([]);
  const [bookings, setBookings] = useState<FacilityBooking[]>([]);
  const [loading, setLoading] = useState(true);
  const [selectedFacility, setSelectedFacility] = useState<Facility | null>(null);
  const [showBookingModal, setShowBookingModal] = useState(false);

  // Form State
  const [bookingDate, setBookingDate] = useState('');
  const [startTime, setStartTime] = useState('10:00');
  const [endTime, setEndTime] = useState('12:00');
  const [purpose, setPurpose] = useState('');
  const [bookingError, setBookingError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const fetchData = async () => {
    try {
      setLoading(true);
      const [facRes, bookRes] = await Promise.all([
        api.get<Facility[]>('/facilities'),
        api.get<FacilityBooking[]>('/facilities/bookings'),
      ]);
      setFacilities(facRes.data);
      setBookings(bookRes.data);
    } catch (err) {
      console.error('Failed to load facility data:', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, []);

  const handleOpenBooking = (facility: Facility) => {
    setSelectedFacility(facility);
    setBookingError(null);
    setShowBookingModal(true);
  };

  const handleBook = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedFacility) return;
    setBookingError(null);
    setSubmitting(true);

    try {
      await api.post(`/facilities/${selectedFacility.id}/book`, {
        facility_id: selectedFacility.id,
        date: bookingDate,
        start_time: startTime,
        end_time: endTime,
        purpose,
      });
      setShowBookingModal(false);
      setPurpose('');
      fetchData();
    } catch (err: any) {
      const msg = err.response?.data?.detail || 'Failed to book slot. It may overlap with an existing reservation.';
      setBookingError(msg);
    } finally {
      setSubmitting(false);
    }
  };

  const handleCancelBooking = async (bookingId: number) => {
    if (!confirm('Are you sure you want to cancel this booking?')) return;
    try {
      await api.delete(`/facilities/bookings/${bookingId}`);
      fetchData();
    } catch (err) {
      alert('Failed to cancel booking');
    }
  };

  return (
    <div className="min-h-screen bg-[#070B14] text-slate-100 py-10 px-4 sm:px-6 lg:px-8">
      <div className="max-w-7xl mx-auto space-y-10">
        {/* Header */}
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-white/10 pb-6">
          <div>
            <div className="flex items-center gap-2 mb-2">
              <span className="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-cyan-500/20 text-cyan-400 border border-cyan-500/30">
                Resource Allocation
              </span>
              <span className="text-xs text-slate-400">
                {currentInstitution?.name || 'Campus Wide'}
              </span>
            </div>
            <h1 className="text-3xl font-extrabold text-white tracking-tight flex items-center gap-3">
              <Building2 className="w-8 h-8 text-cyan-400" />
              Smart Facility & Equipment Booking
            </h1>
            <p className="text-sm text-slate-400 mt-1">
              Reserve campus auditoriums, computer labs, and seminar halls with automated collision prevention.
            </p>
          </div>
        </div>

        {/* Facilities Grid */}
        <div>
          <h2 className="text-lg font-bold text-white mb-4">Available Campus Facilities</h2>
          {loading ? (
            <div className="text-slate-400 text-sm py-10 text-center">Loading facilities...</div>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
              {facilities.map((fac) => (
                <div
                  key={fac.id}
                  className="p-6 rounded-2xl bg-[#101A2C] border border-white/10 hover:border-cyan-500/40 transition-all flex flex-col justify-between"
                >
                  <div>
                    <div className="flex items-start justify-between gap-2 mb-3">
                      <span className="px-2.5 py-0.5 rounded-full text-[11px] font-bold uppercase tracking-wider bg-violet-500/20 text-violet-400 border border-violet-500/40">
                        {fac.type}
                      </span>
                      <span
                        className={`px-2 py-0.5 rounded-full text-[11px] font-bold ${
                          fac.is_available
                            ? 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/30'
                            : 'bg-red-500/20 text-red-400 border border-red-500/30'
                        }`}
                      >
                        {fac.is_available ? 'Available' : 'Maintenance'}
                      </span>
                    </div>

                    <h3 className="text-lg font-bold text-white mb-2">{fac.name}</h3>

                    <div className="space-y-1.5 text-xs text-slate-300">
                      <div className="flex items-center gap-2">
                        <MapPin className="w-3.5 h-3.5 text-cyan-400" />
                        <span>{fac.location}</span>
                      </div>
                      <div className="flex items-center gap-2">
                        <Users className="w-3.5 h-3.5 text-violet-400" />
                        <span>Capacity: {fac.capacity} people</span>
                      </div>
                    </div>
                  </div>

                  <div className="mt-6 pt-4 border-t border-white/5 flex items-center justify-between">
                    <span className="text-xs text-slate-500 font-mono">ID: #{fac.id}</span>
                    <button
                      onClick={() => handleOpenBooking(fac)}
                      disabled={!fac.is_available}
                      className="px-4 py-2 rounded-xl bg-gradient-to-r from-violet-600 to-cyan-500 text-white text-xs font-bold shadow-md hover:opacity-90 disabled:opacity-40 transition-all"
                    >
                      Reserve Slot
                    </button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Existing Bookings Schedule */}
        <div className="pt-6 border-t border-white/10">
          <h2 className="text-lg font-bold text-white mb-4 flex items-center gap-2">
            <Clock className="w-5 h-5 text-violet-400" />
            Live Facility Reservation Timeline ({bookings.length})
          </h2>

          {bookings.length === 0 ? (
            <div className="p-8 text-center text-slate-500 text-xs bg-[#101A2C]/40 rounded-2xl border border-white/5">
              No active reservations on file. All facilities are open for booking.
            </div>
          ) : (
            <div className="bg-[#101A2C] border border-white/10 rounded-2xl overflow-hidden shadow-xl">
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead className="bg-[#152238] text-slate-300 uppercase font-semibold text-[11px] tracking-wider border-b border-white/10">
                    <tr>
                      <th className="px-5 py-3.5">Facility</th>
                      <th className="px-5 py-3.5">Date</th>
                      <th className="px-5 py-3.5">Reserved Time</th>
                      <th className="px-5 py-3.5">Purpose</th>
                      <th className="px-5 py-3.5">Booked By</th>
                      <th className="px-5 py-3.5">Status</th>
                      <th className="px-5 py-3.5 text-right">Actions</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-white/5 text-slate-200">
                    {bookings.map((b) => (
                      <tr key={b.id} className="hover:bg-white/[0.02] transition-colors">
                        <td className="px-5 py-3 font-semibold text-white">
                          {b.facility_name || `Facility #${b.facility_id}`}
                        </td>
                        <td className="px-5 py-3 text-cyan-300 font-mono">{b.date}</td>
                        <td className="px-5 py-3 font-mono">
                          {b.start_time} - {b.end_time}
                        </td>
                        <td className="px-5 py-3 text-slate-300 max-w-xs truncate">{b.purpose}</td>
                        <td className="px-5 py-3 text-slate-400">{b.user_name || 'Member'}</td>
                        <td className="px-5 py-3">
                          <span className="px-2 py-0.5 rounded text-[10px] font-bold uppercase bg-emerald-500/20 text-emerald-400 border border-emerald-500/30">
                            {b.status}
                          </span>
                        </td>
                        <td className="px-5 py-3 text-right">
                          <button
                            onClick={() => handleCancelBooking(b.id)}
                            className="text-red-400 hover:text-red-300 text-xs font-semibold"
                          >
                            Cancel
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </div>

        {/* Booking Modal with Collision Feedback */}
        {showBookingModal && selectedFacility && (
          <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/75 backdrop-blur-sm">
            <div className="bg-[#101A2C] border border-white/15 w-full max-w-md rounded-2xl p-6 shadow-2xl">
              <h2 className="text-xl font-bold text-white mb-1">
                Book {selectedFacility.name}
              </h2>
              <p className="text-xs text-slate-400 mb-4">
                Location: {selectedFacility.location} (Capacity: {selectedFacility.capacity})
              </p>

              {bookingError && (
                <div className="mb-4 p-3 rounded-xl bg-red-500/20 border border-red-500/40 text-red-300 text-xs flex items-start gap-2 animate-shake">
                  <ShieldAlert className="w-4 h-4 shrink-0 text-red-400 mt-0.5" />
                  <span>{bookingError}</span>
                </div>
              )}

              <form onSubmit={handleBook} className="space-y-4">
                <div>
                  <label className="block text-xs font-semibold text-slate-300 mb-1">Reservation Date</label>
                  <input
                    type="date"
                    required
                    value={bookingDate}
                    onChange={(e) => setBookingDate(e.target.value)}
                    className="w-full bg-[#152238] border border-white/10 rounded-xl px-3 py-2 text-xs text-white focus:outline-none focus:border-cyan-400"
                  />
                </div>

                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <label className="block text-xs font-semibold text-slate-300 mb-1">Start Time</label>
                    <input
                      type="time"
                      required
                      value={startTime}
                      onChange={(e) => setStartTime(e.target.value)}
                      className="w-full bg-[#152238] border border-white/10 rounded-xl px-3 py-2 text-xs text-white focus:outline-none focus:border-cyan-400"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-semibold text-slate-300 mb-1">End Time</label>
                    <input
                      type="time"
                      required
                      value={endTime}
                      onChange={(e) => setEndTime(e.target.value)}
                      className="w-full bg-[#152238] border border-white/10 rounded-xl px-3 py-2 text-xs text-white focus:outline-none focus:border-cyan-400"
                    />
                  </div>
                </div>

                <div>
                  <label className="block text-xs font-semibold text-slate-300 mb-1">Purpose of Booking</label>
                  <textarea
                    rows={2}
                    required
                    value={purpose}
                    onChange={(e) => setPurpose(e.target.value)}
                    placeholder="e.g. Robotics Club Drone Simulation Session"
                    className="w-full bg-[#152238] border border-white/10 rounded-xl px-3 py-2 text-xs text-white focus:outline-none focus:border-cyan-400"
                  />
                </div>

                <div className="flex justify-end gap-3 pt-3 border-t border-white/10">
                  <button
                    type="button"
                    onClick={() => setShowBookingModal(false)}
                    className="px-4 py-2 rounded-xl text-xs font-semibold text-slate-300 hover:bg-white/5"
                  >
                    Cancel
                  </button>
                  <button
                    type="submit"
                    disabled={submitting}
                    className="px-5 py-2 rounded-xl bg-gradient-to-r from-violet-600 to-cyan-500 text-white text-xs font-bold shadow-md hover:opacity-90 disabled:opacity-50"
                  >
                    {submitting ? 'Checking Collision...' : 'Confirm Reservation'}
                  </button>
                </div>
              </form>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
