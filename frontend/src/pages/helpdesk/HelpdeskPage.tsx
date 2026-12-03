import React, { useEffect, useState } from 'react';
import api from '@/lib/api';
import { useAuth } from '@/contexts/AuthContext';
import type { HelpdeskTicket, TicketMessage } from '@/types';
import {
  LifeBuoy,
  Plus,
  MessageSquare,
  Send,
  CheckCircle2,
  AlertCircle,
  Clock,
  ChevronRight,
} from 'lucide-react';

export const HelpdeskPage: React.FC = () => {
  const { currentInstitution, user } = useAuth();
  const [tickets, setTickets] = useState<HelpdeskTicket[]>([]);
  const [loading, setLoading] = useState(true);
  const [selectedTicket, setSelectedTicket] = useState<HelpdeskTicket | null>(null);
  const [replyMessage, setReplyMessage] = useState('');
  const [showCreateModal, setShowCreateModal] = useState(false);

  // Form State
  const [title, setTitle] = useState('');
  const [description, setDescription] = useState('');
  const [category, setCategory] = useState('Network & IT');
  const [priority, setPriority] = useState<'low' | 'medium' | 'high' | 'urgent'>('medium');

  const fetchTickets = async () => {
    try {
      setLoading(true);
      const res = await api.get<HelpdeskTicket[]>('/helpdesk/tickets');
      setTickets(res.data);
      if (res.data.length > 0 && !selectedTicket) {
        setSelectedTicket(res.data[0]);
      }
    } catch (err) {
      console.error('Failed to load tickets:', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchTickets();
  }, []);

  const handleCreateTicket = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      const res = await api.post<HelpdeskTicket>('/helpdesk/tickets', {
        title,
        description,
        category,
        priority,
      });
      setTickets([res.data, ...tickets]);
      setSelectedTicket(res.data);
      setShowCreateModal(false);
      setTitle('');
      setDescription('');
    } catch (err) {
      alert('Failed to submit ticket');
    }
  };

  const handleSendReply = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedTicket || !replyMessage.trim()) return;

    try {
      const res = await api.post<TicketMessage>(
        `/helpdesk/tickets/${selectedTicket.id}/reply`,
        { message: replyMessage }
      );
      const updatedMessages = [...(selectedTicket.messages || []), res.data];
      const updatedTicket = { ...selectedTicket, messages: updatedMessages };
      setSelectedTicket(updatedTicket);
      setTickets((prev) =>
        prev.map((t) => (t.id === selectedTicket.id ? updatedTicket : t))
      );
      setReplyMessage('');
    } catch (err) {
      alert('Failed to send message');
    }
  };

  const getStatusBadge = (status: string) => {
    switch (status) {
      case 'resolved':
      case 'closed':
        return 'bg-emerald-500/20 text-emerald-400 border-emerald-500/30';
      case 'in_progress':
        return 'bg-blue-500/20 text-blue-400 border-blue-500/30';
      default:
        return 'bg-amber-500/20 text-amber-400 border-amber-500/30';
    }
  };

  return (
    <div className="min-h-screen bg-[#070B14] text-slate-100 py-10 px-4 sm:px-6 lg:px-8">
      <div className="max-w-7xl mx-auto space-y-8">
        {/* Header */}
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-white/10 pb-6">
          <div>
            <div className="flex items-center gap-2 mb-2">
              <span className="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-violet-500/20 text-violet-400 border border-violet-500/30">
                Support & Inquiries
              </span>
              <span className="text-xs text-slate-400">
                {currentInstitution?.name || 'Campus Wide'}
              </span>
            </div>
            <h1 className="text-3xl font-extrabold text-white tracking-tight flex items-center gap-3">
              <LifeBuoy className="w-8 h-8 text-cyan-400" />
              Campus Helpdesk & Grievances
            </h1>
            <p className="text-sm text-slate-400 mt-1">
              Submit support tickets for Wi-Fi, lab equipment, hostel maintenance, and academic issues.
            </p>
          </div>

          <button
            onClick={() => setShowCreateModal(true)}
            className="flex items-center gap-2 px-4 py-2.5 rounded-xl bg-gradient-to-r from-violet-600 to-cyan-500 text-white font-semibold text-sm shadow-lg shadow-violet-600/30 hover:opacity-95 transition-all"
          >
            <Plus className="w-4 h-4" />
            Open Support Ticket
          </button>
        </div>

        {/* Tickets Grid: List (5 cols) + Ticket Conversation (7 cols) */}
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-8">
          <div className="lg:col-span-5 space-y-3">
            <h2 className="text-xs font-bold text-slate-400 uppercase tracking-wider mb-2">
              Your Tickets ({tickets.length})
            </h2>

            {loading ? (
              <div className="text-slate-400 text-sm py-10 text-center">Loading tickets...</div>
            ) : tickets.length === 0 ? (
              <div className="text-center py-12 bg-[#101A2C]/40 border border-white/5 rounded-2xl">
                <LifeBuoy className="w-8 h-8 text-slate-500 mx-auto mb-2" />
                <p className="text-xs font-semibold text-slate-300">No support tickets found</p>
                <p className="text-[11px] text-slate-500 mt-1">Need help? Open a new request above.</p>
              </div>
            ) : (
              tickets.map((t) => {
                const isSelected = selectedTicket?.id === t.id;
                return (
                  <div
                    key={t.id}
                    onClick={() => setSelectedTicket(t)}
                    className={`p-4 rounded-2xl border cursor-pointer transition-all ${
                      isSelected
                        ? 'bg-[#152238] border-cyan-500/50 shadow-md'
                        : 'bg-[#101A2C]/80 border-white/10 hover:border-white/20'
                    }`}
                  >
                    <div className="flex items-center justify-between text-xs mb-1.5">
                      <span className="font-mono font-bold text-cyan-400">#{t.ticket_number}</span>
                      <span className={`px-2 py-0.5 rounded text-[10px] font-bold uppercase border ${getStatusBadge(t.status)}`}>
                        {t.status}
                      </span>
                    </div>

                    <h3 className="text-sm font-bold text-white line-clamp-1 mb-1">{t.title}</h3>
                    <p className="text-xs text-slate-400 line-clamp-2 leading-relaxed">
                      {t.description}
                    </p>

                    <div className="flex items-center justify-between text-[11px] text-slate-500 mt-3 pt-2 border-t border-white/5">
                      <span>{t.category}</span>
                      <span>{new Date(t.created_at).toLocaleDateString()}</span>
                    </div>
                  </div>
                );
              })
            )}
          </div>

          {/* Ticket Messages View */}
          <div className="lg:col-span-7">
            {selectedTicket ? (
              <div className="bg-[#101A2C] border border-white/10 rounded-2xl p-6 shadow-xl flex flex-col h-[560px]">
                {/* Header */}
                <div className="border-b border-white/10 pb-4 mb-4">
                  <div className="flex items-center justify-between mb-1">
                    <span className="text-xs font-mono font-bold text-cyan-400">
                      Ticket #{selectedTicket.ticket_number}
                    </span>
                    <span className={`px-2 py-0.5 rounded text-[10px] font-bold uppercase border ${getStatusBadge(selectedTicket.status)}`}>
                      {selectedTicket.status}
                    </span>
                  </div>
                  <h3 className="text-lg font-bold text-white">{selectedTicket.title}</h3>
                  <p className="text-xs text-slate-400 mt-1">
                    Category: <span className="text-slate-200">{selectedTicket.category}</span> • Priority:{' '}
                    <span className="text-slate-200 uppercase font-semibold">{selectedTicket.priority}</span>
                  </p>
                </div>

                {/* Message Scroll Area */}
                <div className="flex-1 overflow-y-auto space-y-3 pr-2 mb-4">
                  {/* Original Description */}
                  <div className="p-3.5 rounded-xl bg-[#152238] border border-white/5">
                    <p className="text-[11px] font-bold text-cyan-400 mb-1">Issue Description</p>
                    <p className="text-xs text-slate-200 leading-relaxed whitespace-pre-line">
                      {selectedTicket.description}
                    </p>
                  </div>

                  {/* Thread Replies */}
                  {(selectedTicket.messages || []).map((msg) => {
                    const isCurrentUser = msg.sender_id === user?.id;
                    return (
                      <div
                        key={msg.id}
                        className={`p-3 rounded-xl text-xs max-w-[85%] ${
                          isCurrentUser
                            ? 'ml-auto bg-violet-600/30 border border-violet-500/40 text-violet-100'
                            : 'mr-auto bg-[#152238] border border-white/10 text-slate-200'
                        }`}
                      >
                        <div className="flex items-center justify-between gap-4 text-[10px] text-slate-400 mb-1">
                          <span className="font-semibold text-cyan-300">
                            {msg.sender_name || (isCurrentUser ? 'You' : 'Staff / Support')}
                          </span>
                          <span>{new Date(msg.created_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}</span>
                        </div>
                        <p className="leading-relaxed">{msg.message}</p>
                      </div>
                    );
                  })}
                </div>

                {/* Reply Input */}
                <form onSubmit={handleSendReply} className="flex items-center gap-2 pt-3 border-t border-white/10">
                  <input
                    type="text"
                    value={replyMessage}
                    onChange={(e) => setReplyMessage(e.target.value)}
                    placeholder="Type reply or follow-up note..."
                    className="flex-1 bg-[#152238] border border-white/10 rounded-xl px-3 py-2 text-xs text-white placeholder-slate-400 focus:outline-none focus:border-cyan-400"
                  />
                  <button
                    type="submit"
                    disabled={!replyMessage.trim()}
                    className="flex items-center gap-1.5 px-4 py-2 rounded-xl bg-gradient-to-r from-violet-600 to-cyan-500 text-white text-xs font-bold shadow-md hover:opacity-90 disabled:opacity-40"
                  >
                    <Send className="w-3.5 h-3.5" /> Reply
                  </button>
                </form>
              </div>
            ) : (
              <div className="text-center py-20 text-slate-500 text-sm">
                Select a ticket on the left to view response status and conversation history.
              </div>
            )}
          </div>
        </div>

        {/* Create Ticket Modal */}
        {showCreateModal && (
          <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/75 backdrop-blur-sm">
            <div className="bg-[#101A2C] border border-white/15 w-full max-w-lg rounded-2xl p-6 shadow-2xl">
              <h2 className="text-xl font-bold text-white mb-4">Open Support Ticket</h2>
              <form onSubmit={handleCreateTicket} className="space-y-4">
                <div>
                  <label className="block text-xs font-semibold text-slate-300 mb-1">Subject</label>
                  <input
                    type="text"
                    required
                    value={title}
                    onChange={(e) => setTitle(e.target.value)}
                    className="w-full bg-[#152238] border border-white/10 rounded-xl px-3 py-2 text-sm text-white focus:outline-none focus:border-cyan-400"
                    placeholder="e.g. Hostel Wi-Fi connection dropping"
                  />
                </div>

                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <label className="block text-xs font-semibold text-slate-300 mb-1">Category</label>
                    <select
                      value={category}
                      onChange={(e) => setCategory(e.target.value)}
                      className="w-full bg-[#152238] border border-white/10 rounded-xl px-3 py-2 text-xs text-white focus:outline-none focus:border-cyan-400"
                    >
                      <option value="Network & IT">Network & IT</option>
                      <option value="Hostel & Facilities">Hostel & Facilities</option>
                      <option value="Academics & Exams">Academics & Exams</option>
                      <option value="Library">Library</option>
                      <option value="Other">Other</option>
                    </select>
                  </div>
                  <div>
                    <label className="block text-xs font-semibold text-slate-300 mb-1">Priority</label>
                    <select
                      value={priority}
                      onChange={(e) => setPriority(e.target.value as any)}
                      className="w-full bg-[#152238] border border-white/10 rounded-xl px-3 py-2 text-xs text-white focus:outline-none focus:border-cyan-400"
                    >
                      <option value="low">Low</option>
                      <option value="medium">Medium</option>
                      <option value="high">High</option>
                      <option value="urgent">Urgent</option>
                    </select>
                  </div>
                </div>

                <div>
                  <label className="block text-xs font-semibold text-slate-300 mb-1">Detailed Description</label>
                  <textarea
                    rows={4}
                    required
                    value={description}
                    onChange={(e) => setDescription(e.target.value)}
                    placeholder="Provide relevant floor, room number, or specific device error..."
                    className="w-full bg-[#152238] border border-white/10 rounded-xl px-3 py-2 text-xs text-white focus:outline-none focus:border-cyan-400"
                  />
                </div>

                <div className="flex justify-end gap-3 pt-3 border-t border-white/10">
                  <button
                    type="button"
                    onClick={() => setShowCreateModal(false)}
                    className="px-4 py-2 rounded-xl text-xs font-semibold text-slate-300 hover:bg-white/5"
                  >
                    Cancel
                  </button>
                  <button
                    type="submit"
                    className="px-5 py-2 rounded-xl bg-gradient-to-r from-violet-600 to-cyan-500 text-white text-xs font-bold shadow-md hover:opacity-90"
                  >
                    Submit Ticket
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
