import React from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Sparkles,
  Calendar,
  Clock,
  MapPin,
  Users,
  ArrowRight,
  ShieldCheck,
  Zap,
} from 'lucide-react';
import { Event } from '../../types';
import { formatDate, formatTime, getEventImage } from '../../lib/utils';

interface FeaturedSpotlightProps {
  event: Event;
}

export const FeaturedSpotlight: React.FC<FeaturedSpotlightProps> = ({ event }) => {
  const navigate = useNavigate();
  const availableSeats = Math.max(0, event.capacity - event.registered_count);
  const fillPercentage = Math.min(100, Math.round((event.registered_count / event.capacity) * 100));
  const isSoldOut = availableSeats === 0;
  const imageUrl = getEventImage(event.title, event.category, event.image_url);

  return (
    <div className="relative group rounded-3xl overflow-hidden p-[1px] bg-gradient-to-r from-futuristic-violet via-futuristic-cyan to-futuristic-pink shadow-card mb-16">
      <div className="relative rounded-[23px] bg-dark-card/95 backdrop-blur-2xl overflow-hidden grid grid-cols-1 lg:grid-cols-12 gap-0 items-center">
        {/* Visual Banner side */}
        <div className="lg:col-span-7 relative h-72 sm:h-96 lg:h-[440px] overflow-hidden">
          <img
            src={imageUrl}
            alt={event.title}
            className="w-full h-full object-cover object-center group-hover:scale-105 transition-transform duration-700 brightness-90 group-hover:brightness-100"
          />
          {/* Cyber gradient overlay */}
          <div className="absolute inset-0 bg-gradient-to-t from-dark-card via-dark-card/40 to-transparent lg:bg-gradient-to-r lg:from-transparent lg:via-dark-card/50 lg:to-dark-card" />

          {/* Floating Spotlight Badge */}
          <div className="absolute top-4 left-4 sm:top-6 sm:left-6 flex items-center gap-2 px-3.5 py-1.5 rounded-full holographic-pill backdrop-blur-md shadow-glow-violet/30">
            <Sparkles className="w-4 h-4 text-futuristic-cyan animate-spin" style={{ animationDuration: '8s' }} />
            <span className="text-xs font-bold uppercase tracking-wider text-white">
              Featured Flagship Event
            </span>
          </div>

          {/* Live Capacity Pill */}
          <div className="absolute bottom-4 left-4 sm:bottom-6 sm:left-6 lg:hidden">
            <span
              className={`px-3 py-1 rounded-full text-xs font-semibold backdrop-blur-md ${
                !isSoldOut
                  ? 'bg-status-success/20 text-status-success border border-status-success/30'
                  : 'bg-status-warning/20 text-status-warning border border-status-warning/30'
              }`}
            >
              {!isSoldOut ? `${availableSeats} Seats Left` : 'Waitlist Active'}
            </span>
          </div>
        </div>

        {/* Content Details side */}
        <div className="lg:col-span-5 p-6 sm:p-8 lg:p-10 flex flex-col justify-between h-full">
          <div>
            <div className="flex items-center gap-3 mb-3">
              <span className="px-3 py-1 rounded-full text-xs font-semibold bg-futuristic-violet/20 text-futuristic-cyan border border-futuristic-violet/30">
                {event.category}
              </span>
              <span className="text-xs text-dark-muted flex items-center gap-1">
                <ShieldCheck className="w-3.5 h-3.5 text-status-success" />
                Verified Campus Event
              </span>
            </div>

            <h3 className="text-2xl sm:text-3xl font-extrabold text-white tracking-tight mb-3 group-hover:text-futuristic-cyan transition duration-300">
              {event.title}
            </h3>

            <p className="text-sm text-dark-muted line-clamp-3 mb-6 leading-relaxed">
              {event.description}
            </p>

            {/* Event Spec Grid */}
            <div className="grid grid-cols-2 gap-3 mb-6 p-4 rounded-xl bg-dark-surface/60 border border-white/5">
              <div className="flex items-center gap-2.5 text-xs text-dark-text">
                <Calendar className="w-4 h-4 text-futuristic-cyan shrink-0" />
                <span>{formatDate(event.date)}</span>
              </div>
              <div className="flex items-center gap-2.5 text-xs text-dark-text">
                <Clock className="w-4 h-4 text-futuristic-violet shrink-0" />
                <span>{formatTime(event.time)}</span>
              </div>
              <div className="flex items-center gap-2.5 text-xs text-dark-text col-span-2">
                <MapPin className="w-4 h-4 text-futuristic-pink shrink-0" />
                <span className="truncate">{event.location}</span>
              </div>
            </div>

            {/* Capacity Bar */}
            <div className="mb-6">
              <div className="flex justify-between items-center text-xs mb-1.5">
                <span className="text-dark-muted flex items-center gap-1">
                  <Users className="w-3.5 h-3.5 text-futuristic-cyan" />
                  Capacity Velocity
                </span>
                <span className="font-semibold text-white">
                  {event.registered_count} / {event.capacity} ({fillPercentage}%)
                </span>
              </div>
              <div className="w-full h-2 rounded-full bg-dark-surface overflow-hidden">
                <div
                  className="h-full rounded-full bg-gradient-to-r from-futuristic-cyan via-futuristic-blue to-futuristic-violet transition-all duration-700"
                  style={{ width: `${fillPercentage}%` }}
                />
              </div>
            </div>
          </div>

          {/* Action CTAs */}
          <div className="flex flex-col sm:flex-row items-center gap-3 pt-2">
            <button
              onClick={() => navigate(`/events/${event.id}`)}
              className="w-full sm:w-auto flex-1 inline-flex items-center justify-center gap-2 px-6 py-3 rounded-xl bg-gradient-to-r from-futuristic-violet via-futuristic-blue to-futuristic-cyan text-white text-sm font-bold shadow-glow-violet/40 hover:shadow-glow-cyan/60 hover:brightness-110 transition duration-200"
            >
              <span>{isSoldOut ? 'Join Priority Waitlist' : 'Reserve Fast-Pass Seat'}</span>
              <ArrowRight className="w-4 h-4" />
            </button>
            <button
              onClick={() => navigate(`/events/${event.id}`)}
              className="w-full sm:w-auto px-5 py-3 rounded-xl bg-dark-surface hover:bg-dark-hover border border-white/10 text-white text-sm font-semibold transition"
            >
              View Full Agenda
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};
