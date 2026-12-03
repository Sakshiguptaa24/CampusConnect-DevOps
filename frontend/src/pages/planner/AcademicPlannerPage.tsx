import React, { useEffect, useState } from 'react';
import api from '@/lib/api';
import { useAuth } from '@/contexts/AuthContext';
import type { AcademicSchedule } from '@/types';
import {
  CalendarDays,
  Clock,
  Plus,
  Trash2,
  MapPin,
  CheckCircle,
  BookOpen,
  AlertTriangle,
} from 'lucide-react';

export const AcademicPlannerPage: React.FC = () => {
  const { currentInstitution } = useAuth();
  const [schedules, setSchedules] = useState<AcademicSchedule[]>([]);
  const [loading, setLoading] = useState(true);
  const [selectedDay, setSelectedDay] = useState('Monday');
  const [showAddModal, setShowAddModal] = useState(false);

  // Form State
  const [title, setTitle] = useState('');
  const [type, setType] = useState<'class' | 'exam' | 'assignment' | 'holiday'>('class');
  const [dayOfWeek, setDayOfWeek] = useState('Monday');
  const [startTime, setStartTime] = useState('09:30');
  const [endTime, setEndTime] = useState('11:00');
  const [location, setLocation] = useState('');
  const [notes, setNotes] = useState('');

  const fetchSchedule = async () => {
    try {
      setLoading(true);
      const res = await api.get<AcademicSchedule[]>('/planner/schedule');
      setSchedules(res.data);
    } catch (err) {
      console.error('Failed to load schedule:', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchSchedule();
  }, []);

  const handleAddSchedule = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.post('/planner/schedule', {
        title,
        type,
        day_of_week: dayOfWeek,
        start_time: startTime,
        end_time: endTime,
        location,
        notes,
      });
      setShowAddModal(false);
      setTitle('');
      setLocation('');
      setNotes('');
      fetchSchedule();
    } catch (err) {
      alert('Failed to add schedule item');
    }
  };

  const handleDelete = async (id: number) => {
    try {
      await api.delete(`/planner/schedule/${id}`);
      setSchedules((prev) => prev.filter((s) => s.id !== id));
    } catch (err) {
      alert('Failed to remove item');
    }
  };

  const days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'];

  const dayItems = schedules.filter((s) => s.day_of_week === selectedDay);
  const upcomingDeadlines = schedules.filter(
    (s) => s.type === 'exam' || s.type === 'assignment'
  );

  const getTypeBadge = (t: string) => {
    switch (t) {
      case 'exam':
        return 'bg-red-500/20 text-red-400 border-red-500/40';
      case 'assignment':
        return 'bg-amber-500/20 text-amber-400 border-amber-500/40';
      case 'holiday':
        return 'bg-emerald-500/20 text-emerald-400 border-emerald-500/40';
      default:
        return 'bg-cyan-500/20 text-cyan-400 border-cyan-500/40';
    }
  };

  return (
    <div className="min-h-screen bg-[#070B14] text-slate-100 py-10 px-4 sm:px-6 lg:px-8">
      <div className="max-w-6xl mx-auto space-y-8">
        {/* Header */}
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-white/10 pb-6">
          <div>
            <div className="flex items-center gap-2 mb-2">
              <span className="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-violet-500/20 text-violet-400 border border-violet-500/30">
                Personal Academic Organizer
              </span>
              <span className="text-xs text-slate-400">
                {currentInstitution?.name || 'Campus Wide'}
              </span>
            </div>
            <h1 className="text-3xl font-extrabold text-white tracking-tight flex items-center gap-3">
              <CalendarDays className="w-8 h-8 text-cyan-400" />
              Academic Planner & Timetable
            </h1>
            <p className="text-sm text-slate-400 mt-1">
              Personalized class timetable, lecture venues, assignment deadlines, and exam dates.
            </p>
          </div>

          <button
            onClick={() => setShowAddModal(true)}
            className="flex items-center gap-2 px-4 py-2.5 rounded-xl bg-gradient-to-r from-violet-600 to-cyan-500 text-white font-semibold text-sm shadow-lg shadow-violet-600/30 hover:opacity-95 transition-all"
          >
            <Plus className="w-4 h-4" />
            Add Timetable Item
          </button>
        </div>

        {/* Deadlines Alert Strip */}
        {upcomingDeadlines.length > 0 && (
          <div className="p-4 rounded-2xl bg-amber-500/10 border border-amber-500/30 flex items-start gap-3">
            <AlertTriangle className="w-5 h-5 text-amber-400 shrink-0 mt-0.5" />
            <div>
              <h4 className="text-xs font-bold text-amber-300 uppercase tracking-wide">
                Upcoming Academic Deadlines & Exams ({upcomingDeadlines.length})
              </h4>
              <div className="flex flex-wrap gap-3 mt-2">
                {upcomingDeadlines.map((d) => (
                  <div
                    key={d.id}
                    className="px-3 py-1.5 rounded-xl bg-[#101A2C] border border-amber-500/20 text-xs flex items-center gap-2"
                  >
                    <span className="font-bold text-white">{d.title}</span>
                    <span className="text-amber-400 font-mono text-[11px]">
                      {d.date || d.day_of_week} ({d.start_time})
                    </span>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}

        {/* Day Selector */}
        <div className="flex items-center gap-2 overflow-x-auto bg-[#101A2C] border border-white/10 p-2 rounded-2xl">
          {days.map((day) => (
            <button
              key={day}
              onClick={() => setSelectedDay(day)}
              className={`flex-1 py-2 px-4 rounded-xl text-xs font-bold transition-all text-center whitespace-nowrap ${
                selectedDay === day
                  ? 'bg-gradient-to-r from-violet-600 to-cyan-500 text-white shadow-md'
                  : 'text-slate-400 hover:text-white hover:bg-white/5'
              }`}
            >
              {day}
            </button>
          ))}
        </div>

        {/* Daily Schedule Cards */}
        {loading ? (
          <div className="text-center py-20 text-slate-400 text-sm">Loading timetable...</div>
        ) : dayItems.length === 0 ? (
          <div className="text-center py-16 bg-[#101A2C]/40 border border-white/5 rounded-2xl">
            <CalendarDays className="w-10 h-10 text-slate-500 mx-auto mb-2" />
            <p className="text-sm font-semibold text-slate-300">No classes scheduled for {selectedDay}</p>
            <p className="text-xs text-slate-500 mt-1">Enjoy your study break or add a session above.</p>
          </div>
        ) : (
          <div className="space-y-4">
            {dayItems.map((item) => (
              <div
                key={item.id}
                className="p-5 rounded-2xl bg-[#101A2C] border border-white/10 hover:border-cyan-500/40 transition-all flex items-start justify-between gap-4"
              >
                <div className="flex items-start gap-4">
                  <div className="p-3 rounded-xl bg-[#152238] border border-white/5 text-center min-w-[90px]">
                    <Clock className="w-4 h-4 text-cyan-400 mx-auto mb-1" />
                    <p className="text-xs font-mono font-bold text-white">{item.start_time}</p>
                    <p className="text-[10px] font-mono text-slate-400">{item.end_time}</p>
                  </div>

                  <div>
                    <div className="flex items-center gap-2 mb-1.5">
                      <span
                        className={`px-2 py-0.5 rounded text-[10px] font-bold uppercase border ${getTypeBadge(
                          item.type
                        )}`}
                      >
                        {item.type}
                      </span>
                      {item.location && (
                        <span className="flex items-center gap-1 text-xs text-slate-400">
                          <MapPin className="w-3.5 h-3.5 text-violet-400" />
                          {item.location}
                        </span>
                      )}
                    </div>
                    <h3 className="text-base font-bold text-white mb-1">{item.title}</h3>
                    {item.notes && (
                      <p className="text-xs text-slate-300 leading-relaxed max-w-xl">{item.notes}</p>
                    )}
                  </div>
                </div>

                <button
                  onClick={() => handleDelete(item.id)}
                  className="p-2 rounded-xl text-slate-500 hover:text-red-400 hover:bg-white/5 transition-all"
                  title="Remove from schedule"
                >
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>
            ))}
          </div>
        )}

        {/* Add Modal */}
        {showAddModal && (
          <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/75 backdrop-blur-sm">
            <div className="bg-[#101A2C] border border-white/15 w-full max-w-lg rounded-2xl p-6 shadow-2xl">
              <h2 className="text-xl font-bold text-white mb-4">Add Timetable Item</h2>
              <form onSubmit={handleAddSchedule} className="space-y-4">
                <div>
                  <label className="block text-xs font-semibold text-slate-300 mb-1">Title / Class Name</label>
                  <input
                    type="text"
                    required
                    value={title}
                    onChange={(e) => setTitle(e.target.value)}
                    className="w-full bg-[#152238] border border-white/10 rounded-xl px-3 py-2 text-sm text-white focus:outline-none focus:border-cyan-400"
                    placeholder="e.g. Distributed Cloud Systems Lecture"
                  />
                </div>

                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <label className="block text-xs font-semibold text-slate-300 mb-1">Type</label>
                    <select
                      value={type}
                      onChange={(e) => setType(e.target.value as any)}
                      className="w-full bg-[#152238] border border-white/10 rounded-xl px-3 py-2 text-xs text-white focus:outline-none focus:border-cyan-400"
                    >
                      <option value="class">Class</option>
                      <option value="exam">Exam</option>
                      <option value="assignment">Assignment</option>
                      <option value="holiday">Holiday</option>
                    </select>
                  </div>
                  <div>
                    <label className="block text-xs font-semibold text-slate-300 mb-1">Day of Week</label>
                    <select
                      value={dayOfWeek}
                      onChange={(e) => setDayOfWeek(e.target.value)}
                      className="w-full bg-[#152238] border border-white/10 rounded-xl px-3 py-2 text-xs text-white focus:outline-none focus:border-cyan-400"
                    >
                      {days.map((d) => (
                        <option key={d} value={d}>
                          {d}
                        </option>
                      ))}
                    </select>
                  </div>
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
                  <label className="block text-xs font-semibold text-slate-300 mb-1">Venue / Room</label>
                  <input
                    type="text"
                    value={location}
                    onChange={(e) => setLocation(e.target.value)}
                    placeholder="e.g. Room 401, Science Tower"
                    className="w-full bg-[#152238] border border-white/10 rounded-xl px-3 py-2 text-xs text-white focus:outline-none focus:border-cyan-400"
                  />
                </div>

                <div>
                  <label className="block text-xs font-semibold text-slate-300 mb-1">Notes (Optional)</label>
                  <textarea
                    rows={2}
                    value={notes}
                    onChange={(e) => setNotes(e.target.value)}
                    placeholder="Prof name, syllabus topic, homework reminder..."
                    className="w-full bg-[#152238] border border-white/10 rounded-xl px-3 py-2 text-xs text-white focus:outline-none focus:border-cyan-400"
                  />
                </div>

                <div className="flex justify-end gap-3 pt-3 border-t border-white/10">
                  <button
                    type="button"
                    onClick={() => setShowAddModal(false)}
                    className="px-4 py-2 rounded-xl text-xs font-semibold text-slate-300 hover:bg-white/5"
                  >
                    Cancel
                  </button>
                  <button
                    type="submit"
                    className="px-5 py-2 rounded-xl bg-gradient-to-r from-violet-600 to-cyan-500 text-white text-xs font-bold shadow-md hover:opacity-90"
                  >
                    Add to Timetable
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
