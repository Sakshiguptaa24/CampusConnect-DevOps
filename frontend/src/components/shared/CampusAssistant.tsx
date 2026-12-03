import React, { useState, useEffect, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Sparkles,
  X,
  Send,
  Bot,
  User,
  ArrowRight,
  Calendar,
  MapPin,
  Users,
  CheckCircle2,
  ChevronDown,
  Minimize2,
} from 'lucide-react';
import { Event } from '../../types';
import api from '../../lib/api';
import { formatDate } from '../../lib/utils';

interface ChatMessage {
  id: string;
  sender: 'assistant' | 'user';
  text: string;
  timestamp: string;
  matchedEvents?: Event[];
  suggestions?: string[];
}

const DEFAULT_SUGGESTIONS = [
  "What's trending today?",
  "Are there seats for AI Summit?",
  "Find hackathons & coding events",
  "Show sports tournaments",
];

export const CampusAssistant: React.FC = () => {
  const navigate = useNavigate();
  const [isOpen, setIsOpen] = useState(false);
  const [events, setEvents] = useState<Event[]>([]);
  const [inputValue, setInputValue] = useState('');
  const [isTyping, setIsTyping] = useState(false);
  const [messages, setMessages] = useState<ChatMessage[]>([
    {
      id: 'welcome',
      sender: 'assistant',
      text: "Hello! I am your Campus Assistant. I can help you find upcoming campus events, check real-time seat availability, and guide you to registrations.",
      timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
      suggestions: DEFAULT_SUGGESTIONS,
    },
  ]);

  const messagesEndRef = useRef<HTMLDivElement | null>(null);

  // Load events once for the assistant
  useEffect(() => {
    let mounted = true;
    api
      .get('/events?page=1&page_size=50')
      .then((res: any) => {
        if (mounted && (res.data?.events || res.data?.items || Array.isArray(res.data))) {
          const evts = res.data?.events || res.data?.items || res.data;
          setEvents(evts);
        }
      })
      .catch(() => {});
    return () => {
      mounted = false;
    };
  }, []);

  useEffect(() => {
    if (isOpen) {
      messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
    }
  }, [messages, isOpen, isTyping]);

  const handleSendMessage = async (textToSend?: string) => {
    const text = (textToSend || inputValue).trim();
    if (!text) return;

    const userMsg: ChatMessage = {
      id: `u-${Date.now()}`,
      sender: 'user',
      text,
      timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
    };

    setMessages((prev) => [...prev, userMsg]);
    if (!textToSend) setInputValue('');
    setIsTyping(true);

    try {
      const res = await api.post('/intelligence/query', { query: text });
      const nowTime = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
      const reply: ChatMessage = {
        id: `a-${Date.now()}`,
        sender: 'assistant',
        text: res.data.response,
        timestamp: nowTime,
        suggestions: res.data.suggestions || DEFAULT_SUGGESTIONS,
      };
      setMessages((prev) => [...prev, reply]);
    } catch {
      const reply = processQuery(text, events);
      setMessages((prev) => [...prev, reply]);
    } finally {
      setIsTyping(false);
    }
  };

  const processQuery = (rawQuery: string, allEvents: Event[]): ChatMessage => {
    const q = rawQuery.toLowerCase();
    const nowTime = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });

    // AI Summit check
    if (q.includes('ai summit') || (q.includes('ai') && q.includes('cloud'))) {
      const summit = allEvents.find((e) => e.title.toLowerCase().includes('ai & cloud'));
      if (summit) {
        const available = summit.capacity - summit.registered_count;
        return {
          id: `a-${Date.now()}`,
          sender: 'assistant',
          text: `Found the **${summit.title}**! There are currently **${available} / ${summit.capacity}** seats open. It takes place at ${summit.location} on ${formatDate(summit.date)}.`,
          timestamp: nowTime,
          matchedEvents: [summit],
          suggestions: ["Show hackathons", "Any design workshops?", "View my registrations"],
        };
      }
    }

    // Hackathon check
    if (q.includes('hackathon') || q.includes('coding') || q.includes('code')) {
      const hackathons = allEvents.filter(
        (e) => e.category.toLowerCase() === 'hackathons' || e.title.toLowerCase().includes('hack')
      );
      return {
        id: `a-${Date.now()}`,
        sender: 'assistant',
        text: `Here are the hackathons and coding competitions discovered on campus:`,
        timestamp: nowTime,
        matchedEvents: hackathons.length > 0 ? hackathons : allEvents.slice(0, 2),
        suggestions: ["Find events with seats", "Show cultural fests", "Trending events"],
      };
    }

    // Sports check
    if (q.includes('sport') || q.includes('football') || q.includes('tournament')) {
      const sports = allEvents.filter((e) => e.category.toLowerCase() === 'sports');
      return {
        id: `a-${Date.now()}`,
        sender: 'assistant',
        text: `Here are the upcoming athletic matches and tournaments:`,
        timestamp: nowTime,
        matchedEvents: sports,
        suggestions: ["Acoustic & music events", "Design workshops", "Find AI events"],
      };
    }

    // Seats / available check
    if (q.includes('seat') || q.includes('available') || q.includes('open')) {
      const withSeats = allEvents.filter((e) => e.capacity - e.registered_count > 0);
      return {
        id: `a-${Date.now()}`,
        sender: 'assistant',
        text: `I found ${withSeats.length} events with open seats available for instant confirmation:`,
        timestamp: nowTime,
        matchedEvents: withSeats.slice(0, 3),
        suggestions: ["Show hackathons", "AI events", "What's trending today?"],
      };
    }

    // Trending / today check
    if (q.includes('trending') || q.includes('popular') || q.includes('top') || q.includes('today')) {
      const sortedByPopularity = [...allEvents].sort((a, b) => b.registered_count - a.registered_count);
      return {
        id: `a-${Date.now()}`,
        sender: 'assistant',
        text: `Here are the highest-demand events trending right now on CampusConnect:`,
        timestamp: nowTime,
        matchedEvents: sortedByPopularity.slice(0, 3),
        suggestions: ["Show open seats", "Upcoming music events", "Tech summits"],
      };
    }

    // General keyword match
    const keywords = q.split(/\s+/).filter((w) => w.length > 2);
    const matches = allEvents.filter((e) => {
      const combined = `${e.title} ${e.category} ${e.description} ${e.location}`.toLowerCase();
      return keywords.some((kw) => combined.includes(kw));
    });

    if (matches.length > 0) {
      return {
        id: `a-${Date.now()}`,
        sender: 'assistant',
        text: `I found ${matches.length} event(s) matching your inquiry:`,
        timestamp: nowTime,
        matchedEvents: matches.slice(0, 3),
        suggestions: DEFAULT_SUGGESTIONS,
      };
    }

    // Fallback response
    return {
      id: `a-${Date.now()}`,
      sender: 'assistant',
      text: `I searched across ${allEvents.length} events in our database but didn't find an exact match for "${rawQuery}". Try asking about categories (Technology, Hackathons, Sports, Cultural, Music, Design) or checking open seats.`,
      timestamp: nowTime,
      matchedEvents: allEvents.slice(0, 2),
      suggestions: DEFAULT_SUGGESTIONS,
    };
  };

  return (
    <>
      {/* Floating Trigger Button */}
      <div className="fixed bottom-6 right-6 z-50">
        {!isOpen && (
          <button
            onClick={() => setIsOpen(true)}
            aria-label="Open Campus AI Assistant"
            className="group relative flex items-center gap-3 px-4 py-3 rounded-full bg-gradient-to-r from-futuristic-violet via-futuristic-blue to-futuristic-cyan text-white shadow-glow-violet hover:shadow-glow-cyan hover:scale-105 transition-all duration-300"
          >
            <div className="relative">
              <Sparkles className="w-5 h-5 animate-pulse" />
              <span className="absolute -top-1 -right-1 w-2.5 h-2.5 bg-futuristic-cyan rounded-full border-2 border-dark-bg animate-ping" />
            </div>
            <span className="text-sm font-semibold tracking-wide hidden sm:inline">
              Campus Intelligence
            </span>
          </button>
        )}
      </div>

      {/* Glassmorphic Chat Panel */}
      {isOpen && (
        <div className="fixed bottom-6 right-4 sm:right-6 z-50 w-[92vw] sm:w-[420px] max-h-[85vh] h-[600px] flex flex-col rounded-2xl bg-dark-card/95 backdrop-blur-2xl border border-white/15 shadow-2xl overflow-hidden animate-slideUp">
          {/* Header */}
          <div className="relative px-5 py-4 border-b border-white/10 bg-dark-surface/60 flex items-center justify-between">
            <div className="flex items-center gap-3">
              <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-futuristic-violet to-futuristic-cyan flex items-center justify-center text-white shadow-glow-violet/40">
                <Bot className="w-5 h-5" />
              </div>
              <div>
                <h3 className="text-sm font-bold text-white flex items-center gap-1.5">
                  Campus Intelligence
                  <span className="inline-block w-2 h-2 rounded-full bg-status-success animate-pulse" />
                </h3>
                <p className="text-[11px] text-futuristic-cyan">
                  Local Rule-Based Event Assistant
                </p>
              </div>
            </div>

            <div className="flex items-center gap-1">
              <button
                onClick={() => setIsOpen(false)}
                className="p-1.5 rounded-lg text-dark-muted hover:text-white hover:bg-dark-hover transition"
                title="Minimize"
              >
                <X className="w-4 h-4" />
              </button>
            </div>
          </div>

          {/* Messages Scroll Area */}
          <div className="flex-1 overflow-y-auto p-4 space-y-4">
            {messages.map((msg) => (
              <div
                key={msg.id}
                className={`flex gap-3 ${msg.sender === 'user' ? 'justify-end' : 'justify-start'}`}
              >
                {msg.sender === 'assistant' && (
                  <div className="w-7 h-7 rounded-lg bg-futuristic-violet/20 border border-futuristic-violet/40 flex items-center justify-center shrink-0 text-futuristic-cyan mt-1">
                    <Sparkles className="w-3.5 h-3.5" />
                  </div>
                )}

                <div
                  className={`max-w-[85%] rounded-2xl p-3.5 text-xs sm:text-sm leading-relaxed ${
                    msg.sender === 'user'
                      ? 'bg-gradient-to-r from-futuristic-violet to-futuristic-blue text-white rounded-br-xs shadow-glow-violet/20'
                      : 'bg-dark-surface/80 border border-white/10 text-dark-text rounded-bl-xs'
                  }`}
                >
                  <p className="whitespace-pre-wrap">{msg.text}</p>

                  {/* Embedded Event Mini-Cards */}
                  {msg.matchedEvents && msg.matchedEvents.length > 0 && (
                    <div className="mt-3 space-y-2">
                      {msg.matchedEvents.map((evt) => {
                        const available = evt.capacity - evt.registered_count;
                        return (
                          <div
                            key={evt.id}
                            className="p-2.5 rounded-xl bg-dark-card/90 border border-white/10 hover:border-futuristic-cyan/40 transition group"
                          >
                            <div className="flex items-start justify-between gap-2">
                              <div>
                                <span className="inline-block px-1.5 py-0.5 rounded text-[10px] font-semibold bg-futuristic-violet/20 text-futuristic-cyan mb-1">
                                  {evt.category}
                                </span>
                                <h4 className="text-xs font-bold text-white group-hover:text-futuristic-cyan transition">
                                  {evt.title}
                                </h4>
                              </div>
                              <span
                                className={`text-[10px] font-semibold px-2 py-0.5 rounded-full ${
                                  available > 0
                                    ? 'bg-status-success/20 text-status-success'
                                    : 'bg-status-warning/20 text-status-warning'
                                }`}
                              >
                                {available > 0 ? `${available} left` : 'Waitlist'}
                              </span>
                            </div>

                            <div className="mt-2 flex items-center justify-between text-[11px] text-dark-muted">
                              <span>{evt.location}</span>
                              <button
                                onClick={() => {
                                  setIsOpen(false);
                                  navigate(`/events/${evt.id}`);
                                }}
                                className="inline-flex items-center gap-1 text-futuristic-cyan font-medium hover:underline"
                              >
                                View <ArrowRight className="w-3 h-3" />
                              </button>
                            </div>
                          </div>
                        );
                      })}
                    </div>
                  )}

                  {/* Suggestions Chips */}
                  {msg.suggestions && msg.suggestions.length > 0 && (
                    <div className="mt-3 pt-2 border-t border-white/10 flex flex-wrap gap-1.5">
                      {msg.suggestions.map((sug, sIdx) => (
                        <button
                          key={sIdx}
                          onClick={() => handleSendMessage(sug)}
                          className="text-[11px] px-2.5 py-1 rounded-full bg-dark-card hover:bg-dark-hover border border-white/10 text-futuristic-cyan hover:text-white transition"
                        >
                          {sug}
                        </button>
                      ))}
                    </div>
                  )}

                  <span className="block mt-1 text-[10px] text-dark-muted text-right">
                    {msg.timestamp}
                  </span>
                </div>

                {msg.sender === 'user' && (
                  <div className="w-7 h-7 rounded-lg bg-dark-hover border border-white/10 flex items-center justify-center shrink-0 text-white mt-1">
                    <User className="w-3.5 h-3.5" />
                  </div>
                )}
              </div>
            ))}

            {isTyping && (
              <div className="flex items-center gap-2 text-dark-muted text-xs">
                <div className="w-7 h-7 rounded-lg bg-futuristic-violet/20 border border-futuristic-violet/40 flex items-center justify-center text-futuristic-cyan">
                  <Sparkles className="w-3.5 h-3.5 animate-spin" />
                </div>
                <div className="bg-dark-surface/80 rounded-full px-3 py-1.5 border border-white/10 flex gap-1">
                  <span className="w-1.5 h-1.5 bg-futuristic-cyan rounded-full animate-bounce" />
                  <span className="w-1.5 h-1.5 bg-futuristic-violet rounded-full animate-bounce [animation-delay:0.2s]" />
                  <span className="w-1.5 h-1.5 bg-futuristic-blue rounded-full animate-bounce [animation-delay:0.4s]" />
                </div>
              </div>
            )}
            <div ref={messagesEndRef} />
          </div>

          {/* Input Bar */}
          <div className="p-3 bg-dark-surface/70 border-t border-white/10">
            <form
              onSubmit={(e) => {
                e.preventDefault();
                handleSendMessage();
              }}
              className="flex items-center gap-2"
            >
              <input
                type="text"
                value={inputValue}
                onChange={(e) => setInputValue(e.target.value)}
                placeholder="Ask about events, dates, or open seats..."
                className="flex-1 bg-dark-card border border-white/10 rounded-xl px-3.5 py-2.5 text-xs sm:text-sm text-white placeholder-dark-muted focus:outline-none focus:border-futuristic-violet/50"
              />
              <button
                type="submit"
                disabled={!inputValue.trim()}
                className="p-2.5 rounded-xl bg-gradient-to-r from-futuristic-violet to-futuristic-cyan text-white disabled:opacity-40 disabled:cursor-not-allowed hover:shadow-glow-cyan/40 transition shrink-0"
              >
                <Send className="w-4 h-4" />
              </button>
            </form>
          </div>
        </div>
      )}
    </>
  );
};
