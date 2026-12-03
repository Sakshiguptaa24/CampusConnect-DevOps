import React, { useState, useMemo } from 'react';
import { Sparkles, Search, ArrowRight, Zap, Filter, CheckCircle2 } from 'lucide-react';
import { Event } from '../../types';
import { EventCard } from './EventCard';

interface AIDiscoveryProps {
  events: Event[];
  onSelectEvent?: (eventId: number) => void;
}

const EXAMPLE_PROMPTS = [
  { label: 'Find upcoming AI & Tech events', query: 'ai technology cloud', category: 'Technology' },
  { label: 'Show events with available seats', query: 'available seats open', hasSeats: true },
  { label: 'Find hackathons & coding competitions', query: 'hackathon coding future', category: 'Hackathons' },
  { label: 'Discover creative & cultural events', query: 'cultural music design acoustic fest', category: 'Cultural' },
  { label: 'Sports & outdoor tournaments', query: 'football championship sports match', category: 'Sports' },
];

export const AIDiscovery: React.FC<AIDiscoveryProps> = ({ events, onSelectEvent }) => {
  const [activePrompt, setActivePrompt] = useState<string>('');
  const [customQuery, setCustomQuery] = useState<string>('');
  const [reasoning, setReasoning] = useState<string | null>(null);

  const matchedEvents = useMemo(() => {
    const rawQuery = (customQuery || activePrompt).trim().toLowerCase();
    if (!rawQuery) {
      // Default: show top 3 recommended events
      return events.slice(0, 3);
    }

    const keywords = rawQuery.split(/\s+/).filter(Boolean);

    // Rule-based heuristic scoring
    const scored = events.map((event) => {
      let score = 0;
      const titleLower = event.title.toLowerCase();
      const descLower = (event.description || '').toLowerCase();
      const catLower = event.category.toLowerCase();
      const venueLower = (event.location || '').toLowerCase();

      // Check category match
      keywords.forEach((kw) => {
        if (catLower.includes(kw)) score += 5;
        if (titleLower.includes(kw)) score += 4;
        if (descLower.includes(kw)) score += 2;
        if (venueLower.includes(kw)) score += 1;
      });

      // Special semantic rule: "available" or "seats"
      if (rawQuery.includes('seat') || rawQuery.includes('available') || rawQuery.includes('open')) {
        const available = event.capacity - event.registered_count;
        if (available > 0) score += 4;
      }

      // Special semantic rule: "hackathon" or "coding"
      if (rawQuery.includes('hack') || rawQuery.includes('code') || rawQuery.includes('tech')) {
        if (catLower === 'technology' || catLower === 'hackathons') score += 5;
      }

      // Special semantic rule: "creative" or "cultural" or "music"
      if (rawQuery.includes('cultural') || rawQuery.includes('creative') || rawQuery.includes('music') || rawQuery.includes('art')) {
        if (['cultural', 'music', 'design'].includes(catLower)) score += 5;
      }

      return { event, score };
    });

    const results = scored
      .filter((s) => s.score > 0)
      .sort((a, b) => b.score - a.score)
      .map((s) => s.event);

    return results.length > 0 ? results : events.slice(0, 3);
  }, [events, activePrompt, customQuery]);

  const handlePromptClick = (prompt: typeof EXAMPLE_PROMPTS[0]) => {
    setActivePrompt(prompt.query);
    setCustomQuery('');
    setReasoning(`Matched events using query: "${prompt.label}"`);
  };

  const handleCustomSearch = (e: React.FormEvent) => {
    e.preventDefault();
    if (customQuery.trim()) {
      setActivePrompt('');
      setReasoning(`Campus Intelligence matched ${matchedEvents.length} events for "${customQuery.trim()}"`);
    }
  };

  const handleClear = () => {
    setActivePrompt('');
    setCustomQuery('');
    setReasoning(null);
  };

  return (
    <section className="relative py-16 px-4 sm:px-6 lg:px-8 max-w-7xl mx-auto overflow-hidden">
      {/* Background glow orb */}
      <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[42rem] h-[20rem] bg-gradient-to-r from-futuristic-violet/10 via-futuristic-cyan/10 to-futuristic-pink/10 blur-3xl pointer-events-none rounded-full" />

      {/* Header Container */}
      <div className="relative text-center mb-10">
        <div className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full holographic-pill text-xs font-medium text-futuristic-cyan mb-4 shadow-glow-cyan/20">
          <Sparkles className="w-3.5 h-3.5 animate-spin" style={{ animationDuration: '6s' }} />
          <span>Local Rule-Based Campus Intelligence</span>
        </div>
        <h2 className="text-3xl sm:text-4xl lg:text-5xl font-extrabold tracking-tight text-white mb-4">
          Discover Smarter with <span className="ai-gradient-text">Campus Intelligence</span>
        </h2>
        <p className="max-w-2xl mx-auto text-base sm:text-lg text-dark-muted">
          Explore campus happenings through intent-aware search, automated category recommendations, and real-time seat availability matching.
        </p>
      </div>

      {/* Interactive AI Prompt Terminal */}
      <div className="relative max-w-4xl mx-auto mb-10">
        <form onSubmit={handleCustomSearch} className="relative group">
          <div className="absolute -inset-1 bg-gradient-to-r from-futuristic-violet/50 via-futuristic-cyan/50 to-futuristic-blue/50 rounded-2xl blur-md opacity-40 group-hover:opacity-75 transition duration-500" />
          <div className="relative flex items-center bg-dark-card/90 backdrop-blur-xl border border-white/10 rounded-xl px-4 py-3 sm:py-4 shadow-card">
            <Sparkles className="w-5 h-5 text-futuristic-cyan mr-3 shrink-0" />
            <input
              type="text"
              value={customQuery}
              onChange={(e) => {
                setCustomQuery(e.target.value);
                if (activePrompt) setActivePrompt('');
              }}
              placeholder="Ask Campus Intelligence (e.g. 'Show me AI hackathons this weekend with open spots')..."
              className="w-full bg-transparent text-white placeholder-dark-muted focus:outline-none text-sm sm:text-base font-normal"
            />
            {customQuery && (
              <button
                type="button"
                onClick={handleClear}
                className="text-dark-muted hover:text-white text-xs px-2 py-1 mr-2 rounded hover:bg-dark-surface"
              >
                Clear
              </button>
            )}
            <button
              type="submit"
              className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-gradient-to-r from-futuristic-violet to-futuristic-cyan text-white text-sm font-semibold shadow-glow-violet/30 hover:shadow-glow-cyan/50 hover:brightness-110 transition shrink-0"
            >
              <span>Explore</span>
              <ArrowRight className="w-4 h-4" />
            </button>
          </div>
        </form>

        {/* Suggested Prompts Pills */}
        <div className="mt-4 flex flex-wrap items-center justify-center gap-2">
          <span className="text-xs text-dark-muted flex items-center gap-1 mr-1">
            <Zap className="w-3.5 h-3.5 text-futuristic-violet" />
            Try prompts:
          </span>
          {EXAMPLE_PROMPTS.map((prompt, idx) => (
            <button
              key={idx}
              onClick={() => handlePromptClick(prompt)}
              className={`text-xs px-3 py-1.5 rounded-full border transition-all duration-200 ${
                activePrompt === prompt.query
                  ? 'bg-futuristic-violet/25 text-futuristic-cyan border-futuristic-cyan/60 shadow-glow-cyan/20 scale-[1.02]'
                  : 'bg-dark-surface/80 text-dark-muted border-white/5 hover:text-white hover:border-white/20 hover:bg-dark-card'
              }`}
            >
              {prompt.label}
            </button>
          ))}
        </div>

        {/* AI Intent Reasoning Pill */}
        {reasoning && (
          <div className="mt-4 flex items-center justify-center">
            <div className="inline-flex items-center gap-2 px-4 py-1.5 rounded-full bg-futuristic-cyan/10 border border-futuristic-cyan/30 text-xs text-futuristic-cyan font-medium animate-fadeIn">
              <CheckCircle2 className="w-3.5 h-3.5" />
              <span>{reasoning} ({matchedEvents.length} live campus events verified)</span>
            </div>
          </div>
        )}
      </div>

      {/* Matched Events Grid */}
      <div className="relative">
        <div className="flex items-center justify-between mb-6">
          <div className="flex items-center gap-2">
            <Filter className="w-4 h-4 text-futuristic-violet" />
            <h3 className="text-lg font-semibold text-white">
              {reasoning ? 'Matched Experiences' : 'Campus Intelligence Recommendations'}
            </h3>
          </div>
          <span className="text-xs text-dark-muted">
            Displaying {matchedEvents.length} live verified events
          </span>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {matchedEvents.slice(0, 3).map((event) => (
            <EventCard
              key={event.id}
              event={event}
              onSelect={onSelectEvent}
            />
          ))}
        </div>
      </div>
    </section>
  );
};
