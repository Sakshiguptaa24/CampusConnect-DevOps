import React, { useEffect, useState } from 'react';
import api from '@/lib/api';
import { useAuth } from '@/contexts/AuthContext';
import type { Institution } from '@/types';
import {
  ShieldAlert,
  Building,
  Users,
  Calendar,
  Layers,
  Plus,
  CheckCircle,
  ExternalLink,
  Zap,
} from 'lucide-react';

export const SuperAdminPage: React.FC = () => {
  const { user, isSuperAdmin, switchInstitution } = useAuth();
  const [institutions, setInstitutions] = useState<Institution[]>([]);
  const [overview, setOverview] = useState<{
    total_institutions: number;
    total_users: number;
    total_events: number;
    total_registrations: number;
  } | null>(null);
  const [loading, setLoading] = useState(true);
  const [showOnboardModal, setShowOnboardModal] = useState(false);

  // Form State
  const [name, setName] = useState('');
  const [slug, setSlug] = useState('');
  const [domain, setDomain] = useState('');
  const [plan, setPlan] = useState<'free' | 'standard' | 'enterprise'>('standard');
  const [primaryColor, setPrimaryColor] = useState('#8B5CF6');

  const fetchData = async () => {
    try {
      setLoading(true);
      const [overRes, instRes] = await Promise.all([
        api.get('/super-admin/overview'),
        api.get<Institution[]>('/super-admin/institutions'),
      ]);
      setOverview(overRes.data);
      setInstitutions(instRes.data);
    } catch (err) {
      console.error('Failed to load Super Admin data:', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, []);

  const handleOnboard = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.post('/institutions', {
        name,
        slug,
        domain,
        plan,
        primary_color: primaryColor,
      });
      setShowOnboardModal(false);
      setName('');
      setSlug('');
      setDomain('');
      fetchData();
    } catch (err) {
      alert('Failed to onboard institution');
    }
  };

  const handleToggleStatus = async (instId: number, currentStatus: boolean) => {
    try {
      await api.patch(`/super-admin/institutions/${instId}/status`, {
        is_active: !currentStatus,
      });
      fetchData();
    } catch (err) {
      alert('Failed to toggle institution status');
    }
  };

  const handleChangePlan = async (instId: number, newPlan: string) => {
    try {
      await api.patch(`/super-admin/institutions/${instId}/plan`, {
        plan: newPlan,
      });
      fetchData();
    } catch (err) {
      alert('Failed to update plan');
    }
  };

  if (!isSuperAdmin) {
    return (
      <div className="min-h-screen bg-[#070B14] flex items-center justify-center p-4">
        <div className="text-center p-8 rounded-2xl bg-[#101A2C] border border-red-500/30 max-w-md">
          <ShieldAlert className="w-12 h-12 text-red-400 mx-auto mb-3" />
          <h2 className="text-xl font-bold text-white mb-2">Access Denied</h2>
          <p className="text-xs text-slate-400">
            You must be logged in as a Platform Super Administrator to access multi-tenant management.
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-[#070B14] text-slate-100 py-10 px-4 sm:px-6 lg:px-8">
      <div className="max-w-7xl mx-auto space-y-8">
        {/* Header */}
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-white/10 pb-6">
          <div>
            <div className="flex items-center gap-2 mb-2">
              <span className="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-red-500/20 text-red-400 border border-red-500/30">
                Platform Multi-Tenant Master Control
              </span>
              <span className="text-xs text-slate-400">Master Console</span>
            </div>
            <h1 className="text-3xl font-extrabold text-white tracking-tight flex items-center gap-3">
              <Building className="w-8 h-8 text-cyan-400" />
              SaaS Multi-Tenant Management
            </h1>
            <p className="text-sm text-slate-400 mt-1">
              Onboard universities, configure tenant branding, manage subscriptions, and audit cross-tenant activity.
            </p>
          </div>

          <button
            onClick={() => setShowOnboardModal(true)}
            className="flex items-center gap-2 px-4 py-2.5 rounded-xl bg-gradient-to-r from-violet-600 to-cyan-500 text-white font-semibold text-sm shadow-lg shadow-violet-600/30 hover:opacity-95 transition-all"
          >
            <Plus className="w-4 h-4" />
            Onboard New Campus
          </button>
        </div>

        {/* Global Overview Metrics */}
        {overview && (
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            <div className="p-5 rounded-2xl bg-[#101A2C] border border-white/10">
              <span className="text-[11px] font-bold text-slate-400 uppercase tracking-wider">
                Total Universities
              </span>
              <p className="text-3xl font-black text-cyan-400 mt-1">{overview.total_institutions}</p>
            </div>
            <div className="p-5 rounded-2xl bg-[#101A2C] border border-white/10">
              <span className="text-[11px] font-bold text-slate-400 uppercase tracking-wider">
                Total Campus Users
              </span>
              <p className="text-3xl font-black text-violet-400 mt-1">{overview.total_users}</p>
            </div>
            <div className="p-5 rounded-2xl bg-[#101A2C] border border-white/10">
              <span className="text-[11px] font-bold text-slate-400 uppercase tracking-wider">
                Total Campus Events
              </span>
              <p className="text-3xl font-black text-emerald-400 mt-1">{overview.total_events}</p>
            </div>
            <div className="p-5 rounded-2xl bg-[#101A2C] border border-white/10">
              <span className="text-[11px] font-bold text-slate-400 uppercase tracking-wider">
                Total Registrations
              </span>
              <p className="text-3xl font-black text-amber-400 mt-1">{overview.total_registrations}</p>
            </div>
          </div>
        )}

        {/* Institutions Table */}
        <div className="bg-[#101A2C] border border-white/10 rounded-2xl overflow-hidden shadow-xl">
          <div className="p-5 border-b border-white/10 flex items-center justify-between">
            <h2 className="text-base font-bold text-white">Registered Institutions & Campus Tenants</h2>
            <span className="text-xs text-slate-400 font-mono">Count: {institutions.length}</span>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-[#152238] text-slate-300 uppercase font-semibold text-[11px] tracking-wider border-b border-white/10">
                <tr>
                  <th className="px-5 py-3.5">Institution</th>
                  <th className="px-5 py-3.5">Slug</th>
                  <th className="px-5 py-3.5">Domain</th>
                  <th className="px-5 py-3.5">SaaS Plan</th>
                  <th className="px-5 py-3.5">Status</th>
                  <th className="px-5 py-3.5 text-right">Switch / Inspect</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-white/5 text-slate-200">
                {institutions.map((inst) => (
                  <tr key={inst.id} className="hover:bg-white/[0.02] transition-colors">
                    <td className="px-5 py-3.5">
                      <div className="flex items-center gap-3">
                        <div
                          className="w-3.5 h-3.5 rounded-full shrink-0 shadow-sm"
                          style={{ backgroundColor: inst.primary_color || '#8B5CF6' }}
                        />
                        <span className="font-bold text-white text-sm">{inst.name}</span>
                      </div>
                    </td>
                    <td className="px-5 py-3.5 font-mono text-cyan-300">@{inst.slug}</td>
                    <td className="px-5 py-3.5 text-slate-400">{inst.domain || 'N/A'}</td>
                    <td className="px-5 py-3.5">
                      <select
                        value={inst.plan}
                        onChange={(e) => handleChangePlan(inst.id, e.target.value)}
                        className="bg-[#152238] border border-white/10 rounded-lg px-2.5 py-1 text-[11px] font-semibold uppercase text-cyan-300 focus:outline-none"
                      >
                        <option value="free">Free</option>
                        <option value="standard">Standard</option>
                        <option value="enterprise">Enterprise</option>
                      </select>
                    </td>
                    <td className="px-5 py-3.5">
                      <button
                        onClick={() => handleToggleStatus(inst.id, inst.is_active)}
                        className={`px-2.5 py-0.5 rounded text-[10px] font-bold uppercase transition-all ${
                          inst.is_active
                            ? 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/30'
                            : 'bg-red-500/20 text-red-400 border border-red-500/30'
                        }`}
                      >
                        {inst.is_active ? 'Active' : 'Disabled'}
                      </button>
                    </td>
                    <td className="px-5 py-3.5 text-right">
                      <button
                        onClick={() => switchInstitution(inst.id)}
                        className="flex items-center gap-1 ml-auto px-3 py-1 rounded-lg bg-violet-600/30 text-cyan-300 border border-cyan-400/30 hover:bg-violet-600/50 text-xs font-semibold transition-all"
                      >
                        <Zap className="w-3 h-3 text-cyan-400" />
                        Enter Tenant
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        {/* Onboard Modal */}
        {showOnboardModal && (
          <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/75 backdrop-blur-sm">
            <div className="bg-[#101A2C] border border-white/15 w-full max-w-lg rounded-2xl p-6 shadow-2xl">
              <h2 className="text-xl font-bold text-white mb-4">Onboard University Tenant</h2>
              <form onSubmit={handleOnboard} className="space-y-4">
                <div>
                  <label className="block text-xs font-semibold text-slate-300 mb-1">
                    University / College Name
                  </label>
                  <input
                    type="text"
                    required
                    value={name}
                    onChange={(e) => setName(e.target.value)}
                    className="w-full bg-[#152238] border border-white/10 rounded-xl px-3 py-2 text-sm text-white focus:outline-none focus:border-cyan-400"
                    placeholder="e.g. Stanford University"
                  />
                </div>

                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <label className="block text-xs font-semibold text-slate-300 mb-1">Tenant Slug (Subdomain)</label>
                    <input
                      type="text"
                      required
                      value={slug}
                      onChange={(e) => setSlug(e.target.value.toLowerCase().replace(/\s+/g, '-'))}
                      className="w-full bg-[#152238] border border-white/10 rounded-xl px-3 py-2 text-xs text-white focus:outline-none focus:border-cyan-400"
                      placeholder="stanford"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-semibold text-slate-300 mb-1">Domain</label>
                    <input
                      type="text"
                      value={domain}
                      onChange={(e) => setDomain(e.target.value)}
                      className="w-full bg-[#152238] border border-white/10 rounded-xl px-3 py-2 text-xs text-white focus:outline-none focus:border-cyan-400"
                      placeholder="stanford.edu"
                    />
                  </div>
                </div>

                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <label className="block text-xs font-semibold text-slate-300 mb-1">SaaS Tier</label>
                    <select
                      value={plan}
                      onChange={(e) => setPlan(e.target.value as any)}
                      className="w-full bg-[#152238] border border-white/10 rounded-xl px-3 py-2 text-xs text-white focus:outline-none focus:border-cyan-400"
                    >
                      <option value="free">Free Tier</option>
                      <option value="standard">Standard Tier</option>
                      <option value="enterprise">Enterprise Tier</option>
                    </select>
                  </div>
                  <div>
                    <label className="block text-xs font-semibold text-slate-300 mb-1">Brand Theme Color</label>
                    <input
                      type="color"
                      value={primaryColor}
                      onChange={(e) => setPrimaryColor(e.target.value)}
                      className="w-full h-9 bg-[#152238] border border-white/10 rounded-xl px-2 py-1 cursor-pointer"
                    />
                  </div>
                </div>

                <div className="flex justify-end gap-3 pt-3 border-t border-white/10">
                  <button
                    type="button"
                    onClick={() => setShowOnboardModal(false)}
                    className="px-4 py-2 rounded-xl text-xs font-semibold text-slate-300 hover:bg-white/5"
                  >
                    Cancel
                  </button>
                  <button
                    type="submit"
                    className="px-5 py-2 rounded-xl bg-gradient-to-r from-violet-600 to-cyan-500 text-white text-xs font-bold shadow-md hover:opacity-90"
                  >
                    Provision Tenant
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
