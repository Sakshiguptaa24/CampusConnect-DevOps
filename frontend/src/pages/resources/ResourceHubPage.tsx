import React, { useEffect, useState } from 'react';
import api from '@/lib/api';
import { useAuth } from '@/contexts/AuthContext';
import type { AcademicResource } from '@/types';
import {
  BookOpen,
  Download,
  FileText,
  Filter,
  CheckCircle,
  Plus,
  Search,
  FolderArchive,
  Layers,
} from 'lucide-react';

export const ResourceHubPage: React.FC = () => {
  const { currentInstitution, user, isAdmin, isFaculty } = useAuth();
  const [resources, setResources] = useState<AcademicResource[]>([]);
  const [loading, setLoading] = useState(true);
  const [departmentFilter, setDepartmentFilter] = useState('all');
  const [semesterFilter, setSemesterFilter] = useState('all');
  const [typeFilter, setTypeFilter] = useState('all');
  const [searchQuery, setSearchQuery] = useState('');
  const [showUploadModal, setShowUploadModal] = useState(false);

  // Form state
  const [title, setTitle] = useState('');
  const [description, setDescription] = useState('');
  const [department, setDepartment] = useState('Computer Science & Engineering');
  const [semester, setSemester] = useState('Semester 3');
  const [subject, setSubject] = useState('');
  const [resourceType, setResourceType] = useState<'notes' | 'pyq' | 'syllabus' | 'lab_manual' | 'reference'>('notes');
  const [fileName, setFileName] = useState('');

  const fetchResources = async () => {
    try {
      setLoading(true);
      const res = await api.get<AcademicResource[]>('/resources');
      setResources(res.data);
    } catch (err) {
      console.error('Failed to load resources:', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchResources();
  }, []);

  const handleDownload = async (resourceId: number, fileName: string) => {
    try {
      await api.post(`/resources/${resourceId}/download`);
      setResources((prev) =>
        prev.map((r) => (r.id === resourceId ? { ...r, download_count: r.download_count + 1 } : r))
      );
      // Simulate file download
      alert(`Downloading: ${fileName}`);
    } catch (err) {
      console.error(err);
    }
  };

  const handleUpload = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.post('/resources', {
        title,
        description,
        department,
        semester,
        subject,
        resource_type: resourceType,
        file_url: `/files/${fileName || 'resource.pdf'}`,
        file_name: fileName || 'resource.pdf',
        file_size_kb: 2048,
      });
      setShowUploadModal(false);
      setTitle('');
      setSubject('');
      setFileName('');
      fetchResources();
    } catch (err) {
      alert('Failed to upload resource');
    }
  };

  const filtered = resources.filter((item) => {
    const matchDept = departmentFilter === 'all' || item.department.toLowerCase().includes(departmentFilter.toLowerCase());
    const matchSem = semesterFilter === 'all' || item.semester.toLowerCase() === semesterFilter.toLowerCase();
    const matchType = typeFilter === 'all' || item.resource_type === typeFilter;
    const matchSearch =
      item.title.toLowerCase().includes(searchQuery.toLowerCase()) ||
      item.subject.toLowerCase().includes(searchQuery.toLowerCase());
    return matchDept && matchSem && matchType && matchSearch;
  });

  return (
    <div className="min-h-screen bg-[#070B14] text-slate-100 py-10 px-4 sm:px-6 lg:px-8">
      <div className="max-w-6xl mx-auto space-y-8">
        {/* Header */}
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-white/10 pb-6">
          <div>
            <div className="flex items-center gap-2 mb-2">
              <span className="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-violet-500/20 text-violet-400 border border-violet-500/30">
                Academic Resource Repository
              </span>
              <span className="text-xs text-slate-400">
                {currentInstitution?.name || 'Campus Wide'}
              </span>
            </div>
            <h1 className="text-3xl font-extrabold text-white tracking-tight flex items-center gap-3">
              <BookOpen className="w-8 h-8 text-cyan-400" />
              Notes, PYQs & Syllabus Hub
            </h1>
            <p className="text-sm text-slate-400 mt-1">
              Peer-verified lecture notes, past exam questions, and official university syllabi.
            </p>
          </div>

          <button
            onClick={() => setShowUploadModal(true)}
            className="flex items-center gap-2 px-4 py-2.5 rounded-xl bg-gradient-to-r from-violet-600 to-cyan-500 text-white font-semibold text-sm shadow-lg shadow-violet-600/30 hover:opacity-95 transition-all"
          >
            <Plus className="w-4 h-4" />
            Upload Material
          </button>
        </div>

        {/* Storage Notice for Public Free Hosting */}
        <div className="rounded-xl bg-amber-500/10 border border-amber-500/30 px-4 py-3 text-xs text-amber-200 flex flex-col sm:flex-row sm:items-center justify-between gap-2">
          <span>
            <strong className="font-semibold text-amber-300">Temporary Upload Storage:</strong>{' '}
            Catalog entries persist in PostgreSQL, while newly uploaded file attachments on free ephemeral hosting are temporary and reset when the backend restarts or sleeps.
          </span>
        </div>

        {/* Filters */}
        <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-4 gap-3 bg-[#101A2C] border border-white/10 p-4 rounded-2xl">
          <div>
            <label className="block text-[11px] font-semibold text-slate-400 uppercase mb-1">
              Resource Type
            </label>
            <select
              value={typeFilter}
              onChange={(e) => setTypeFilter(e.target.value)}
              className="w-full bg-[#152238] border border-white/10 rounded-xl px-3 py-2 text-xs text-white focus:outline-none focus:border-cyan-400"
            >
              <option value="all">All Types</option>
              <option value="notes">Lecture Notes</option>
              <option value="pyq">Past Year Questions (PYQs)</option>
              <option value="syllabus">Syllabus</option>
              <option value="lab_manual">Lab Manuals</option>
            </select>
          </div>

          <div>
            <label className="block text-[11px] font-semibold text-slate-400 uppercase mb-1">
              Semester
            </label>
            <select
              value={semesterFilter}
              onChange={(e) => setSemesterFilter(e.target.value)}
              className="w-full bg-[#152238] border border-white/10 rounded-xl px-3 py-2 text-xs text-white focus:outline-none focus:border-cyan-400"
            >
              <option value="all">All Semesters</option>
              <option value="semester 1">Semester 1</option>
              <option value="semester 2">Semester 2</option>
              <option value="semester 3">Semester 3</option>
              <option value="semester 4">Semester 4</option>
              <option value="semester 5">Semester 5</option>
              <option value="semester 6">Semester 6</option>
            </select>
          </div>

          <div className="sm:col-span-2">
            <label className="block text-[11px] font-semibold text-slate-400 uppercase mb-1">
              Search by Subject or Title
            </label>
            <div className="relative">
              <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
              <input
                type="text"
                placeholder="e.g. Data Structures, Machine Learning..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="w-full bg-[#152238] border border-white/10 rounded-xl pl-9 pr-3 py-2 text-xs text-white focus:outline-none focus:border-cyan-400"
              />
            </div>
          </div>
        </div>

        {/* Resources Grid */}
        {loading ? (
          <div className="text-center py-20 text-slate-400 text-sm">Loading repository...</div>
        ) : filtered.length === 0 ? (
          <div className="text-center py-16 bg-[#101A2C]/40 border border-white/5 rounded-2xl">
            <FolderArchive className="w-10 h-10 text-slate-500 mx-auto mb-2" />
            <p className="text-sm font-semibold text-slate-300">No resources matched your filter</p>
            <p className="text-xs text-slate-500 mt-1">Try selecting a different semester or type.</p>
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
            {filtered.map((item) => (
              <div
                key={item.id}
                className="p-5 rounded-2xl bg-[#101A2C] border border-white/10 hover:border-cyan-500/40 transition-all flex flex-col justify-between"
              >
                <div>
                  <div className="flex items-center justify-between gap-2 mb-3">
                    <span className="px-2.5 py-0.5 rounded-full text-[10px] font-bold uppercase tracking-wider bg-cyan-500/20 text-cyan-400 border border-cyan-500/40">
                      {item.resource_type}
                    </span>
                    <span className="text-xs text-slate-400 font-medium">
                      {item.semester}
                    </span>
                  </div>

                  <h3 className="text-base font-bold text-white line-clamp-2 mb-1">
                    {item.title}
                  </h3>
                  <p className="text-xs font-semibold text-violet-400 mb-2">
                    {item.subject} • {item.department}
                  </p>
                  <p className="text-xs text-slate-300 line-clamp-3 leading-relaxed">
                    {item.description || 'Verified study materials and lecture documents.'}
                  </p>
                </div>

                <div className="mt-5 pt-4 border-t border-white/5 flex items-center justify-between">
                  <div className="text-xs text-slate-400">
                    <span>{Math.round(item.file_size_kb / 1024 * 10) / 10} MB</span>
                    <span className="mx-1.5">•</span>
                    <span className="text-slate-300 font-semibold">{item.download_count} downloads</span>
                  </div>

                  <button
                    onClick={() => handleDownload(item.id, item.file_name)}
                    className="flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-violet-600/30 text-cyan-300 border border-cyan-500/40 hover:bg-violet-600/50 text-xs font-semibold transition-all"
                  >
                    <Download className="w-3.5 h-3.5" />
                    Download
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}

        {/* Upload Modal */}
        {showUploadModal && (
          <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/70 backdrop-blur-sm">
            <div className="bg-[#101A2C] border border-white/15 w-full max-w-lg rounded-2xl p-6 shadow-2xl">
              <h2 className="text-xl font-bold text-white mb-2">Upload Academic Resource</h2>
              <p className="text-xs text-amber-300/90 bg-amber-500/10 border border-amber-500/20 rounded-lg px-3 py-2 mb-4">
                Note: In free ephemeral cloud hosting, uploaded files are temporary and clear on container restart; database metadata remains persisted.
              </p>
              <form onSubmit={handleUpload} className="space-y-4">
                <div>
                  <label className="block text-xs font-semibold text-slate-300 mb-1">Document Title</label>
                  <input
                    type="text"
                    required
                    value={title}
                    onChange={(e) => setTitle(e.target.value)}
                    className="w-full bg-[#152238] border border-white/10 rounded-xl px-3 py-2 text-sm text-white focus:outline-none focus:border-cyan-400"
                    placeholder="e.g. Operating Systems Memory Management Notes"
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
                      placeholder="e.g. Operating Systems"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-semibold text-slate-300 mb-1">Semester</label>
                    <select
                      value={semester}
                      onChange={(e) => setSemester(e.target.value)}
                      className="w-full bg-[#152238] border border-white/10 rounded-xl px-3 py-2 text-xs text-white focus:outline-none focus:border-cyan-400"
                    >
                      <option value="Semester 1">Semester 1</option>
                      <option value="Semester 2">Semester 2</option>
                      <option value="Semester 3">Semester 3</option>
                      <option value="Semester 4">Semester 4</option>
                      <option value="Semester 5">Semester 5</option>
                      <option value="Semester 6">Semester 6</option>
                    </select>
                  </div>
                </div>

                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <label className="block text-xs font-semibold text-slate-300 mb-1">Resource Type</label>
                    <select
                      value={resourceType}
                      onChange={(e) => setResourceType(e.target.value as any)}
                      className="w-full bg-[#152238] border border-white/10 rounded-xl px-3 py-2 text-xs text-white focus:outline-none focus:border-cyan-400"
                    >
                      <option value="notes">Notes</option>
                      <option value="pyq">PYQ</option>
                      <option value="syllabus">Syllabus</option>
                      <option value="lab_manual">Lab Manual</option>
                    </select>
                  </div>
                  <div>
                    <label className="block text-xs font-semibold text-slate-300 mb-1">File Name</label>
                    <input
                      type="text"
                      value={fileName}
                      onChange={(e) => setFileName(e.target.value)}
                      placeholder="os-lecture-notes.pdf"
                      className="w-full bg-[#152238] border border-white/10 rounded-xl px-3 py-2 text-xs text-white focus:outline-none focus:border-cyan-400"
                    />
                  </div>
                </div>

                <div>
                  <label className="block text-xs font-semibold text-slate-300 mb-1">Description</label>
                  <textarea
                    rows={3}
                    value={description}
                    onChange={(e) => setDescription(e.target.value)}
                    placeholder="Briefly describe what chapters or concepts this covers..."
                    className="w-full bg-[#152238] border border-white/10 rounded-xl px-3 py-2 text-xs text-white focus:outline-none focus:border-cyan-400"
                  />
                </div>

                <div className="flex justify-end gap-3 pt-3 border-t border-white/10">
                  <button
                    type="button"
                    onClick={() => setShowUploadModal(false)}
                    className="px-4 py-2 rounded-xl text-xs font-semibold text-slate-300 hover:bg-white/5"
                  >
                    Cancel
                  </button>
                  <button
                    type="submit"
                    className="px-5 py-2 rounded-xl bg-gradient-to-r from-violet-600 to-cyan-500 text-white text-xs font-bold shadow-md hover:opacity-90"
                  >
                    Upload Document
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
