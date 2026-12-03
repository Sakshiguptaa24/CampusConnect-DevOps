import React, { useEffect, useState } from 'react';
import api from '@/lib/api';
import { useAuth } from '@/contexts/AuthContext';
import type { CampusPoll } from '@/types';
import {
  Vote,
  CheckCircle2,
  Plus,
  Clock,
  Sparkles,
  BarChart3,
  HelpCircle,
} from 'lucide-react';

export const PollsPage: React.FC = () => {
  const { currentInstitution, isAdmin, isFaculty } = useAuth();
  const [polls, setPolls] = useState<CampusPoll[]>([]);
  const [loading, setLoading] = useState(true);
  const [votingId, setVotingId] = useState<number | null>(null);
  const [showCreateModal, setShowCreateModal] = useState(false);

  // Form State
  const [title, setTitle] = useState('');
  const [question, setQuestion] = useState('');
  const [options, setOptions] = useState<string[]>(['', '']);
  const [isAnonymous, setIsAnonymous] = useState(false);

  const fetchPolls = async () => {
    try {
      setLoading(true);
      const res = await api.get<CampusPoll[]>('/polls');
      setPolls(res.data);
    } catch (err) {
      console.error('Failed to load polls:', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchPolls();
  }, []);

  const handleVote = async (pollId: number, optionId: number) => {
    try {
      setVotingId(pollId);
      const res = await api.post<CampusPoll>(`/polls/${pollId}/vote`, {
        option_id: optionId,
      });
      setPolls((prev) => prev.map((p) => (p.id === pollId ? res.data : p)));
    } catch (err: any) {
      alert(err.response?.data?.detail || 'You have already voted in this poll');
    } finally {
      setVotingId(null);
    }
  };

  const handleCreatePoll = async (e: React.FormEvent) => {
    e.preventDefault();
    const cleanOpts = options.map((o) => o.trim()).filter(Boolean);
    if (cleanOpts.length < 2) {
      alert('Please provide at least 2 options');
      return;
    }
    try {
      await api.post('/polls', {
        title,
        question,
        options: cleanOpts,
        is_anonymous: isAnonymous,
      });
      setShowCreateModal(false);
      setTitle('');
      setQuestion('');
      setOptions(['', '']);
      fetchPolls();
    } catch (err) {
      alert('Failed to create poll');
    }
  };

  return (
    <div className="min-h-screen bg-[#070B14] text-slate-100 py-10 px-4 sm:px-6 lg:px-8">
      <div className="max-w-4xl mx-auto space-y-8">
        {/* Header */}
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-white/10 pb-6">
          <div>
            <div className="flex items-center gap-2 mb-2">
              <span className="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-violet-500/20 text-violet-400 border border-violet-500/30">
                Democratic Feedback
              </span>
              <span className="text-xs text-slate-400">
                {currentInstitution?.name || 'Campus Wide'}
              </span>
            </div>
            <h1 className="text-3xl font-extrabold text-white tracking-tight flex items-center gap-3">
              <Vote className="w-8 h-8 text-cyan-400" />
              Campus Polls & Student Sentiment
            </h1>
            <p className="text-sm text-slate-400 mt-1">
              Cast your vote on university schedules, fest agendas, dining additions, and campus policies.
            </p>
          </div>

          {(isAdmin || isFaculty) && (
            <button
              onClick={() => setShowCreateModal(true)}
              className="flex items-center gap-2 px-4 py-2.5 rounded-xl bg-gradient-to-r from-violet-600 to-cyan-500 text-white font-semibold text-sm shadow-lg shadow-violet-600/30 hover:opacity-95 transition-all"
            >
              <Plus className="w-4 h-4" />
              Create Campus Poll
            </button>
          )}
        </div>

        {/* Polls List */}
        {loading ? (
          <div className="text-center py-20 text-slate-400 text-sm">Loading polls...</div>
        ) : polls.length === 0 ? (
          <div className="text-center py-16 bg-[#101A2C]/40 border border-white/5 rounded-2xl">
            <Vote className="w-10 h-10 text-slate-500 mx-auto mb-2" />
            <p className="text-sm font-semibold text-slate-300">No active polls at this time</p>
            <p className="text-xs text-slate-500 mt-1">Check back later for new campus surveys.</p>
          </div>
        ) : (
          <div className="space-y-6">
            {polls.map((poll) => {
              const hasVoted = poll.user_voted_option_id !== null && poll.user_voted_option_id !== undefined;
              const total = poll.total_votes || 0;

              return (
                <div
                  key={poll.id}
                  className="p-6 rounded-2xl bg-[#101A2C] border border-white/10 shadow-xl space-y-4"
                >
                  <div className="flex items-start justify-between gap-4">
                    <div>
                      <div className="flex items-center gap-2 mb-1">
                        <span className="px-2 py-0.5 rounded text-[10px] font-bold uppercase bg-cyan-500/20 text-cyan-400 border border-cyan-500/30">
                          {poll.is_anonymous ? 'Anonymous Poll' : 'Verified Student Poll'}
                        </span>
                        {hasVoted && (
                          <span className="flex items-center gap-1 text-xs text-emerald-400 font-semibold">
                            <CheckCircle2 className="w-3.5 h-3.5" /> Voted
                          </span>
                        )}
                      </div>
                      <h3 className="text-lg font-bold text-white">{poll.title}</h3>
                      <p className="text-xs text-slate-300 mt-1 leading-relaxed">{poll.question}</p>
                    </div>

                    <span className="text-xs text-slate-400 font-mono whitespace-nowrap">
                      {total} {total === 1 ? 'vote' : 'votes'}
                    </span>
                  </div>

                  {/* Options List */}
                  <div className="space-y-2.5 pt-2">
                    {poll.options.map((opt) => {
                      const isSelected = poll.user_voted_option_id === opt.id;
                      const percentage = total > 0 ? Math.round((opt.vote_count / total) * 100) : 0;

                      return (
                        <div
                          key={opt.id}
                          onClick={() => !hasVoted && handleVote(poll.id, opt.id)}
                          className={`relative overflow-hidden p-3.5 rounded-xl border transition-all ${
                            hasVoted
                              ? isSelected
                                ? 'bg-cyan-500/10 border-cyan-500/50'
                                : 'bg-[#152238]/60 border-white/5 opacity-80'
                              : 'bg-[#152238] border-white/10 hover:border-cyan-400/60 cursor-pointer'
                          }`}
                        >
                          {/* Percentage Progress Bar */}
                          {hasVoted && (
                            <div
                              className={`absolute inset-y-0 left-0 transition-all duration-700 ${
                                isSelected ? 'bg-cyan-500/20' : 'bg-white/5'
                              }`}
                              style={{ width: `${percentage}%` }}
                            />
                          )}

                          <div className="relative flex items-center justify-between text-xs font-semibold">
                            <span className="text-white flex items-center gap-2">
                              {isSelected && <CheckCircle2 className="w-4 h-4 text-cyan-400" />}
                              {opt.text}
                            </span>
                            {hasVoted && (
                              <span className="font-mono text-cyan-300 text-[11px]">
                                {percentage}% ({opt.vote_count})
                              </span>
                            )}
                          </div>
                        </div>
                      );
                    })}
                  </div>

                  <div className="pt-2 flex items-center justify-between text-[11px] text-slate-500">
                    <span>Strict 1-vote-per-student enforced</span>
                    {poll.expires_at && <span>Closes: {poll.expires_at}</span>}
                  </div>
                </div>
              );
            })}
          </div>
        )}

        {/* Create Poll Modal */}
        {showCreateModal && (
          <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/75 backdrop-blur-sm">
            <div className="bg-[#101A2C] border border-white/15 w-full max-w-lg rounded-2xl p-6 shadow-2xl">
              <h2 className="text-xl font-bold text-white mb-4">Create Campus Poll</h2>
              <form onSubmit={handleCreatePoll} className="space-y-4">
                <div>
                  <label className="block text-xs font-semibold text-slate-300 mb-1">Poll Title</label>
                  <input
                    type="text"
                    required
                    value={title}
                    onChange={(e) => setTitle(e.target.value)}
                    className="w-full bg-[#152238] border border-white/10 rounded-xl px-3 py-2 text-sm text-white focus:outline-none focus:border-cyan-400"
                    placeholder="e.g. Hackathon 2026 Kickoff Time"
                  />
                </div>

                <div>
                  <label className="block text-xs font-semibold text-slate-300 mb-1">Question / Context</label>
                  <textarea
                    rows={2}
                    required
                    value={question}
                    onChange={(e) => setQuestion(e.target.value)}
                    className="w-full bg-[#152238] border border-white/10 rounded-xl px-3 py-2 text-xs text-white focus:outline-none focus:border-cyan-400"
                    placeholder="Provide the exact survey prompt..."
                  />
                </div>

                <div>
                  <label className="block text-xs font-semibold text-slate-300 mb-1">Voting Options</label>
                  <div className="space-y-2">
                    {options.map((opt, i) => (
                      <input
                        key={i}
                        type="text"
                        required
                        value={opt}
                        onChange={(e) => {
                          const copy = [...options];
                          copy[i] = e.target.value;
                          setOptions(copy);
                        }}
                        placeholder={`Option ${i + 1}`}
                        className="w-full bg-[#152238] border border-white/10 rounded-xl px-3 py-2 text-xs text-white focus:outline-none focus:border-cyan-400"
                      />
                    ))}
                  </div>
                  {options.length < 4 && (
                    <button
                      type="button"
                      onClick={() => setOptions([...options, ''])}
                      className="text-xs text-cyan-400 hover:underline mt-2 inline-block font-semibold"
                    >
                      + Add another option
                    </button>
                  )}
                </div>

                <div className="flex items-center gap-2">
                  <input
                    type="checkbox"
                    id="anon"
                    checked={isAnonymous}
                    onChange={(e) => setIsAnonymous(e.target.checked)}
                    className="rounded border-white/20 text-violet-500 focus:ring-0"
                  />
                  <label htmlFor="anon" className="text-xs text-slate-300">
                    Make vote counts anonymous to students
                  </label>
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
                    Launch Poll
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
