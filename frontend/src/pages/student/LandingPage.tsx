import React, { useEffect, useState, useMemo } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import api from '@/lib/api';
import type { Event } from '@/types';
import {
  Sparkles,
  ArrowRight,
  Compass,
  Search,
  Layers,
  Cpu,
  QrCode,
  Zap,
  TrendingUp,
} from 'lucide-react';
import { NeuralNetworkBackground } from '@/components/shared/NeuralNetworkBackground';
import { AIDiscovery } from '@/components/shared/AIDiscovery';
import { FeaturedSpotlight } from '@/components/shared/FeaturedSpotlight';
import { EventCard } from '@/components/shared/EventCard';
import { CategoryFilters, DEFAULT_CAMPUS_CATEGORIES } from '@/components/shared/CategoryFilters';

export const LandingPage: React.FC = () => {
  const navigate = useNavigate();
  const [allEvents, setAllEvents] = useState<Event[]>([]);
  const [spotlightEvent, setSpotlightEvent] = useState<Event | null>(null);
  const [selectedCategory, setSelectedCategory] = useState<string>('');
  const [searchQuery, setSearchQuery] = useState<string>('');
  const [stats, setStats] = useState({
    upcomingCount: 0,
    availableSeats: 0,
    registrationsCount: 0,
  });

  useEffect(() => {
    // 1. Fetch live events for showcase and live statistics
    api
      .get('/events?page=1&page_size=30')
      .then((res) => {
        const items: Event[] =
          res.data.events || res.data.items || (Array.isArray(res.data) ? res.data : []);
        if (items.length > 0) {
          setAllEvents(items);

          // Find preferred flagship spotlight event (AI Summit or Hackathon) or default to first
          const flagship =
            items.find((e) => e.title.toLowerCase().includes('ai & cloud')) ||
            items.find((e) => e.title.toLowerCase().includes('hackathon')) ||
            items[0];
          setSpotlightEvent(flagship);

          // Calculate actual backend data statistics
          const totalSeatsAvailable = items.reduce(
            (acc, ev) => acc + Math.max(0, ev.capacity - ev.registered_count),
            0
          );
          const totalRegs = items.reduce((acc, ev) => acc + ev.registered_count, 0);

          setStats({
            upcomingCount: items.length,
            availableSeats: totalSeatsAvailable,
            registrationsCount: totalRegs,
          });
        }
      })
      .catch(() => {});

    // 2. Fetch telemetry for high-accuracy dashboard metrics
    api
      .get('/analytics/dashboard')
      .then((res) => {
        if (res.data) {
          setStats((prev) => ({
            ...prev,
            registrationsCount: res.data.total_registrations || prev.registrationsCount,
            upcomingCount: res.data.active_events || res.data.total_events || prev.upcomingCount,
          }));
        }
      })
      .catch(() => {});
  }, []);

  // Filtered events based on search & category
  const filteredEvents = useMemo(() => {
    return allEvents.filter((event) => {
      const matchesCategory =
        !selectedCategory || event.category.toLowerCase() === selectedCategory.toLowerCase();
      const matchesSearch =
        !searchQuery ||
        event.title.toLowerCase().includes(searchQuery.toLowerCase()) ||
        event.description?.toLowerCase().includes(searchQuery.toLowerCase()) ||
        event.location?.toLowerCase().includes(searchQuery.toLowerCase());
      return matchesCategory && matchesSearch;
    });
  }, [allEvents, selectedCategory, searchQuery]);

  const handleHeroSearch = (e: React.FormEvent) => {
    e.preventDefault();
    if (searchQuery.trim()) {
      navigate(`/events?search=${encodeURIComponent(searchQuery.trim())}`);
    } else {
      navigate('/events');
    }
  };

  return (
    <div className="space-y-24 pb-24 overflow-hidden">
      {/* =========================================================================
          1. CINEMATIC HERO SECTION
          ========================================================================= */}
      <section className="relative pt-24 pb-20 sm:pt-32 sm:pb-28 overflow-hidden min-h-[85vh] flex items-center justify-center">
        {/* Dynamic Neural Network Canvas Background */}
        <NeuralNetworkBackground nodeCount={55} interactive={true} />

        {/* Ambient atmospheric radial light beams */}
        <div className="absolute top-1/3 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[800px] h-[450px] bg-gradient-radial from-futuristic-violet/20 via-futuristic-cyan/10 to-transparent blur-3xl pointer-events-none rounded-full" />

        <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 text-center relative z-10">
          {/* Top Holographic Pill */}
          <div className="inline-flex items-center gap-2 px-4 py-1.5 rounded-full holographic-pill text-xs font-semibold text-futuristic-cyan mb-8 shadow-glow-cyan/20 animate-fadeIn backdrop-blur-md">
            <Sparkles className="w-3.5 h-3.5 text-futuristic-cyan animate-pulse" />
            <span className="tracking-wide">AI-Native Campus Intelligence Platform</span>
          </div>

          {/* Master Headline */}
          <h1 className="text-4xl sm:text-6xl lg:text-7xl xl:text-8xl font-black text-white tracking-tight max-w-5xl mx-auto leading-[1.05]">
            Your Campus.{' '}
            <span className="ai-gradient-text block sm:inline">
              Connected to the Future.
            </span>
          </h1>

          {/* Master Description */}
          <p className="mt-7 text-base sm:text-xl text-dark-muted max-w-3xl mx-auto font-normal leading-relaxed">
            Discover experiences, connect with communities, and unlock what is happening across your campus.
          </p>

          {/* Hero CTAs */}
          <div className="mt-10 flex flex-col sm:flex-row items-center justify-center gap-4">
            <Link
              to="/events"
              className="w-full sm:w-auto inline-flex items-center justify-center gap-2.5 px-8 py-4 rounded-2xl bg-gradient-to-r from-futuristic-violet via-futuristic-blue to-futuristic-cyan text-white text-sm sm:text-base font-bold shadow-glow-violet hover:shadow-glow-cyan hover:scale-[1.02] transition-all duration-300"
            >
              <Compass className="w-5 h-5 text-futuristic-cyan" />
              <span>Discover Events</span>
              <ArrowRight className="w-4 h-4 ml-1" />
            </Link>

            <a
              href="#ai-discovery"
              className="w-full sm:w-auto inline-flex items-center justify-center gap-2 px-7 py-4 rounded-2xl bg-dark-card/90 hover:bg-dark-surface border border-white/10 hover:border-futuristic-cyan/40 text-white text-sm sm:text-base font-semibold backdrop-blur-md transition-all duration-200"
            >
              <Sparkles className="w-4 h-4 text-futuristic-violet" />
              <span>Explore Campus Intelligence</span>
            </a>
          </div>

          {/* Hero Search Bar */}
          <div className="mt-12 max-w-2xl mx-auto">
            <form onSubmit={handleHeroSearch} className="relative group">
              <div className="absolute -inset-0.5 bg-gradient-to-r from-futuristic-violet/40 to-futuristic-cyan/40 rounded-2xl blur opacity-30 group-hover:opacity-70 transition duration-300" />
              <div className="relative flex items-center bg-dark-card/90 border border-white/10 rounded-2xl pl-4 pr-2 py-2 shadow-card backdrop-blur-xl">
                <Search className="w-4 h-4 text-dark-muted mr-3 shrink-0" />
                <input
                  type="text"
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  placeholder="Search events, workshops, hackathons, or venues..."
                  className="w-full bg-transparent text-white placeholder-dark-muted focus:outline-none text-xs sm:text-sm font-normal"
                />
                <button
                  type="submit"
                  className="px-5 py-2.5 rounded-xl bg-gradient-to-r from-futuristic-violet to-futuristic-cyan text-white font-bold text-xs shadow-glow-violet/30 hover:brightness-110 transition shrink-0"
                >
                  Search
                </button>
              </div>
            </form>
          </div>

          {/* Live Backend Statistics */}
          <div className="mt-16 pt-10 border-t border-white/10 max-w-4xl mx-auto grid grid-cols-2 sm:grid-cols-4 gap-4 sm:gap-6 text-center">
            <div className="glass-card p-4 sm:p-5 rounded-2xl border border-white/10 shadow-card">
              <p className="text-2xl sm:text-3xl font-black text-white">
                {stats.upcomingCount > 0 ? stats.upcomingCount : 12}
              </p>
              <p className="text-[11px] font-semibold text-dark-muted mt-1 uppercase tracking-wider">
                Upcoming Events
              </p>
            </div>
            <div className="glass-card p-4 sm:p-5 rounded-2xl border border-white/10 shadow-card">
              <p className="text-2xl sm:text-3xl font-black text-status-success">
                {stats.availableSeats > 0 ? `${stats.availableSeats}+` : '500+'}
              </p>
              <p className="text-[11px] font-semibold text-dark-muted mt-1 uppercase tracking-wider">
                Seats Available
              </p>
            </div>
            <div className="glass-card p-4 sm:p-5 rounded-2xl border border-white/10 shadow-card">
              <p className="text-2xl sm:text-3xl font-black text-futuristic-cyan">
                {stats.registrationsCount > 0 ? stats.registrationsCount : '15'}
              </p>
              <p className="text-[11px] font-semibold text-dark-muted mt-1 uppercase tracking-wider">
                Total Registrations
              </p>
            </div>
            <div className="glass-card p-4 sm:p-5 rounded-2xl border border-white/10 shadow-card">
              <p className="text-2xl sm:text-3xl font-black text-futuristic-violet">
                &lt; 1s
              </p>
              <p className="text-[11px] font-semibold text-dark-muted mt-1 uppercase tracking-wider">
                QR Gate Validation
              </p>
            </div>
          </div>
        </div>
      </section>

      {/* =========================================================================
          2. AI DISCOVERY SECTION (Campus Intelligence)
          ========================================================================= */}
      <div id="ai-discovery">
        <AIDiscovery
          events={allEvents}
          onSelectEvent={(eventId) => navigate(`/events/${eventId}`)}
        />
      </div>

      {/* =========================================================================
          3. FLAGSHIP FEATURED SPOTLIGHT EVENT
          ========================================================================= */}
      {spotlightEvent && (
        <section className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <FeaturedSpotlight event={spotlightEvent} />
        </section>
      )}

      {/* =========================================================================
          4. EXPLORE ALL CAMPUS EVENTS & CATEGORIES
          ========================================================================= */}
      <section id="categories" className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex flex-col md:flex-row md:items-end justify-between mb-8 gap-4">
          <div>
            <div className="flex items-center gap-2 text-xs font-semibold text-futuristic-cyan uppercase tracking-wider mb-2">
              <Layers className="w-4 h-4 text-futuristic-violet" />
              <span>Campus Experience Catalog</span>
            </div>
            <h2 className="text-2xl sm:text-3xl lg:text-4xl font-extrabold text-white tracking-tight">
              Explore All <span className="ai-gradient-text">Happenings</span>
            </h2>
          </div>

          <Link
            to="/events"
            className="inline-flex items-center gap-2 text-sm font-semibold text-futuristic-cyan hover:underline"
          >
            <span>View Full Interactive Schedule</span>
            <ArrowRight className="w-4 h-4" />
          </Link>
        </div>

        {/* Category Pills */}
        <div className="mb-8">
          <CategoryFilters
            categories={DEFAULT_CAMPUS_CATEGORIES}
            activeCategory={selectedCategory}
            onSelectCategory={(cat) => setSelectedCategory(cat)}
          />
        </div>

        {/* Event Cards Grid */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {filteredEvents.slice(0, 6).map((event) => (
            <EventCard key={event.id} event={event} />
          ))}
        </div>

        {filteredEvents.length === 0 && (
          <div className="text-center py-16 glass-card rounded-2xl border border-white/10">
            <Sparkles className="w-10 h-10 text-futuristic-cyan mx-auto mb-3 opacity-60" />
            <h3 className="text-lg font-bold text-white mb-1">No matching events found</h3>
            <p className="text-xs text-dark-muted max-w-sm mx-auto mb-4">
              Try selecting another category or clear your search to explore all campus events.
            </p>
            <button
              onClick={() => {
                setSelectedCategory('');
                setSearchQuery('');
              }}
              className="px-4 py-2 rounded-xl bg-futuristic-violet/20 border border-futuristic-violet/40 text-futuristic-cyan text-xs font-semibold hover:bg-futuristic-violet/30 transition"
            >
              Reset Filters
            </button>
          </div>
        )}
      </section>

      {/* =========================================================================
          5. ABOUT / ARCHITECTURAL CAPABILITIES HIGHLIGHT
          ========================================================================= */}
      <section id="about" className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 pt-8">
        <div className="relative rounded-3xl p-8 sm:p-12 lg:p-16 bg-gradient-to-br from-dark-card/90 via-dark-card to-dark-surface/80 border border-white/10 overflow-hidden shadow-card">
          {/* Ambient Corner Glow */}
          <div className="absolute top-0 right-0 w-96 h-96 bg-futuristic-cyan/10 rounded-full blur-3xl pointer-events-none" />
          <div className="absolute bottom-0 left-0 w-96 h-96 bg-futuristic-violet/15 rounded-full blur-3xl pointer-events-none" />

          <div className="relative z-10 max-w-3xl">
            <div className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full holographic-pill text-xs font-bold text-futuristic-cyan mb-4">
              <Cpu className="w-3.5 h-3.5 text-futuristic-violet" />
              <span>Engineered for University Scale</span>
            </div>

            <h2 className="text-3xl sm:text-4xl font-extrabold text-white tracking-tight mb-4">
              Autonomous Intelligence. <br />
              <span className="ai-gradient-text">Zero Wait Time Infrastructure.</span>
            </h2>

            <p className="text-sm sm:text-base text-dark-muted mb-8 leading-relaxed">
              CampusConnect combines real-time high-throughput FastAPI endpoints, SQLite/PostgreSQL ACID transactional guarantees, cryptographic QR pass verification, and automated waitlist promotions into a single seamless campus hub.
            </p>

            <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 pt-2">
              <div className="p-4 rounded-2xl bg-dark-surface/60 border border-white/5">
                <div className="w-8 h-8 rounded-xl bg-futuristic-violet/20 border border-futuristic-violet/30 flex items-center justify-center text-futuristic-cyan mb-3">
                  <QrCode className="w-4 h-4" />
                </div>
                <h4 className="text-sm font-bold text-white mb-1">Encrypted QR Tickets</h4>
                <p className="text-xs text-dark-muted">
                  Sub-second optical scanner check-in with fraud and duplicate prevention.
                </p>
              </div>

              <div className="p-4 rounded-2xl bg-dark-surface/60 border border-white/5">
                <div className="w-8 h-8 rounded-xl bg-futuristic-cyan/20 border border-futuristic-cyan/30 flex items-center justify-center text-futuristic-cyan mb-3">
                  <Zap className="w-4 h-4" />
                </div>
                <h4 className="text-sm font-bold text-white mb-1">Autonomous Waitlists</h4>
                <p className="text-xs text-dark-muted">
                  Instant FIFO queue re-allocation when registered attendees cancel.
                </p>
              </div>

              <div className="p-4 rounded-2xl bg-dark-surface/60 border border-white/5">
                <div className="w-8 h-8 rounded-xl bg-futuristic-pink/20 border border-futuristic-pink/30 flex items-center justify-center text-futuristic-pink mb-3">
                  <TrendingUp className="w-4 h-4" />
                </div>
                <h4 className="text-sm font-bold text-white mb-1">Executive Analytics</h4>
                <p className="text-xs text-dark-muted">
                  Live capacity monitoring, registration velocity charts, and CSV rosters.
                </p>
              </div>
            </div>
          </div>
        </div>
      </section>
    </div>
  );
};
