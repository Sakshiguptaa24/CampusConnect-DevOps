import React, { useEffect, useState } from 'react';
import api from '@/lib/api';
import { useAuth } from '@/contexts/AuthContext';
import type { Club, ClubPost } from '@/types';
import {
  Users,
  Compass,
  MessageSquare,
  Plus,
  Send,
  CheckCircle2,
  Sparkles,
  ExternalLink,
} from 'lucide-react';

export const ClubsPage: React.FC = () => {
  const { currentInstitution, user } = useAuth();
  const [clubs, setClubs] = useState<Club[]>([]);
  const [loading, setLoading] = useState(true);
  const [selectedClub, setSelectedClub] = useState<Club | null>(null);
  const [posts, setPosts] = useState<ClubPost[]>([]);
  const [newPostContent, setNewPostContent] = useState('');
  const [categoryFilter, setCategoryFilter] = useState('All');
  const [joiningId, setJoiningId] = useState<number | null>(null);

  const fetchClubs = async () => {
    try {
      setLoading(true);
      const res = await api.get<Club[]>('/clubs');
      setClubs(res.data);
      if (res.data.length > 0 && !selectedClub) {
        setSelectedClub(res.data[0]);
        fetchPosts(res.data[0].id);
      }
    } catch (err) {
      console.error('Failed to load clubs:', err);
    } finally {
      setLoading(false);
    }
  };

  const fetchPosts = async (clubId: number) => {
    try {
      const res = await api.get<ClubPost[]>(`/clubs/${clubId}/posts`);
      setPosts(res.data);
    } catch (err) {
      console.error('Failed to load posts:', err);
    }
  };

  useEffect(() => {
    fetchClubs();
  }, []);

  const handleSelectClub = (club: Club) => {
    setSelectedClub(club);
    fetchPosts(club.id);
  };

  const handleJoinClub = async (clubId: number) => {
    try {
      setJoiningId(clubId);
      const res = await api.post(`/clubs/${clubId}/join`);
      const { is_member, member_count } = res.data;
      setClubs((prev) =>
        prev.map((c) =>
          c.id === clubId ? { ...c, is_member, member_count } : c
        )
      );
      if (selectedClub?.id === clubId) {
        setSelectedClub((prev) => (prev ? { ...prev, is_member, member_count } : null));
      }
    } catch (err) {
      alert('Failed to update membership');
    } finally {
      setJoiningId(null);
    }
  };

  const handleCreatePost = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedClub || !newPostContent.trim()) return;
    try {
      const res = await api.post<ClubPost>(`/clubs/${selectedClub.id}/posts`, {
        content: newPostContent,
      });
      setPosts([res.data, ...posts]);
      setNewPostContent('');
    } catch (err) {
      alert('Failed to submit post');
    }
  };

  const categories = ['All', 'Technical', 'Cultural', 'Arts', 'Sports'];

  const filteredClubs = clubs.filter((c) =>
    categoryFilter === 'All' ? true : c.category.toLowerCase() === categoryFilter.toLowerCase()
  );

  return (
    <div className="min-h-screen bg-[#070B14] text-slate-100 py-10 px-4 sm:px-6 lg:px-8">
      <div className="max-w-7xl mx-auto space-y-8">
        {/* Header */}
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-white/10 pb-6">
          <div>
            <div className="flex items-center gap-2 mb-2">
              <span className="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-cyan-500/20 text-cyan-400 border border-cyan-500/30">
                Student Communities
              </span>
              <span className="text-xs text-slate-400">
                {currentInstitution?.name || 'Campus Wide'}
              </span>
            </div>
            <h1 className="text-3xl font-extrabold text-white tracking-tight flex items-center gap-3">
              <Users className="w-8 h-8 text-violet-400" />
              Clubs & Student Societies
            </h1>
            <p className="text-sm text-slate-400 mt-1">
              Join active campus chapters, collaborate on projects, and follow community updates.
            </p>
          </div>
        </div>

        {/* Category Pills */}
        <div className="flex items-center gap-2 overflow-x-auto pb-2">
          {categories.map((cat) => (
            <button
              key={cat}
              onClick={() => setCategoryFilter(cat)}
              className={`px-4 py-1.5 rounded-xl text-xs font-semibold transition-all whitespace-nowrap ${
                categoryFilter === cat
                  ? 'bg-violet-600/30 text-cyan-300 border border-cyan-400/50 shadow-sm'
                  : 'bg-[#101A2C] text-slate-400 hover:text-white border border-white/5'
              }`}
            >
              {cat}
            </button>
          ))}
        </div>

        {/* Main Grid: Clubs List + Club Details & Discussion */}
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-8">
          {/* Left Column: Clubs List (5 cols) */}
          <div className="lg:col-span-5 space-y-4">
            {loading ? (
              <div className="text-slate-400 text-sm py-10 text-center">Loading clubs...</div>
            ) : filteredClubs.length === 0 ? (
              <div className="text-slate-400 text-sm py-10 text-center">No clubs registered.</div>
            ) : (
              filteredClubs.map((club) => {
                const isSelected = selectedClub?.id === club.id;
                return (
                  <div
                    key={club.id}
                    onClick={() => handleSelectClub(club)}
                    className={`p-5 rounded-2xl border cursor-pointer transition-all ${
                      isSelected
                        ? 'bg-[#152238] border-cyan-500/60 shadow-lg shadow-cyan-500/10'
                        : 'bg-[#101A2C]/80 border-white/10 hover:border-white/20'
                    }`}
                  >
                    <div className="flex items-start justify-between gap-3 mb-2">
                      <div className="flex items-center gap-3">
                        <div className="w-10 h-10 rounded-xl bg-gradient-to-tr from-violet-600 to-cyan-500 flex items-center justify-center font-bold text-white text-sm shadow-md">
                          {club.name.charAt(0)}
                        </div>
                        <div>
                          <h3 className="text-base font-bold text-white leading-tight">
                            {club.name}
                          </h3>
                          <span className="text-[11px] font-semibold text-cyan-400 uppercase tracking-wide">
                            {club.category}
                          </span>
                        </div>
                      </div>
                      <span className="px-2 py-0.5 rounded text-[11px] font-medium bg-white/5 text-slate-300 border border-white/10">
                        {club.member_count || 0} members
                      </span>
                    </div>

                    <p className="text-xs text-slate-300 line-clamp-2 mt-2 leading-relaxed">
                      {club.description || 'Active campus organization.'}
                    </p>

                    <div className="flex items-center justify-between mt-4 pt-3 border-t border-white/5">
                      <span className="text-[11px] text-slate-500">
                        Slug: <span className="font-mono text-slate-400">@{club.slug}</span>
                      </span>
                      <button
                        onClick={(e) => {
                          e.stopPropagation();
                          handleJoinClub(club.id);
                        }}
                        disabled={joiningId === club.id}
                        className={`px-3 py-1 rounded-lg text-xs font-semibold transition-all ${
                          club.is_member
                            ? 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/40 hover:bg-emerald-500/30'
                            : 'bg-violet-600 text-white hover:bg-violet-500 shadow-sm'
                        }`}
                      >
                        {club.is_member ? 'Member ✓' : '+ Join Club'}
                      </button>
                    </div>
                  </div>
                );
              })
            )}
          </div>

          {/* Right Column: Selected Club Feed & Details (7 cols) */}
          <div className="lg:col-span-7 space-y-6">
            {selectedClub ? (
              <>
                <div className="p-6 rounded-2xl bg-[#101A2C] border border-white/10 shadow-xl space-y-4">
                  <div className="flex items-start justify-between gap-4">
                    <div>
                      <h2 className="text-2xl font-black text-white">{selectedClub.name}</h2>
                      <p className="text-xs text-cyan-400 font-semibold mt-1">
                        Category: {selectedClub.category} • {selectedClub.member_count || 0} Members
                      </p>
                    </div>
                    <button
                      onClick={() => handleJoinClub(selectedClub.id)}
                      className={`px-4 py-2 rounded-xl text-xs font-bold transition-all ${
                        selectedClub.is_member
                          ? 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/40'
                          : 'bg-gradient-to-r from-violet-600 to-cyan-500 text-white shadow-md'
                      }`}
                    >
                      {selectedClub.is_member ? 'Joined (Click to Leave)' : 'Join Community'}
                    </button>
                  </div>
                  <p className="text-sm text-slate-300 leading-relaxed">
                    {selectedClub.description}
                  </p>
                </div>

                {/* Post Input */}
                <div className="p-4 rounded-2xl bg-[#152238]/60 border border-white/10">
                  <form onSubmit={handleCreatePost} className="space-y-3">
                    <textarea
                      rows={2}
                      value={newPostContent}
                      onChange={(e) => setNewPostContent(e.target.value)}
                      placeholder={`Share an update or event with ${selectedClub.name}...`}
                      className="w-full bg-[#101A2C] border border-white/10 rounded-xl px-3 py-2 text-xs text-white placeholder-slate-400 focus:outline-none focus:border-cyan-400"
                    />
                    <div className="flex justify-end">
                      <button
                        type="submit"
                        disabled={!newPostContent.trim()}
                        className="flex items-center gap-1.5 px-4 py-1.5 rounded-xl bg-violet-600 text-white text-xs font-semibold hover:bg-violet-500 disabled:opacity-40"
                      >
                        <Send className="w-3.5 h-3.5" /> Post Update
                      </button>
                    </div>
                  </form>
                </div>

                {/* Posts Feed */}
                <div className="space-y-4">
                  <h4 className="text-xs font-bold uppercase tracking-wider text-slate-400 flex items-center gap-2">
                    <MessageSquare className="w-4 h-4 text-cyan-400" />
                    Community Discussion ({posts.length})
                  </h4>

                  {posts.length === 0 ? (
                    <div className="p-8 text-center text-slate-500 text-xs bg-[#101A2C]/40 rounded-xl border border-white/5">
                      No posts yet in this community. Be the first to start a conversation!
                    </div>
                  ) : (
                    posts.map((post) => (
                      <div
                        key={post.id}
                        className="p-4 rounded-2xl bg-[#101A2C]/80 border border-white/10 space-y-2"
                      >
                        <div className="flex items-center justify-between text-xs">
                          <span className="font-semibold text-cyan-300">
                            {post.author_name || 'Community Member'}
                          </span>
                          <span className="text-slate-500 text-[11px]">
                            {new Date(post.created_at).toLocaleDateString(undefined, {
                              month: 'short',
                              day: 'numeric',
                              hour: '2-digit',
                              minute: '2-digit',
                            })}
                          </span>
                        </div>
                        <p className="text-xs text-slate-200 leading-relaxed whitespace-pre-line">
                          {post.content}
                        </p>
                      </div>
                    ))
                  )}
                </div>
              </>
            ) : (
              <div className="text-center py-20 text-slate-500 text-sm">
                Select a club on the left to view community posts and activities.
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};
