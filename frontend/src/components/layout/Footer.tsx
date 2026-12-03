import React from 'react';
import { Sparkles, Heart, Compass, Shield, Ticket, Github, Cpu } from 'lucide-react';
import { Link } from 'react-router-dom';

export const Footer: React.FC = () => {
  return (
    <footer className="bg-dark-bg text-dark-muted py-14 border-t border-white/10 relative overflow-hidden">
      {/* Decorative gradient glow at bottom */}
      <div className="absolute bottom-0 left-1/2 -translate-x-1/2 w-[600px] h-32 bg-futuristic-violet/5 blur-3xl rounded-full pointer-events-none" />

      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 relative z-10">
        <div className="grid grid-cols-1 md:grid-cols-4 gap-10 mb-10">
          {/* Brand & Description */}
          <div className="space-y-4 md:col-span-2">
            <Link to="/" className="inline-flex items-center gap-2.5 group">
              <div className="w-8 h-8 rounded-xl bg-gradient-to-tr from-futuristic-violet via-futuristic-blue to-futuristic-cyan flex items-center justify-center text-white shadow-glow-violet/30">
                <Sparkles className="w-4 h-4 text-white" />
              </div>
              <span className="text-lg font-black tracking-tight text-white group-hover:text-futuristic-cyan transition-colors">
                Campus<span className="ai-gradient-text">Connect 2.0</span>
              </span>
            </Link>
            <p className="text-xs text-dark-muted max-w-sm leading-relaxed">
              Autonomous university event discovery, intelligent matching, cryptographic QR pass generation, sub-second gate check-in, and real-time operations telemetry.
            </p>
            <div className="pt-2 flex items-center gap-3 text-xs text-dark-muted font-mono">
              <span className="inline-block w-2 h-2 rounded-full bg-status-success animate-pulse" />
              <span>Campus Intelligence Active • ₹0 Cost Infrastructure</span>
            </div>
          </div>

          {/* Quick Links */}
          <div>
            <h4 className="text-xs font-bold text-white uppercase tracking-widest mb-4">
              Navigation
            </h4>
            <ul className="space-y-2.5 text-xs">
              <li>
                <Link to="/events" className="hover:text-futuristic-cyan transition-colors">
                  Discover Events
                </Link>
              </li>
              <li>
                <Link to="/events?category=Technology" className="hover:text-futuristic-cyan transition-colors">
                  Tech & Hackathons
                </Link>
              </li>
              <li>
                <Link to="/events?category=Cultural" className="hover:text-futuristic-cyan transition-colors">
                  Cultural & Music
                </Link>
              </li>
              <li>
                <Link to="/my-registrations" className="hover:text-futuristic-cyan transition-colors">
                  My Tickets & Passes
                </Link>
              </li>
            </ul>
          </div>

          {/* Platform Info */}
          <div>
            <h4 className="text-xs font-bold text-white uppercase tracking-widest mb-4">
              Architecture
            </h4>
            <ul className="space-y-2.5 text-xs text-dark-muted">
              <li>React 18 + TypeScript + Vite</li>
              <li>FastAPI Async REST Engine</li>
              <li>Local Campus Intelligence</li>
              <li>Sub-Second QR Gate Verification</li>
              <li>
                <Link to="/admin" className="text-futuristic-cyan hover:underline inline-flex items-center gap-1">
                  <Shield className="w-3 h-3" />
                  Admin Console
                </Link>
              </li>
            </ul>
          </div>
        </div>

        <div className="pt-8 border-t border-white/10 flex flex-col sm:flex-row items-center justify-between gap-4 text-xs text-dark-muted">
          <p>© {new Date().getFullYear()} CampusConnect 2.0. Free open-source university software.</p>
          <p className="flex items-center gap-1.5">
            Designed for student innovators and future-ready campuses
          </p>
        </div>
      </div>
    </footer>
  );
};
