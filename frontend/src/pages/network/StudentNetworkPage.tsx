import React, { useEffect, useState } from 'react';
import api from '@/lib/api';
import { useAuth } from '@/contexts/AuthContext';
import type { StudentProfile, StudyGroup } from '@/types';
import {
  Users2,
  GraduationCap,
  Sparkles,
  Search,
  ExternalLink,
  Plus,
  Video,
  CheckCircle,
} from 'lucide-react';

export const StudentNetworkPage: React.FC = () => {
  const { currentInstitution, user } = useAuth();
  const [activeTab, setActiveTab] = useState<'directory' | 'groups'>('directory');
  const [profiles, setProfiles] = useState<StudentProfile[]>([]);
  const [studyGroups, setStudyGroups] = useState<StudyGroup[]>([]);
  const [loading, setLoading] = useState(true);
  const [searchQuery, setSearchQuery] = useState('');
  const [showGroupModal, setShowGroupModal] = useState(false);

  // Study Group Form
  const [groupName, setGroupName] = useState('');
  const [subject, setSubject] = useState('');
  const [department, setDepartment] = useState('Computer Science');
  const [meetingLink, setMeetingLink] = useState('');
  const [description, setDescription] = useState('');

  const fetchData = async () => {
    try {
      setLoading(true);
      const [profRes, grpRes] = await Promise.all([
        api.get<StudentProfile[]>('/network/directory'),
        api.get<StudyGroup[]>('/network/study-groups'),
      ]);
      setProfiles(profRes.data);
      setStudyGroups(grpRes.data);
    } catch (err) {
      console.error('Failed to load student network data:', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, []);

  const handleJoinGroup = async (groupId: number) => {
    try {
      const res = await api.post(`/network/study-groups/${groupId}/join`);
      setStudyGroups((prev) =>
        prev.map((g) =>
          g.id === groupId
            ? { ...g, is_member: res.data.is_member, member_count: res.data.member_count }
            : g
        )
      );
    } catch (err) {
      alert('Failed to update group membership');
    }
  };

  const handleCreateGroup = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.post('/network/study-groups', {
        name: groupName,
        subject,
        department,
        meeting_link: meetingLink,
        description,
        max_members: 8,
      });
      setShowGroupModal(false);
      setGroupName('');
      setSubject('');
      setMeetingLink('');
      setDescription('');
      fetchData();
    } catch (err) {
      alert('Failed to create study group');
    }
  };

  const filteredProfiles = profiles.filter((p) => {
    const q = searchQuery.toLowerCase();
    return (
      p.full_name.toLowerCase().includes(q) ||
      (p.skills && p.skills.toLowerCase().includes(q)) ||
      (p.interests && p.interests.toLowerCase().includes(q)) ||
      (p.department && p.department.toLowerCase().includes(q))
    );
  });

  return (
    <div className="min-h-screen bg-[#070B14] text-slate-100 py-10 px-4 sm:px-6 lg:px-8">
      <div className="max-w-6xl mx-auto space-y-8">
        {/* Header */}
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-white/10 pb-6">
          <div>
            <div className="flex items-center gap-2 mb-2">
              <span className="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-violet-500/20 text-violet-400 border border-violet-500/30">
                Peer Learning & Collaboration
              </span>
              <span className="text-xs text-slate-400">
                {currentInstitution?.name || 'Campus Wide'}
              </span>
            </div>
            <h1 className="text-3xl font-extrabold text-white tracking-tight flex items-center gap-3">
              <Users2 className="w-8 h-8 text-cyan-400" />
              Student Network & Mentorship
            </h1>
            <p className="text-sm text-slate-400 mt-1">
              Connect with classmates, find student mentors, and join collaborative study circles.
            </p>
          </div>

          {activeTab === 'groups' && (
            <button
              onClick={() => setShowGroupModal(true)}
              className="flex items-center gap-2 px-4 py-2.5 rounded-xl bg-gradient-to-r from-violet-600 to-cyan-500 text-white font-semibold text-sm shadow-lg shadow-violet-600/30 hover:opacity-95 transition-all"
            >
              <Plus className="w-4 h-4" />
              Create Study Circle
            </button>
          )}
        </div>

        {/* Tab Switcher */}
        <div className="flex items-center justify-between gap-4 bg-[#101A2C] border border-white/10 p-2 rounded-2xl">
          <div className="flex items-center gap-2">
            <button
              onClick={() => setActiveTab('directory')}
              className={`px-4 py-2 rounded-xl text-xs font-bold transition-all ${
                activeTab === 'directory'
                  ? 'bg-gradient-to-r from-violet-600 to-cyan-500 text-white shadow-md'
                  : 'text-slate-400 hover:text-white'
              }`}
            >
              Student Directory
            </button>
            <button
              onClick={() => setActiveTab('groups')}
              className={`px-4 py-2 rounded-xl text-xs font-bold transition-all ${
                activeTab === 'groups'
                  ? 'bg-gradient-to-r from-violet-600 to-cyan-500 text-white shadow-md'
                  : 'text-slate-400 hover:text-white'
              }`}
            >
              Study Circles ({studyGroups.length})
            </button>
          </div>

          {activeTab === 'directory' && (
            <div className="relative w-72">
              <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
              <input
                type="text"
                placeholder="Search skills, names, tech..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="w-full bg-[#152238] border border-white/10 rounded-xl pl-9 pr-3 py-1.5 text-xs text-white focus:outline-none focus:border-cyan-400"
              />
            </div>
          )}
        </div>

        {/* Directory View */}
        {activeTab === 'directory' && (
          loading ? (
            <div className="text-center py-20 text-slate-400 text-sm">Loading directory...</div>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
              {filteredProfiles.map((p) => (
                <div
                  key={p.id}
                  className="p-5 rounded-2xl bg-[#101A2C] border border-white/10 hover:border-cyan-500/40 transition-all flex flex-col justify-between"
                >
                  <div>
                    <div className="flex items-start justify-between gap-2 mb-3">
                      <div className="flex items-center gap-3">
                        <div className="w-10 h-10 rounded-full bg-gradient-to-tr from-violet-600 to-cyan-400 flex items-center justify-center font-bold text-white text-sm shadow-md">
                          {p.full_name.charAt(0)}
                        </div>
                        <div>
                          <h3 className="text-sm font-bold text-white leading-tight">
                            {p.full_name}
                          </h3>
                          <span className="text-[11px] text-slate-400">
                            {p.department || 'Student'}
                          </span>
                        </div>
                      </div>
                      {p.is_mentor && (
                        <span className="flex items-center gap-1 px-2 py-0.5 rounded text-[10px] font-bold bg-amber-500/20 text-amber-300 border border-amber-500/40">
                          <GraduationCap className="w-3 h-3" /> Mentor
                        </span>
                      )}
                    </div>

                    <p className="text-xs text-slate-300 line-clamp-3 leading-relaxed mb-3">
                      {p.bio || 'Active collegiate participant & tech enthusiast.'}
                    </p>

                    {p.skills && (
                      <div className="flex flex-wrap gap-1.5 mb-2">
                        {p.skills.split(',').map((skill, idx) => (
                          <span
                            key={idx}
                            className="px-2 py-0.5 rounded text-[10px] font-medium bg-[#152238] text-cyan-300 border border-white/5"
                          >
                            {skill.trim()}
                          </span>
                        ))}
                      </div>
                    )}
                  </div>

                  <div className="mt-4 pt-3 border-t border-white/5 flex items-center justify-between text-xs">
                    <span className="text-slate-500 capitalize">{p.role}</span>
                    {p.github_url && (
                      <a
                        href={p.github_url}
                        target="_blank"
                        rel="noreferrer"
                        className="flex items-center gap-1 text-cyan-400 hover:text-cyan-300 text-xs font-medium"
                      >
                        GitHub <ExternalLink className="w-3 h-3" />
                      </a>
                    )}
                  </div>
                </div>
              ))}
            </div>
          )
        )}

        {/* Study Groups View */}
        {activeTab === 'groups' && (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            {studyGroups.map((g) => (
              <div
                key={g.id}
                className="p-6 rounded-2xl bg-[#101A2C] border border-white/10 hover:border-violet-500/40 transition-all flex flex-col justify-between"
              >
                <div>
                  <div className="flex items-center justify-between gap-2 mb-2">
                    <span className="px-2.5 py-0.5 rounded-full text-[10px] font-bold uppercase tracking-wider bg-cyan-500/20 text-cyan-400 border border-cyan-500/40">
                      {g.department}
                    </span>
                    <span className="text-xs text-slate-400">
                      {g.member_count || 1}/{g.max_members} spots
                    </span>
                  </div>

                  <h3 className="text-lg font-bold text-white mb-1">{g.name}</h3>
                  <p className="text-xs font-semibold text-violet-400 mb-2">{g.subject}</p>
                  <p className="text-xs text-slate-300 leading-relaxed mb-4">
                    {g.description || 'Weekly group discussions and assignment preparation.'}
                  </p>
                </div>

                <div className="pt-4 border-t border-white/5 flex items-center justify-between">
                  {g.meeting_link ? (
                    <a
                      href={g.meeting_link}
                      target="_blank"
                      rel="noreferrer"
                      className="flex items-center gap-1 text-xs text-cyan-400 hover:underline"
                    >
                      <Video className="w-3.5 h-3.5" /> Meeting Link
                    </a>
                  ) : (
                    <span className="text-xs text-slate-500">In-Person Sessions</span>
                  )}

                  <button
                    onClick={() => handleJoinGroup(g.id)}
                    className={`px-4 py-1.5 rounded-xl text-xs font-bold transition-all ${
                      g.is_member
                        ? 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/40'
                        : 'bg-violet-600 text-white hover:bg-violet-500 shadow-md'
                    }`}
                  >
                    {g.is_member ? 'Joined ✓' : 'Join Group'}
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}

        {/* Create Study Group Modal */}
        {showGroupModal && (
          <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/75 backdrop-blur-sm">
            <div className="bg-[#101A2C] border border-white/15 w-full max-w-lg rounded-2xl p-6 shadow-2xl">
              <h2 className="text-xl font-bold text-white mb-4">Create Study Circle</h2>
              <form onSubmit={handleCreateGroup} className="space-y-4">
                <div>
                  <label className="block text-xs font-semibold text-slate-300 mb-1">Group Name</label>
                  <input
                    type="text"
                    required
                    value={groupName}
                    onChange={(e) => setGroupName(e.target.value)}
                    className="w-full bg-[#152238] border border-white/10 rounded-xl px-3 py-2 text-sm text-white focus:outline-none focus:border-cyan-400"
                    placeholder="e.g. LeetCode 75 Algorithm Circle"
                  />
                </div>

                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <label className="block text-xs font-semibold text-slate-300 mb-1">Subject</label>
                    <input
                      type="text"
                      required
                      value={subject}
                      onChange={(e) => setSubject(e.target.value)}
                      className="w-full bg-[#152238] border border-white/10 rounded-xl px-3 py-2 text-xs text-white focus:outline-none focus:border-cyan-400"
                      placeholder="e.g. Data Structures"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-semibold text-slate-300 mb-1">Department</label>
                    <input
                      type="text"
                      required
                      value={department}
                      onChange={(e) => setDepartment(e.target.value)}
                      className="w-full bg-[#152238] border border-white/10 rounded-xl px-3 py-2 text-xs text-white focus:outline-none focus:border-cyan-400"
                      placeholder="e.g. Computer Science"
                    />
                  </div>
                </div>

                <div>
                  <label className="block text-xs font-semibold text-slate-300 mb-1">Video Meeting Link (Optional)</label>
                  <input
                    type="text"
                    value={meetingLink}
                    onChange={(e) => setMeetingLink(e.target.value)}
                    className="w-full bg-[#152238] border border-white/10 rounded-xl px-3 py-2 text-xs text-white focus:outline-none focus:border-cyan-400"
                    placeholder="https://meet.google.com/xyz or https://meet.jit.si/..."
                  />
                </div>

                <div>
                  <label className="block text-xs font-semibold text-slate-300 mb-1">Description</label>
                  <textarea
                    rows={3}
                    value={description}
                    onChange={(e) => setDescription(e.target.value)}
                    placeholder="Weekly goals, focus topics, meeting cadence..."
                    className="w-full bg-[#152238] border border-white/10 rounded-xl px-3 py-2 text-xs text-white focus:outline-none focus:border-cyan-400"
                  />
                </div>

                <div className="flex justify-end gap-3 pt-3 border-t border-white/10">
                  <button
                    type="button"
                    onClick={() => setShowGroupModal(false)}
                    className="px-4 py-2 rounded-xl text-xs font-semibold text-slate-300 hover:bg-white/5"
                  >
                    Cancel
                  </button>
                  <button
                    type="submit"
                    className="px-5 py-2 rounded-xl bg-gradient-to-r from-violet-600 to-cyan-500 text-white text-xs font-bold shadow-md hover:opacity-90"
                  >
                    Create Group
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
