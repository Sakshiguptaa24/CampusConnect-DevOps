import React, { useEffect, useState } from 'react';
import api from '@/lib/api';
import { LoadingSpinner } from '@/components/shared/LoadingSpinner';
import { ConfirmDialog } from '@/components/shared/ConfirmDialog';
import {
  Plus,
  Search,
  Edit2,
  Trash2,
  X,
  Calendar,
  Clock,
  MapPin,
  Users,
  CheckCircle2,
  AlertTriangle,
} from 'lucide-react';
import { formatDate, getCategoryColor } from '@/lib/utils';
import type { Event } from '@/types';

export const EventManagementPage: React.FC = () => {
  const [events, setEvents] = useState<Event[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [searchTerm, setSearchTerm] = useState('');

  // Modal State
  const [modalOpen, setModalOpen] = useState(false);
  const [editingEvent, setEditingEvent] = useState<Event | null>(null);
  const [deleteConfirmOpen, setDeleteConfirmOpen] = useState(false);
  const [eventToDelete, setEventToDelete] = useState<Event | null>(null);

  const [formData, setFormData] = useState({
    title: '',
    description: '',
    date: '',
    time: '10:00',
    end_time: '12:00',
    location: '',
    category: 'Technology',
    capacity: 100,
    image_url: '',
  });

  const [notification, setNotification] = useState<{ type: 'success' | 'error'; message: string } | null>(null);

  const fetchEvents = () => {
    setIsLoading(true);
    api
      .get('/events?page=1&page_size=100')
      .then((res) => {
        const items = res.data.events || res.data.items || [];
        setEvents(items);
      })
      .catch(console.error)
      .finally(() => setIsLoading(false));
  };

  useEffect(() => {
    fetchEvents();
  }, []);

  const openCreateModal = () => {
    setEditingEvent(null);
    setFormData({
      title: '',
      description: '',
      date: new Date().toISOString().split('T')[0],
      time: '10:00',
      end_time: '13:00',
      location: 'Science Hall 101',
      category: 'Technology',
      capacity: 50,
      image_url: 'https://images.unsplash.com/photo-1540575467063-178a50c2df87?w=1200&auto=format&fit=crop&q=80',
    });
    setModalOpen(true);
  };

  const openEditModal = (ev: Event) => {
    setEditingEvent(ev);
    setFormData({
      title: ev.title,
      description: ev.description || '',
      date: ev.date,
      time: ev.time,
      end_time: ev.end_time || '',
      location: ev.location,
      category: ev.category,
      capacity: ev.capacity,
      image_url: ev.image_url || '',
    });
    setModalOpen(true);
  };

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      if (editingEvent) {
        await api.put(`/events/${editingEvent.id}`, formData);
        setNotification({ type: 'success', message: 'Event successfully updated!' });
      } else {
        await api.post('/events', formData);
        setNotification({ type: 'success', message: 'New event successfully created!' });
      }
      setModalOpen(false);
      fetchEvents();
      setTimeout(() => setNotification(null), 4000);
    } catch (err: any) {
      setNotification({
        type: 'error',
        message: err.response?.data?.detail || 'Failed to save event.',
      });
    }
  };

  const handleDelete = async () => {
    if (!eventToDelete) return;
    setDeleteConfirmOpen(false);
    try {
      await api.delete(`/events/${eventToDelete.id}`);
      setNotification({ type: 'success', message: 'Event removed successfully.' });
      fetchEvents();
      setTimeout(() => setNotification(null), 4000);
    } catch (err: any) {
      setNotification({
        type: 'error',
        message: err.response?.data?.detail || 'Failed to delete event.',
      });
    }
  };

  const filteredEvents = events.filter((ev) =>
    ev.title.toLowerCase().includes(searchTerm.toLowerCase()) ||
    ev.category.toLowerCase().includes(searchTerm.toLowerCase()) ||
    ev.location.toLowerCase().includes(searchTerm.toLowerCase())
  );

  return (
    <div className="space-y-6 animate-fadeIn">
      {/* Top Banner */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-6 border-b border-dark-border">
        <div>
          <h1 className="text-2xl font-black text-dark-text tracking-tight">Events Management</h1>
          <p className="text-xs text-dark-muted mt-1">
            Create, modify schedules, adjust capacity limits, and monitor registrations
          </p>
        </div>

        <button
          onClick={openCreateModal}
          className="inline-flex items-center gap-2 px-4 py-2.5 bg-gradient-to-r from-primary-600 to-indigo-600 hover:from-primary-500 hover:to-indigo-500 text-white font-bold text-xs rounded-xl shadow-glow-primary transition-all active:scale-95"
        >
          <Plus className="w-4 h-4" />
          <span>Add New Event</span>
        </button>
      </div>

      {notification && (
        <div
          className={`p-4 rounded-2xl text-xs flex items-center gap-2 border animate-fadeIn ${notification.type === 'success'
            ? 'bg-emerald-950/70 border-emerald-800/40 text-emerald-300'
            : 'bg-rose-950/70 border-rose-800/40 text-rose-300'
            }`}
        >
          {notification.type === 'success' ? (
            <CheckCircle2 className="w-4 h-4 text-emerald-400 flex-shrink-0" />
          ) : (
            <AlertTriangle className="w-4 h-4 text-rose-400 flex-shrink-0" />
          )}
          <span>{notification.message}</span>
        </div>
      )}

      {/* Search Input */}
      <div className="relative">
        <Search className="absolute left-3.5 top-1/2 -translate-y-1/2 w-4 h-4 text-dark-muted" />
        <input
          type="text"
          value={searchTerm}
          onChange={(e) => setSearchTerm(e.target.value)}
          placeholder="Filter events by title, category, or venue..."
          className="w-full pl-10 pr-4 py-2.5 bg-dark-card border border-dark-border rounded-xl text-xs text-dark-text placeholder:text-dark-muted/60 focus:outline-none focus:ring-2 focus:ring-primary-500/30 focus:border-primary-500/60"
        />
      </div>

      {/* Events Roster Table */}
      {isLoading ? (
        <LoadingSpinner text="Fetching events..." className="py-20" />
      ) : (
        <div className="bg-dark-card rounded-3xl border border-dark-border overflow-hidden shadow-card">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-dark-border text-dark-muted uppercase font-bold text-[10px] tracking-wider bg-dark-surface/40">
                  <th className="py-3.5 px-4">Title & Venue</th>
                  <th className="py-3.5 px-4">Category</th>
                  <th className="py-3.5 px-4">Schedule</th>
                  <th className="py-3.5 px-4">Capacity</th>
                  <th className="py-3.5 px-4 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-dark-border">
                {filteredEvents.map((ev) => (
                  <tr key={ev.id} className="hover:bg-dark-surface/40 transition-colors">
                    <td className="py-3.5 px-4">
                      <p className="font-bold text-dark-text">{ev.title}</p>
                      <p className="text-[11px] text-dark-muted flex items-center gap-1 mt-0.5">
                        <MapPin className="w-3 h-3 text-accent-sky" />
                        <span>{ev.location}</span>
                      </p>
                    </td>
                    <td className="py-3.5 px-4">
                      <span className={`px-2.5 py-0.5 rounded-full text-[10px] font-bold border ${getCategoryColor(ev.category)}`}>
                        {ev.category}
                      </span>
                    </td>
                    <td className="py-3.5 px-4 text-dark-muted">
                      <div className="flex items-center gap-1.5 font-medium text-dark-text">
                        <Calendar className="w-3 h-3 text-primary-400" />
                        <span>{formatDate(ev.date)}</span>
                      </div>
                      <div className="flex items-center gap-1.5 text-[11px] text-dark-muted mt-0.5">
                        <Clock className="w-3 h-3" />
                        <span>{ev.time}</span>
                      </div>
                    </td>
                    <td className="py-3.5 px-4 font-mono">
                      <span className="font-bold text-dark-text">{ev.registered_count}</span>
                      <span className="text-dark-muted"> / {ev.capacity}</span>
                    </td>
                    <td className="py-3.5 px-4 text-right">
                      <div className="flex items-center justify-end gap-2">
                        <button
                          onClick={() => openEditModal(ev)}
                          className="p-1.5 text-dark-muted hover:text-primary-400 hover:bg-dark-surface rounded-lg transition-colors"
                          title="Edit Event"
                        >
                          <Edit2 className="w-4 h-4" />
                        </button>
                        <button
                          onClick={() => {
                            setEventToDelete(ev);
                            setDeleteConfirmOpen(true);
                          }}
                          className="p-1.5 text-dark-muted hover:text-rose-400 hover:bg-rose-950/40 rounded-lg transition-colors"
                          title="Delete Event"
                        >
                          <Trash2 className="w-4 h-4" />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Create / Edit Event Modal */}
      {modalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-dark-bg/80 backdrop-blur-md animate-fadeIn">
          <div className="bg-dark-card rounded-3xl max-w-lg w-full p-6 sm:p-8 shadow-2xl border border-dark-border max-h-[90vh] overflow-y-auto">
            <div className="flex items-center justify-between pb-4 border-b border-dark-border mb-6">
              <h3 className="text-lg font-black text-dark-text">
                {editingEvent ? 'Modify Event Details' : 'Create New Campus Event'}
              </h3>
              <button
                onClick={() => setModalOpen(false)}
                className="p-1 text-dark-muted hover:text-dark-text rounded-lg hover:bg-dark-surface"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            <form onSubmit={handleSave} className="space-y-4 text-xs">
              <div>
                <label className="block text-[11px] font-bold text-dark-muted uppercase tracking-wider mb-1">
                  Event Title
                </label>
                <input
                  type="text"
                  value={formData.title}
                  onChange={(e) => setFormData({ ...formData, title: e.target.value })}
                  placeholder="e.g. AI & Cloud Tech Summit 2026"
                  required
                  className="w-full px-3.5 py-2.5 bg-dark-surface border border-dark-border rounded-xl text-dark-text focus:outline-none focus:ring-2 focus:ring-primary-500/30"
                />
              </div>

              <div>
                <label className="block text-[11px] font-bold text-dark-muted uppercase tracking-wider mb-1">
                  Description
                </label>
                <textarea
                  value={formData.description}
                  onChange={(e) => setFormData({ ...formData, description: e.target.value })}
                  rows={3}
                  required
                  className="w-full px-3.5 py-2.5 bg-dark-surface border border-dark-border rounded-xl text-dark-text focus:outline-none focus:ring-2 focus:ring-primary-500/30"
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-[11px] font-bold text-dark-muted uppercase tracking-wider mb-1">
                    Event Date
                  </label>
                  <input
                    type="date"
                    value={formData.date}
                    onChange={(e) => setFormData({ ...formData, date: e.target.value })}
                    required
                    className="w-full px-3.5 py-2.5 bg-dark-surface border border-dark-border rounded-xl text-dark-text focus:outline-none focus:ring-2 focus:ring-primary-500/30"
                  />
                </div>
                <div>
                  <label className="block text-[11px] font-bold text-dark-muted uppercase tracking-wider mb-1">
                    Category
                  </label>
                  <select
                    value={formData.category}
                    onChange={(e) => setFormData({ ...formData, category: e.target.value })}
                    className="w-full px-3.5 py-2.5 bg-dark-surface border border-dark-border rounded-xl text-dark-text focus:outline-none focus:ring-2 focus:ring-primary-500/30"
                  >
                    <option value="Technology">Technology</option>
                    <option value="Hackathons">Hackathons</option>
                    <option value="Cultural">Cultural</option>
                    <option value="Sports">Sports</option>
                    <option value="Music">Music</option>
                    <option value="Design">Design</option>
                    <option value="Workshop">Workshop</option>
                    <option value="Seminar">Seminar</option>
                  </select>
                </div>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-[11px] font-bold text-dark-muted uppercase tracking-wider mb-1">
                    Start Time
                  </label>
                  <input
                    type="time"
                    value={formData.time}
                    onChange={(e) => setFormData({ ...formData, time: e.target.value })}
                    required
                    className="w-full px-3.5 py-2.5 bg-dark-surface border border-dark-border rounded-xl text-dark-text focus:outline-none focus:ring-2 focus:ring-primary-500/30"
                  />
                </div>
                <div>
                  <label className="block text-[11px] font-bold text-dark-muted uppercase tracking-wider mb-1">
                    Capacity
                  </label>
                  <input
                    type="number"
                    value={formData.capacity}
                    onChange={(e) => setFormData({ ...formData, capacity: parseInt(e.target.value) || 1 })}
                    min={1}
                    required
                    className="w-full px-3.5 py-2.5 bg-dark-surface border border-dark-border rounded-xl text-dark-text focus:outline-none focus:ring-2 focus:ring-primary-500/30"
                  />
                </div>
              </div>

              <div>
                <label className="block text-[11px] font-bold text-dark-muted uppercase tracking-wider mb-1">
                  Venue / Location
                </label>
                <input
                  type="text"
                  value={formData.location}
                  onChange={(e) => setFormData({ ...formData, location: e.target.value })}
                  placeholder="e.g. Main Auditorium, Science Block"
                  required
                  className="w-full px-3.5 py-2.5 bg-dark-surface border border-dark-border rounded-xl text-dark-text focus:outline-none focus:ring-2 focus:ring-primary-500/30"
                />
              </div>

              <div className="pt-4 border-t border-dark-border flex items-center justify-end gap-3">
                <button
                  type="button"
                  onClick={() => setModalOpen(false)}
                  className="px-4 py-2.5 bg-dark-surface text-dark-muted hover:text-dark-text rounded-xl"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="px-5 py-2.5 bg-primary-600 hover:bg-primary-500 text-white font-bold rounded-xl shadow-glow-primary"
                >
                  {editingEvent ? 'Save Changes' : 'Create Event'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Delete Confirmation Dialog */}
      <ConfirmDialog
        isOpen={deleteConfirmOpen}
        title="Delete Event?"
        message={`Are you sure you want to permanently delete "${eventToDelete?.title}"? All associated registrations and ticket passes will be revoked.`}
        confirmLabel="Yes, Delete Event"
        cancelLabel="Cancel"
        isDestructive={true}
        onConfirm={handleDelete}
        onCancel={() => setDeleteConfirmOpen(false)}
      />
    </div>
  );
};
