import React, { useState } from 'react';
import { Link, useNavigate, useLocation } from 'react-router-dom';
import { useAuth } from '@/contexts/AuthContext';
import {
  Sparkles,
  Mail,
  Lock,
  ArrowRight,
  Eye,
  EyeOff,
  AlertCircle,
  Shield,
  User,
  Zap,
  CheckCircle2,
  Cpu,
} from 'lucide-react';
import { NeuralNetworkBackground } from '@/components/shared/NeuralNetworkBackground';

export const LoginPage: React.FC = () => {
  const { login } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();

  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const from = (location.state as any)?.from?.pathname || '/events';

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!email || !password) {
      setError('Please fill in both university email and password.');
      return;
    }

    setIsLoading(true);
    setError(null);
    try {
      await login(email, password);
      navigate(from, { replace: true });
    } catch (err: any) {
      setError(
        err.response?.data?.detail ||
        'Invalid credentials. Please verify your email and password.'
      );
    } finally {
      setIsLoading(false);
    }
  };

  const isPublicDemo = import.meta.env.VITE_PUBLIC_DEMO_MODE === 'true';

  const handleDemoFill = (role: 'admin' | 'student' | 'metro_student') => {
    if (import.meta.env.VITE_PUBLIC_DEMO_MODE !== 'true' && role === 'admin') {
      setEmail('admin@campusconnect.com');
      setPassword('Admin@123');
    } else if (role === 'metro_student') {
      setEmail('student@metro.edu');
      setPassword('MetroStudent@123');
    } else {
      setEmail('student@campusconnect.com');
      setPassword('Student@123');
    }
    setError(null);
  };

  return (
    <div className="min-h-screen grid grid-cols-1 lg:grid-cols-12 bg-dark-bg text-dark-text relative overflow-hidden">
      {/* =========================================================================
          LEFT PANE: Abstract Futuristic AI Artwork
          ========================================================================= */}
      <div className="hidden lg:flex lg:col-span-6 xl:col-span-7 relative flex-col justify-between p-12 overflow-hidden bg-dark-bgSecondary border-r border-white/10">
        <NeuralNetworkBackground nodeCount={40} interactive={true} />

        {/* Ambient atmospheric glows */}
        <div className="absolute top-1/4 left-1/4 w-[28rem] h-[28rem] bg-futuristic-violet/20 rounded-full blur-3xl pointer-events-none animate-pulseGlow" />
        <div className="absolute bottom-1/4 right-1/4 w-[24rem] h-[24rem] bg-futuristic-cyan/15 rounded-full blur-3xl pointer-events-none" />

        {/* Brand Header */}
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

        {/* Hero Technology Showcase */}
        <div className="relative z-10 max-w-lg space-y-6">
          <div className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full holographic-pill text-xs font-semibold text-futuristic-cyan">
            <Cpu className="w-3.5 h-3.5 text-futuristic-violet" />
            <span>AI-Powered Event Discovery Infrastructure</span>
          </div>

          <h2 className="text-4xl xl:text-5xl font-extrabold text-white tracking-tight leading-tight">
            Next-Gen Access for <br />
            <span className="ai-gradient-text">Smart Campus Life.</span>
          </h2>

          <p className="text-sm xl:text-base text-dark-muted leading-relaxed">
            Instant digital fast-pass registrations, autonomous queue management, optical QR check-in, and real-time university event analytics.
          </p>

          <div className="grid grid-cols-2 gap-3 pt-2">
            <div className="p-3.5 rounded-2xl bg-dark-card/80 border border-white/10 backdrop-blur-md">
              <p className="text-xs font-bold text-white flex items-center gap-1.5 mb-1">
                <CheckCircle2 className="w-3.5 h-3.5 text-status-success" />
                Zero Waitlists
              </p>
              <p className="text-[11px] text-dark-muted">Instant seat confirmations & dynamic waitlists</p>
            </div>
            <div className="p-3.5 rounded-2xl bg-dark-card/80 border border-white/10 backdrop-blur-md">
              <p className="text-xs font-bold text-white flex items-center gap-1.5 mb-1">
                <Zap className="w-3.5 h-3.5 text-futuristic-cyan" />
                High Speed Check-in
              </p>
              <p className="text-[11px] text-dark-muted">&lt; 1s optical QR ticket verification</p>
            </div>
          </div>
        </div>

        {/* Footer info */}
        <div className="relative z-10 text-xs text-dark-muted">
          <span>&copy; {new Date().getFullYear()} CampusConnect Engineering. University Technology Hub.</span>
        </div>
      </div>

      {/* =========================================================================
          RIGHT PANE: Glassmorphic Auth Panel
          ========================================================================= */}
      <div className="lg:col-span-6 xl:col-span-5 flex items-center justify-center p-6 sm:p-10 lg:p-12 relative z-10">
        <div className="w-full max-w-md space-y-8">
          {/* Mobile branding */}
          <div className="lg:hidden text-center mb-6">
            <Link to="/" className="inline-flex items-center gap-2 mb-2">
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
              Sign In to Your Hub
            </h1>
            <p className="text-xs sm:text-sm text-dark-muted mt-1.5">
              Enter your credentials or choose a 1-click test account
            </p>
          </div>

          {/* Error Message */}
          {error && (
            <div className="p-4 rounded-xl bg-status-danger/15 border border-status-danger/30 flex items-start gap-3 text-status-danger text-xs animate-fadeIn">
              <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" />
              <span>{error}</span>
            </div>
          )}

          {/* Form */}
          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label className="block text-xs font-semibold text-dark-muted uppercase tracking-wider mb-1.5">
                University Email
              </label>
              <div className="relative">
                <Mail className="absolute left-3.5 top-1/2 -translate-y-1/2 w-4 h-4 text-dark-muted" />
                <input
                  type="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="name@campusconnect.com"
                  className="w-full pl-10 pr-4 py-3 bg-dark-card border border-white/10 rounded-xl text-sm text-white placeholder-dark-muted/60 focus:outline-none focus:border-futuristic-cyan/50 focus:ring-1 focus:ring-futuristic-cyan/40"
                  required
                />
              </div>
            </div>

            <div>
              <label className="block text-xs font-semibold text-dark-muted uppercase tracking-wider mb-1.5">
                Password
              </label>
              <div className="relative">
                <Lock className="absolute left-3.5 top-1/2 -translate-y-1/2 w-4 h-4 text-dark-muted" />
                <input
                  type={showPassword ? 'text' : 'password'}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="••••••••"
                  className="w-full pl-10 pr-11 py-3 bg-dark-card border border-white/10 rounded-xl text-sm text-white placeholder-dark-muted/60 focus:outline-none focus:border-futuristic-cyan/50 focus:ring-1 focus:ring-futuristic-cyan/40"
                  required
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

            <button
              type="submit"
              disabled={isLoading}
              className="w-full py-3 px-4 rounded-xl bg-gradient-to-r from-futuristic-violet via-futuristic-blue to-futuristic-cyan text-white text-sm font-bold shadow-glow-violet hover:shadow-glow-cyan hover:brightness-110 transition disabled:opacity-50 flex items-center justify-center gap-2"
            >
              <span>{isLoading ? 'Authenticating...' : 'Sign In'}</span>
              <ArrowRight className="w-4 h-4" />
            </button>
          </form>

          {/* 1-Click Demo Logins */}
          <div className="pt-4 border-t border-white/10">
            <p className="text-xs font-semibold text-dark-muted uppercase tracking-wider mb-2.5 text-center">
              Quick 1-Click Demo Accounts
            </p>
            {isPublicDemo ? (
              <>
                <div className="grid grid-cols-2 gap-2.5">
                  <button
                    type="button"
                    onClick={() => handleDemoFill('student')}
                    className="py-2.5 px-3 rounded-xl bg-dark-surface/80 hover:bg-dark-hover border border-white/10 hover:border-futuristic-cyan/40 text-xs font-semibold text-white flex items-center justify-center gap-2 transition"
                  >
                    <User className="w-3.5 h-3.5 text-futuristic-cyan" />
                    <span>Apex Student</span>
                  </button>
                  <button
                    type="button"
                    onClick={() => handleDemoFill('metro_student')}
                    className="py-2.5 px-3 rounded-xl bg-dark-surface/80 hover:bg-dark-hover border border-white/10 hover:border-futuristic-violet/40 text-xs font-semibold text-white flex items-center justify-center gap-2 transition"
                  >
                    <User className="w-3.5 h-3.5 text-futuristic-violet" />
                    <span>Metro Student</span>
                  </button>
                </div>
                <p className="text-[11px] text-dark-muted text-center mt-2">
                  Public sandbox uses tenant-scoped student credentials only; admin accounts are restricted.
                </p>
              </>
            ) : (
              <div className="grid grid-cols-2 gap-2.5">
                <button
                  type="button"
                  onClick={() => handleDemoFill('student')}
                  className="py-2.5 px-3 rounded-xl bg-dark-surface/80 hover:bg-dark-hover border border-white/10 hover:border-futuristic-cyan/40 text-xs font-semibold text-white flex items-center justify-center gap-2 transition"
                >
                  <User className="w-3.5 h-3.5 text-futuristic-cyan" />
                  <span>Demo Student</span>
                </button>
                <button
                  type="button"
                  onClick={() => handleDemoFill('admin')}
                  className="py-2.5 px-3 rounded-xl bg-dark-surface/80 hover:bg-dark-hover border border-white/10 hover:border-status-danger/40 text-xs font-semibold text-white flex items-center justify-center gap-2 transition"
                >
                  <Shield className="w-3.5 h-3.5 text-status-danger" />
                  <span>Demo Admin</span>
                </button>
              </div>
            )}
          </div>

          <div className="text-center pt-2">
            <p className="text-xs text-dark-muted">
              Don't have an account?{' '}
              <Link to="/register" className="text-futuristic-cyan font-semibold hover:underline">
                Create Account
              </Link>
            </p>
          </div>
        </div>
      </div>
    </div>
  );
};
