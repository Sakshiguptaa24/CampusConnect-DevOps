import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useAuth } from '@/contexts/AuthContext';
import {
  Sparkles,
  Mail,
  Lock,
  User,
  Building,
  Phone,
  ArrowRight,
  AlertCircle,
  Eye,
  EyeOff,
  Check,
  Cpu,
  CheckCircle2,
  ShieldCheck,
} from 'lucide-react';
import { NeuralNetworkBackground } from '@/components/shared/NeuralNetworkBackground';

export const RegisterPage: React.FC = () => {
  const { register } = useAuth();
  const navigate = useNavigate();

  const [formData, setFormData] = useState({
    full_name: '',
    email: '',
    department: 'Computer Science',
    phone: '',
    password: '',
    confirm_password: '',
  });

  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(false);

  const departments = [
    'Computer Science',
    'Information Technology',
    'Electrical Engineering',
    'Mechanical Engineering',
    'Civil Engineering',
    'Business & Management',
    'Biotechnology',
    'Arts & Humanities',
  ];

  // Password strength calculator
  const calculatePasswordStrength = (pwd: string) => {
    let score = 0;
    if (pwd.length >= 6) score++;
    if (pwd.length >= 8) score++;
    if (/[A-Z]/.test(pwd)) score++;
    if (/[0-9]/.test(pwd)) score++;
    if (/[^A-Za-z0-9]/.test(pwd)) score++;
    return score;
  };

  const pwdScore = calculatePasswordStrength(formData.password);

  const getStrengthLabel = (score: number) => {
    if (score <= 1) return { label: 'Weak', color: 'bg-rose-500', text: 'text-rose-400' };
    if (score <= 3) return { label: 'Medium', color: 'bg-amber-500', text: 'text-amber-400' };
    return { label: 'Strong', color: 'bg-emerald-500', text: 'text-emerald-400' };
  };

  const strength = getStrengthLabel(pwdScore);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (formData.password !== formData.confirm_password) {
      setError('Passwords do not match.');
      return;
    }
    if (formData.password.length < 6) {
      setError('Password must be at least 6 characters.');
      return;
    }

    setIsLoading(true);
    setError(null);
    try {
      await register({
        full_name: formData.full_name,
        email: formData.email,
        password: formData.password,
        department: formData.department,
        phone: formData.phone || undefined,
      });
      navigate('/dashboard');
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Registration failed. Email may already be registered.');
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="min-h-screen grid grid-cols-1 lg:grid-cols-12 bg-dark-bg text-dark-text relative overflow-hidden">
      {/* =========================================================================
          LEFT PANE: Futuristic Visual Canvas
          ========================================================================= */}
      <div className="hidden lg:flex lg:col-span-5 xl:col-span-6 relative flex-col justify-between p-12 overflow-hidden bg-dark-bgSecondary border-r border-white/10">
        <NeuralNetworkBackground nodeCount={35} interactive={true} />

        <div className="absolute top-1/4 left-1/4 w-[26rem] h-[26rem] bg-futuristic-violet/20 rounded-full blur-3xl pointer-events-none" />
        <div className="absolute bottom-1/4 right-1/4 w-[22rem] h-[22rem] bg-futuristic-cyan/15 rounded-full blur-3xl pointer-events-none" />

        <div className="relative z-10">
          <Link to="/" className="inline-flex items-center gap-2.5 group">
            <div className="w-10 h-10 rounded-xl bg-gradient-to-tr from-futuristic-violet to-futuristic-cyan flex items-center justify-center text-white shadow-glow-violet/40">
              <Sparkles className="w-5 h-5 text-white" />
            </div>
            <span className="text-xl font-black tracking-tight text-white">
              Campus<span className="ai-gradient-text">Connect 2.0</span>
            </span>
          </Link>
        </div>

        <div className="relative z-10 max-w-md space-y-6">
          <div className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full holographic-pill text-xs font-semibold text-futuristic-cyan">
            <ShieldCheck className="w-3.5 h-3.5 text-futuristic-violet" />
            <span>Encrypted Student Credentials</span>
          </div>

          <h2 className="text-3xl xl:text-4xl font-extrabold text-white tracking-tight leading-tight">
            Join the Next Era of <br />
            <span className="ai-gradient-text">Campus Discovery.</span>
          </h2>

          <p className="text-xs xl:text-sm text-dark-muted leading-relaxed">
            Create your university account to claim guaranteed seats, unlock priority queues, view encrypted pass tokens, and track personal attendance history.
          </p>

          <div className="space-y-2.5 pt-2">
            <div className="flex items-center gap-3 text-xs text-white">
              <CheckCircle2 className="w-4 h-4 text-status-success shrink-0" />
              <span>Instant encrypted QR boarding pass for every registration</span>
            </div>
            <div className="flex items-center gap-3 text-xs text-white">
              <CheckCircle2 className="w-4 h-4 text-status-success shrink-0" />
              <span>Real-time autonomous waitlist queue promotion</span>
            </div>
            <div className="flex items-center gap-3 text-xs text-white">
              <CheckCircle2 className="w-4 h-4 text-status-success shrink-0" />
              <span>One-click pass downloads and calendar integrations</span>
            </div>
          </div>
        </div>

        <div className="relative z-10 text-xs text-dark-muted">
          <span>&copy; {new Date().getFullYear()} CampusConnect. Free University Hub.</span>
        </div>
      </div>

      {/* =========================================================================
          RIGHT PANE: Registration Form
          ========================================================================= */}
      <div className="lg:col-span-7 xl:col-span-6 flex items-center justify-center p-6 sm:p-10 lg:p-12 relative z-10 overflow-y-auto">
        <div className="w-full max-w-lg space-y-6 py-6">
          <div className="lg:hidden text-center mb-4">
            <Link to="/" className="inline-flex items-center gap-2">
              <div className="w-9 h-9 rounded-xl bg-gradient-to-tr from-futuristic-violet to-futuristic-cyan flex items-center justify-center text-white">
                <Sparkles className="w-5 h-5 text-white" />
              </div>
              <span className="text-xl font-black text-white">
                Campus<span className="ai-gradient-text">Connect</span>
              </span>
            </Link>
          </div>

          <div>
            <h1 className="text-2xl sm:text-3xl font-extrabold text-white tracking-tight">
              Create Student Account
            </h1>
            <p className="text-xs sm:text-sm text-dark-muted mt-1">
              Join collegiate events with instant digital QR pass ticketing
            </p>
          </div>

          {error && (
            <div className="p-4 rounded-xl bg-status-danger/15 border border-status-danger/30 flex items-start gap-3 text-status-danger text-xs animate-fadeIn">
              <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" />
              <span>{error}</span>
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label className="block text-xs font-semibold text-dark-muted uppercase tracking-wider mb-1.5">
                Full Name
              </label>
              <div className="relative">
                <User className="absolute left-3.5 top-1/2 -translate-y-1/2 w-4 h-4 text-dark-muted" />
                <input
                  type="text"
                  value={formData.full_name}
                  onChange={(e) => setFormData({ ...formData, full_name: e.target.value })}
                  placeholder="Jordan Lee"
                  required
                  className="w-full pl-10 pr-4 py-2.5 bg-dark-card border border-white/10 rounded-xl text-sm text-white placeholder-dark-muted/60 focus:outline-none focus:border-futuristic-cyan/50"
                />
              </div>
            </div>

            <div>
              <label className="block text-xs font-semibold text-dark-muted uppercase tracking-wider mb-1.5">
                University Email
              </label>
              <div className="relative">
                <Mail className="absolute left-3.5 top-1/2 -translate-y-1/2 w-4 h-4 text-dark-muted" />
                <input
                  type="email"
                  value={formData.email}
                  onChange={(e) => setFormData({ ...formData, email: e.target.value })}
                  placeholder="jordan.lee@campusconnect.com"
                  required
                  className="w-full pl-10 pr-4 py-2.5 bg-dark-card border border-white/10 rounded-xl text-sm text-white placeholder-dark-muted/60 focus:outline-none focus:border-futuristic-cyan/50"
                />
              </div>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label className="block text-xs font-semibold text-dark-muted uppercase tracking-wider mb-1.5">
                  Department
                </label>
                <div className="relative">
                  <Building className="absolute left-3.5 top-1/2 -translate-y-1/2 w-4 h-4 text-dark-muted pointer-events-none" />
                  <select
                    value={formData.department}
                    onChange={(e) => setFormData({ ...formData, department: e.target.value })}
                    className="w-full pl-10 pr-4 py-2.5 bg-dark-card border border-white/10 rounded-xl text-sm text-white focus:outline-none focus:border-futuristic-cyan/50 appearance-none"
                  >
                    {departments.map((dept) => (
                      <option key={dept} value={dept} className="bg-dark-card text-white">
                        {dept}
                      </option>
                    ))}
                  </select>
                </div>
              </div>

              <div>
                <label className="block text-xs font-semibold text-dark-muted uppercase tracking-wider mb-1.5">
                  Phone (Optional)
                </label>
                <div className="relative">
                  <Phone className="absolute left-3.5 top-1/2 -translate-y-1/2 w-4 h-4 text-dark-muted" />
                  <input
                    type="tel"
                    value={formData.phone}
                    onChange={(e) => setFormData({ ...formData, phone: e.target.value })}
                    placeholder="+1 555-0199"
                    className="w-full pl-10 pr-4 py-2.5 bg-dark-card border border-white/10 rounded-xl text-sm text-white placeholder-dark-muted/60 focus:outline-none focus:border-futuristic-cyan/50"
                  />
                </div>
              </div>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label className="block text-xs font-semibold text-dark-muted uppercase tracking-wider mb-1.5">
                  Password
                </label>
                <div className="relative">
                  <Lock className="absolute left-3.5 top-1/2 -translate-y-1/2 w-4 h-4 text-dark-muted" />
                  <input
                    type={showPassword ? 'text' : 'password'}
                    value={formData.password}
                    onChange={(e) => setFormData({ ...formData, password: e.target.value })}
                    placeholder="••••••••"
                    required
                    className="w-full pl-10 pr-10 py-2.5 bg-dark-card border border-white/10 rounded-xl text-sm text-white placeholder-dark-muted/60 focus:outline-none focus:border-futuristic-cyan/50"
                  />
                  <button
                    type="button"
                    onClick={() => setShowPassword(!showPassword)}
                    className="absolute right-3.5 top-1/2 -translate-y-1/2 text-dark-muted hover:text-white"
                  >
                    {showPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                  </button>
                </div>
              </div>

              <div>
                <label className="block text-xs font-semibold text-dark-muted uppercase tracking-wider mb-1.5">
                  Confirm Password
                </label>
                <div className="relative">
                  <Lock className="absolute left-3.5 top-1/2 -translate-y-1/2 w-4 h-4 text-dark-muted" />
                  <input
                    type={showPassword ? 'text' : 'password'}
                    value={formData.confirm_password}
                    onChange={(e) => setFormData({ ...formData, confirm_password: e.target.value })}
                    placeholder="••••••••"
                    required
                    className="w-full pl-10 pr-4 py-2.5 bg-dark-card border border-white/10 rounded-xl text-sm text-white placeholder-dark-muted/60 focus:outline-none focus:border-futuristic-cyan/50"
                  />
                </div>
              </div>
            </div>

            {/* Password Strength Indicator */}
            {formData.password && (
              <div className="space-y-1.5 pt-1">
                <div className="flex items-center justify-between text-[11px]">
                  <span className="text-dark-muted">Password Security</span>
                  <span className={`font-semibold ${strength.text}`}>{strength.label}</span>
                </div>
                <div className="h-1.5 w-full bg-dark-surface rounded-full overflow-hidden flex gap-1">
                  {[1, 2, 3, 4, 5].map((level) => (
                    <div
                      key={level}
                      className={`h-full flex-1 rounded-full transition-all duration-300 ${
                        pwdScore >= level ? strength.color : 'bg-white/5'
                      }`}
                    />
                  ))}
                </div>
              </div>
            )}

            <button
              type="submit"
              disabled={isLoading}
              className="w-full mt-4 py-3 px-4 rounded-xl bg-gradient-to-r from-futuristic-violet via-futuristic-blue to-futuristic-cyan text-white text-sm font-bold shadow-glow-violet hover:shadow-glow-cyan hover:brightness-110 transition disabled:opacity-50 flex items-center justify-center gap-2"
            >
              <span>{isLoading ? 'Creating Account...' : 'Complete Registration'}</span>
              <ArrowRight className="w-4 h-4" />
            </button>
          </form>

          <div className="text-center pt-2">
            <p className="text-xs text-dark-muted">
              Already have an account?{' '}
              <Link to="/login" className="text-futuristic-cyan font-semibold hover:underline">
                Sign In
              </Link>
            </p>
          </div>
        </div>
      </div>
    </div>
  );
};
