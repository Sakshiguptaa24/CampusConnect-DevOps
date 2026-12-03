import React, { useState } from 'react';
import { useAuth } from '@/contexts/AuthContext';
import api from '@/lib/api';
import { User, Mail, Building, Phone, Calendar, Shield, CheckCircle2, AlertCircle } from 'lucide-react';
import { formatDate } from '@/lib/utils';

export const ProfilePage: React.FC = () => {
  const { user, updateUser } = useAuth();

  const [formData, setFormData] = useState({
    full_name: user?.full_name || '',
    department: user?.department || '',
    phone: user?.phone || '',
  });

  const [isSaving, setIsSaving] = useState(false);
  const [successMsg, setSuccessMsg] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setIsSaving(true);
    setSuccessMsg(null);
    setErrorMsg(null);

    try {
      const res = await api.put('/auth/me', formData);
      updateUser(res.data);
      setSuccessMsg('Profile updated successfully!');
      setTimeout(() => setSuccessMsg(null), 4000);
    } catch (err: any) {
      setErrorMsg(err.response?.data?.detail || 'Failed to update profile.');
    } finally {
      setIsSaving(false);
    }
  };

  return (
    <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-10 space-y-8 animate-fadeIn">
      <div className="pb-6 border-b border-dark-border">
        <h1 className="text-3xl font-black text-dark-text tracking-tight">Student Profile</h1>
        <p className="text-xs sm:text-sm text-dark-muted mt-1">
          Manage your personal university profile details and contact preferences
        </p>
      </div>

      {successMsg && (
        <div className="p-4 rounded-2xl bg-emerald-950/60 border border-emerald-800/40 text-emerald-300 text-xs flex items-center gap-2 animate-fadeIn">
          <CheckCircle2 className="w-5 h-5 flex-shrink-0 text-emerald-400" />
          <span>{successMsg}</span>
        </div>
      )}

      {errorMsg && (
        <div className="p-4 rounded-2xl bg-rose-950/60 border border-rose-800/40 text-rose-300 text-xs flex items-center gap-2 animate-fadeIn">
          <AlertCircle className="w-5 h-5 flex-shrink-0 text-rose-400" />
          <span>{errorMsg}</span>
        </div>
      )}

      <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
        {/* Left Column: Avatar & Summary Card */}
        <div className="bg-dark-card rounded-3xl border border-dark-border p-6 shadow-card text-center flex flex-col items-center">
          <div className="w-24 h-24 rounded-3xl bg-gradient-to-tr from-primary-600 via-indigo-600 to-accent-sky text-white flex items-center justify-center font-black text-3xl shadow-glow-primary mb-4">
            {user?.full_name?.charAt(0).toUpperCase() || 'U'}
          </div>
          <h2 className="text-lg font-bold text-dark-text">{user?.full_name}</h2>
          <p className="text-xs text-dark-muted">{user?.email}</p>

          <div className="mt-4 inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-primary-950/80 border border-primary-700/50 text-primary-300 text-xs font-semibold">
            <Shield className="w-3.5 h-3.5" />
            <span>{user?.is_admin ? 'Administrator' : 'Verified Student'}</span>
          </div>

          <div className="w-full mt-6 pt-6 border-t border-dark-border text-left space-y-3 text-xs text-dark-muted">
            <div className="flex items-center gap-2">
              <Building className="w-4 h-4 text-primary-400" />
              <span>{user?.department || 'General Studies'}</span>
            </div>
            <div className="flex items-center gap-2">
              <Calendar className="w-4 h-4 text-primary-400" />
              <span>Member since {user?.created_at ? formatDate(user.created_at) : '2026'}</span>
            </div>
          </div>
        </div>

        {/* Right 2 Columns: Edit Form */}
        <div className="md:col-span-2 bg-dark-card rounded-3xl border border-dark-border p-8 shadow-card">
          <h3 className="text-base font-bold text-dark-text mb-6">Edit Profile Details</h3>

          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label className="block text-[11px] font-bold text-dark-muted uppercase tracking-wider mb-1.5">
                Full Name
              </label>
              <div className="relative">
                <User className="absolute left-3.5 top-1/2 -translate-y-1/2 w-4 h-4 text-dark-muted" />
                <input
                  type="text"
                  value={formData.full_name}
                  onChange={(e) => setFormData({ ...formData, full_name: e.target.value })}
                  className="w-full pl-10 pr-4 py-2.5 bg-dark-surface border border-dark-border rounded-xl text-xs text-dark-text focus:outline-none focus:ring-2 focus:ring-primary-500/30 focus:border-primary-500/60"
                />
              </div>
            </div>

            <div>
              <label className="block text-[11px] font-bold text-dark-muted uppercase tracking-wider mb-1.5">
                University Email (Read-Only)
              </label>
              <div className="relative">
                <Mail className="absolute left-3.5 top-1/2 -translate-y-1/2 w-4 h-4 text-dark-muted" />
                <input
                  type="email"
                  value={user?.email || ''}
                  disabled
                  className="w-full pl-10 pr-4 py-2.5 bg-dark-surface/40 border border-dark-border rounded-xl text-xs text-dark-muted cursor-not-allowed"
                />
              </div>
            </div>

            <div>
              <label className="block text-[11px] font-bold text-dark-muted uppercase tracking-wider mb-1.5">
                Department
              </label>
              <div className="relative">
                <Building className="absolute left-3.5 top-1/2 -translate-y-1/2 w-4 h-4 text-dark-muted" />
                <input
                  type="text"
                  value={formData.department}
                  onChange={(e) => setFormData({ ...formData, department: e.target.value })}
                  placeholder="Computer Science & Engineering"
                  className="w-full pl-10 pr-4 py-2.5 bg-dark-surface border border-dark-border rounded-xl text-xs text-dark-text focus:outline-none focus:ring-2 focus:ring-primary-500/30 focus:border-primary-500/60"
                />
              </div>
            </div>

            <div>
              <label className="block text-[11px] font-bold text-dark-muted uppercase tracking-wider mb-1.5">
                Phone Number
              </label>
              <div className="relative">
                <Phone className="absolute left-3.5 top-1/2 -translate-y-1/2 w-4 h-4 text-dark-muted" />
                <input
                  type="tel"
                  value={formData.phone}
                  onChange={(e) => setFormData({ ...formData, phone: e.target.value })}
                  placeholder="+1 555-0100"
                  className="w-full pl-10 pr-4 py-2.5 bg-dark-surface border border-dark-border rounded-xl text-xs text-dark-text focus:outline-none focus:ring-2 focus:ring-primary-500/30 focus:border-primary-500/60"
                />
              </div>
            </div>

            <div className="pt-4">
              <button
                type="submit"
                disabled={isSaving}
                className="px-6 py-2.5 bg-primary-600 hover:bg-primary-500 text-white font-bold text-xs rounded-xl shadow-glow-primary transition-all disabled:opacity-50 active:scale-95"
              >
                {isSaving ? 'Saving Changes...' : 'Save Profile Changes'}
              </button>
            </div>
          </form>
        </div>
      </div>
    </div>
  );
};
