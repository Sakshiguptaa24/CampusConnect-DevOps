import React, { useEffect, useState } from 'react';
import api from '@/lib/api';
import { useAuth } from '@/contexts/AuthContext';
import type { LostFoundItem } from '@/types';
import {
  Search,
  Plus,
  ShieldCheck,
  MapPin,
  Calendar,
  AlertCircle,
  CheckCircle,
  HelpCircle,
} from 'lucide-react';

export const LostFoundPage: React.FC = () => {
  const { currentInstitution } = useAuth();
  const [items, setItems] = useState<LostFoundItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [typeFilter, setTypeFilter] = useState<'all' | 'lost' | 'found'>('all');
  const [searchQuery, setSearchQuery] = useState('');
  const [showReportModal, setShowReportModal] = useState(false);
  const [claimingItem, setClaimingItem] = useState<LostFoundItem | null>(null);
  const [claimDetails, setClaimDetails] = useState('');

  // Form State
  const [type, setType] = useState<'lost' | 'found'>('found');
  const [category, setCategory] = useState('Electronics');
  const [title, setTitle] = useState('');
  const [description, setDescription] = useState('');
  const [location, setLocation] = useState('');

  const fetchItems = async () => {
    try {
      setLoading(true);
      const res = await api.get<LostFoundItem[]>('/lost-found');
      setItems(res.data);
    } catch (err) {
      console.error('Failed to load lost & found items:', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchItems();
  }, []);

  const handleReport = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.post('/lost-found', {
        type,
        category,
        title,
        description,
        location,
        date_reported: new Date().toISOString().split('T')[0],
      });
      setShowReportModal(false);
      setTitle('');
      setDescription('');
      setLocation('');
      fetchItems();
    } catch (err) {
      alert('Failed to report item');
    }
  };

  const handleClaim = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!claimingItem) return;
    try {
      await api.post(`/lost-found/${claimingItem.id}/claim`, {
        verification_details: claimDetails,
      });
      alert('Claim submitted for security verification!');
      setClaimingItem(null);
      setClaimDetails('');
    } catch (err) {
      alert('Failed to submit claim');
    }
  };

  const filtered = items.filter((item) => {
    const matchType = typeFilter === 'all' || item.type === typeFilter;
    const matchSearch =
      item.title.toLowerCase().includes(searchQuery.toLowerCase()) ||
      item.description.toLowerCase().includes(searchQuery.toLowerCase()) ||
      item.location.toLowerCase().includes(searchQuery.toLowerCase());
    return matchType && matchSearch;
  });

  return (
    <div className="min-h-screen bg-[#070B14] text-slate-100 py-10 px-4 sm:px-6 lg:px-8">
      <div className="max-w-6xl mx-auto space-y-8">
        {/* Header */}
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-white/10 pb-6">
          <div>
            <div className="flex items-center gap-2 mb-2">
              <span className="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-violet-500/20 text-violet-400 border border-violet-500/30">
                Campus Recovery
              </span>
              <span className="text-xs text-slate-400">
                {currentInstitution?.name || 'Campus Wide'}
              </span>
            </div>
            <h1 className="text-3xl font-extrabold text-white tracking-tight flex items-center gap-3">
              <HelpCircle className="w-8 h-8 text-cyan-400" />
              Lost & Found Bulletin
            </h1>
            <p className="text-sm text-slate-400 mt-1">
              Recover misplaced belongings with security verification and privacy-masked reporter contacts.
            </p>
          </div>

          <button
            onClick={() => setShowReportModal(true)}
            className="flex items-center gap-2 px-4 py-2.5 rounded-xl bg-gradient-to-r from-violet-600 to-cyan-500 text-white font-semibold text-sm shadow-lg shadow-violet-600/30 hover:opacity-95 transition-all"
          >
            <Plus className="w-4 h-4" />
            Report Lost / Found
          </button>
        </div>

        {/* Filters */}
        <div className="flex flex-col sm:flex-row items-center justify-between gap-4 bg-[#101A2C] border border-white/10 p-4 rounded-2xl">
          <div className="flex items-center gap-2">
            {(['all', 'lost', 'found'] as const).map((t) => (
              <button
                key={t}
                onClick={() => setTypeFilter(t)}
                className={`px-4 py-1.5 rounded-xl text-xs font-bold uppercase tracking-wider transition-all ${
                  typeFilter === t
                    ? t === 'lost'
                      ? 'bg-amber-500/20 text-amber-400 border border-amber-500/50'
                      : t === 'found'
                      ? 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/50'
                      : 'bg-cyan-500/20 text-cyan-400 border border-cyan-500/50'
                    : 'text-slate-400 hover:text-white'
                }`}
              >
                {t}
              </button>
            ))}
          </div>

          <div className="relative w-full sm:w-72">
            <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              placeholder="Search lost & found..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="w-full bg-[#152238] border border-white/10 rounded-xl pl-9 pr-3 py-2 text-xs text-white focus:outline-none focus:border-cyan-400"
            />
          </div>
        </div>

        {/* Items Grid */}
        {loading ? (
          <div className="text-center py-20 text-slate-400 text-sm">Loading listings...</div>
        ) : filtered.length === 0 ? (
          <div className="text-center py-16 bg-[#101A2C]/40 border border-white/5 rounded-2xl">
            <CheckCircle className="w-10 h-10 text-emerald-400 mx-auto mb-2" />
            <p className="text-sm font-semibold text-slate-300">No active lost & found items</p>
            <p className="text-xs text-slate-500 mt-1">Everything seems accounted for!</p>
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {filtered.map((item) => (
              <div
                key={item.id}
                className="p-5 rounded-2xl bg-[#101A2C] border border-white/10 hover:border-cyan-500/40 transition-all flex flex-col justify-between"
              >
                <div>
                  <div className="flex items-center justify-between gap-2 mb-3">
                    <span
                      className={`px-2.5 py-0.5 rounded-full text-[10px] font-bold uppercase tracking-wider border ${
                        item.type === 'found'
                          ? 'bg-emerald-500/20 text-emerald-400 border-emerald-500/40'
                          : 'bg-amber-500/20 text-amber-400 border-amber-500/40'
                      }`}
                    >
                      {item.type}
                    </span>
                    <span className="text-xs text-slate-400 font-medium">
                      {item.category}
                    </span>
                  </div>

                  <h3 className="text-base font-bold text-white mb-2 line-clamp-1">{item.title}</h3>
                  <p className="text-xs text-slate-300 line-clamp-3 leading-relaxed mb-4">
                    {item.description}
                  </p>

                  <div className="space-y-1.5 text-xs text-slate-400 pt-3 border-t border-white/5">
                    <div className="flex items-center gap-2">
                      <MapPin className="w-3.5 h-3.5 text-cyan-400" />
                      <span>{item.location}</span>
                    </div>
                    <div className="flex items-center gap-2">
                      <Calendar className="w-3.5 h-3.5 text-slate-500" />
                      <span>Reported: {item.date_reported}</span>
                    </div>
                    {item.contact_masked && (
                      <div className="flex items-center gap-2 text-violet-400">
                        <ShieldCheck className="w-3.5 h-3.5" />
                        <span>Masked Contact: {item.contact_masked}</span>
                      </div>
                    )}
                  </div>
                </div>

                <div className="mt-5 pt-4 border-t border-white/5 flex items-center justify-between">
                  <span className="text-[11px] text-slate-500 uppercase font-semibold">
                    Status: {item.status}
                  </span>
                  {item.type === 'found' && (
                    <button
                      onClick={() => setClaimingItem(item)}
                      className="px-3 py-1.5 rounded-xl bg-violet-600 text-white text-xs font-semibold hover:bg-violet-500 shadow-sm"
                    >
                      Claim Item
                    </button>
                  )}
                </div>
              </div>
            ))}
          </div>
        )}

        {/* Claim Modal */}
        {claimingItem && (
          <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/75 backdrop-blur-sm">
            <div className="bg-[#101A2C] border border-white/15 w-full max-w-md rounded-2xl p-6 shadow-2xl">
              <h2 className="text-xl font-bold text-white mb-2">Claim Property Verification</h2>
              <p className="text-xs text-slate-300 mb-4">
                Claiming: <span className="font-semibold text-cyan-400">{claimingItem.title}</span>
              </p>
              <form onSubmit={handleClaim} className="space-y-4">
                <div>
                  <label className="block text-xs font-semibold text-slate-300 mb-1">
                    Identifying Features / Proof of Ownership
                  </label>
                  <textarea
                    rows={4}
                    required
                    value={claimDetails}
                    onChange={(e) => setClaimDetails(e.target.value)}
                    placeholder="Describe specific scratches, serial numbers, wallpapers, stickers, or invoice info that only the true owner would know..."
                    className="w-full bg-[#152238] border border-white/10 rounded-xl px-3 py-2 text-xs text-white focus:outline-none focus:border-cyan-400"
                  />
                </div>
                <div className="flex justify-end gap-3 pt-3 border-t border-white/10">
                  <button
                    type="button"
                    onClick={() => setClaimingItem(null)}
                    className="px-4 py-2 rounded-xl text-xs font-semibold text-slate-300 hover:bg-white/5"
                  >
                    Cancel
                  </button>
                  <button
                    type="submit"
                    className="px-5 py-2 rounded-xl bg-gradient-to-r from-violet-600 to-cyan-500 text-white text-xs font-bold shadow-md hover:opacity-90"
                  >
                    Submit Verification
                  </button>
                </div>
              </form>
            </div>
          </div>
        )}

        {/* Report Modal */}
        {showReportModal && (
          <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/75 backdrop-blur-sm">
            <div className="bg-[#101A2C] border border-white/15 w-full max-w-lg rounded-2xl p-6 shadow-2xl">
              <h2 className="text-xl font-bold text-white mb-4">Report Lost or Found Item</h2>
              <form onSubmit={handleReport} className="space-y-4">
                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <label className="block text-xs font-semibold text-slate-300 mb-1">Type</label>
                    <select
                      value={type}
                      onChange={(e) => setType(e.target.value as any)}
                      className="w-full bg-[#152238] border border-white/10 rounded-xl px-3 py-2 text-xs text-white focus:outline-none focus:border-cyan-400"
                    >
                      <option value="found">I Found Something</option>
                      <option value="lost">I Lost Something</option>
                    </select>
                  </div>
                  <div>
                    <label className="block text-xs font-semibold text-slate-300 mb-1">Category</label>
                    <select
                      value={category}
                      onChange={(e) => setCategory(e.target.value)}
                      className="w-full bg-[#152238] border border-white/10 rounded-xl px-3 py-2 text-xs text-white focus:outline-none focus:border-cyan-400"
                    >
                      <option value="Electronics">Electronics</option>
                      <option value="Accessories">Accessories & Bags</option>
                      <option value="Books">Books & Calculators</option>
                      <option value="ID Cards">ID Cards & Documents</option>
                      <option value="Keys">Keys</option>
                      <option value="Other">Other</option>
                    </select>
                  </div>
                </div>

                <div>
                  <label className="block text-xs font-semibold text-slate-300 mb-1">Item Title</label>
                  <input
                    type="text"
                    required
                    value={title}
                    onChange={(e) => setTitle(e.target.value)}
                    className="w-full bg-[#152238] border border-white/10 rounded-xl px-3 py-2 text-sm text-white focus:outline-none focus:border-cyan-400"
                    placeholder="e.g. Sony Wireless Headphones"
                  />
                </div>

                <div>
                  <label className="block text-xs font-semibold text-slate-300 mb-1">Location Discovered / Lost</label>
                  <input
                    type="text"
                    required
                    value={location}
                    onChange={(e) => setLocation(e.target.value)}
                    className="w-full bg-[#152238] border border-white/10 rounded-xl px-3 py-2 text-xs text-white focus:outline-none focus:border-cyan-400"
                    placeholder="e.g. Science Block, 2nd Floor Study Lounge"
                  />
                </div>

                <div>
                  <label className="block text-xs font-semibold text-slate-300 mb-1">Description</label>
                  <textarea
                    rows={3}
                    required
                    value={description}
                    onChange={(e) => setDescription(e.target.value)}
                    placeholder="Color, brand, distinguishing features..."
                    className="w-full bg-[#152238] border border-white/10 rounded-xl px-3 py-2 text-xs text-white focus:outline-none focus:border-cyan-400"
                  />
                </div>

                <div className="flex justify-end gap-3 pt-3 border-t border-white/10">
                  <button
                    type="button"
                    onClick={() => setShowReportModal(false)}
                    className="px-4 py-2 rounded-xl text-xs font-semibold text-slate-300 hover:bg-white/5"
                  >
                    Cancel
                  </button>
                  <button
                    type="submit"
                    className="px-5 py-2 rounded-xl bg-gradient-to-r from-violet-600 to-cyan-500 text-white text-xs font-bold shadow-md hover:opacity-90"
                  >
                    Post Listing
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
