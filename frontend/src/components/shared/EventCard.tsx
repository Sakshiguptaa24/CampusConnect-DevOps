import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { Calendar, Clock, MapPin, Users, ArrowRight, Sparkles } from 'lucide-react';
import type { Event } from '@/types';
import { formatDate, formatTime, getCategoryIcon, getCategoryColor, getEventImage } from '@/lib/utils';

interface EventCardProps {
  event: Event;
  priority?: boolean;
  onSelect?: (eventId: number) => void;
}

export const EventCard: React.FC<EventCardProps> = ({ event, onSelect }) => {
  const navigate = useNavigate();
  const [imgSrc, setImgSrc] = useState(
    getEventImage(event.title, event.category, event.image_url)
  );

  const isFull = event.registered_count >= event.capacity;
  const remainingSeats = Math.max(0, event.capacity - event.registered_count);
  const fillPercent = Math.min(
    100,
    Math.round((event.registered_count / event.capacity) * 100)
  );

  const handleImageError = () => {
    setImgSrc(getEventImage(event.title, event.category));
  };

  const handleClick = (e: React.MouseEvent) => {
    if (onSelect) {
      e.preventDefault();
      onSelect(event.id);
    }
  };

  return (
    <div className="group bg-dark-card rounded-2xl border border-white/10 overflow-hidden shadow-card hover:border-futuristic-violet/50 hover:shadow-glow-violet/30 transition-all duration-300 flex flex-col justify-between relative hover:-translate-y-1">
      {/* Top Banner Image with Cyber Overlay */}
      <div className="h-52 w-full bg-dark-surface relative overflow-hidden">
        <img
          src={imgSrc}
          alt={event.title}
          onError={handleImageError}
          loading="lazy"
          className="w-full h-full object-cover transition-transform duration-700 ease-out group-hover:scale-108 brightness-95 group-hover:brightness-105"
        />
        {/* Subtle dark gradient overlay */}
        <div className="absolute inset-0 bg-gradient-to-t from-dark-card via-dark-card/20 to-transparent opacity-90" />

        {/* Category Badge */}
        <div className="absolute top-3.5 left-3.5 flex items-center gap-2">
          <span
            className={`px-3 py-1 rounded-full text-xs font-bold border backdrop-blur-md shadow-sm flex items-center gap-1.5 ${getCategoryColor(
              event.category
            )}`}
          >
            <span>{getCategoryIcon(event.category)}</span>
            <span>{event.category}</span>
          </span>
        </div>

        {/* Availability Status Badge */}
        <div className="absolute top-3.5 right-3.5">
          {isFull ? (
            <span className="px-2.5 py-1 bg-amber-950/80 border border-amber-500/50 text-amber-300 rounded-full text-[11px] font-bold backdrop-blur-md shadow-sm flex items-center gap-1">
              <span className="w-1.5 h-1.5 rounded-full bg-amber-400 animate-pulse" />
              <span>Waitlist Queue</span>
            </span>
          ) : (
            <span className="px-2.5 py-1 bg-emerald-950/80 border border-emerald-500/50 text-emerald-300 rounded-full text-[11px] font-bold backdrop-blur-md shadow-sm flex items-center gap-1">
              <span className="w-1.5 h-1.5 rounded-full bg-emerald-400" />
              <span>{remainingSeats} seats left</span>
            </span>
          )}
        </div>
      </div>

      {/* Event Details Content */}
      <div className="p-5 sm:p-6 flex-1 flex flex-col justify-between space-y-4">
        <div className="space-y-2.5">
          <h3 className="text-base sm:text-lg font-bold text-white group-hover:text-futuristic-cyan transition-colors line-clamp-1">
            {event.title}
          </h3>
          <p className="text-xs text-dark-muted line-clamp-2 leading-relaxed">
            {event.description}
          </p>

          <div className="pt-2 space-y-1.5 text-xs text-dark-muted">
            <div className="flex items-center gap-2">
              <Calendar className="w-3.5 h-3.5 text-futuristic-cyan shrink-0" />
              <span className="text-white/90 font-medium">{formatDate(event.date)}</span>
              <span className="text-dark-muted/40">•</span>
              <Clock className="w-3.5 h-3.5 text-futuristic-violet shrink-0" />
              <span>{formatTime(event.time)}</span>
            </div>
            <div className="flex items-center gap-2">
              <MapPin className="w-3.5 h-3.5 text-futuristic-pink shrink-0" />
              <span className="truncate">{event.location || (event as any).venue || 'Campus Venue'}</span>
            </div>
          </div>
        </div>

        {/* Capacity Velocity Bar & Action Button */}
        <div className="pt-3 border-t border-white/10 space-y-3">
          <div className="flex items-center justify-between text-xs">
            <span className="text-dark-muted flex items-center gap-1.5">
              <Users className="w-3.5 h-3.5 text-futuristic-cyan" />
              <span>Capacity</span>
            </span>
            <span className="font-semibold text-white font-mono text-[11px]">
              {event.registered_count} / {event.capacity} ({fillPercent}%)
            </span>
          </div>

          {/* Progress Bar */}
          <div className="w-full h-1.5 bg-dark-surface rounded-full overflow-hidden">
            <div
              className={`h-full rounded-full transition-all duration-500 ${
                fillPercent >= 100
                  ? 'bg-amber-400'
                  : 'bg-gradient-to-r from-futuristic-cyan to-futuristic-violet'
              }`}
              style={{ width: `${fillPercent}%` }}
            />
          </div>

          <Link
            to={`/events/${event.id}`}
            onClick={handleClick}
            className="w-full mt-2 py-2.5 px-4 rounded-xl bg-dark-surface/90 hover:bg-gradient-to-r hover:from-futuristic-violet hover:to-futuristic-cyan text-white border border-white/10 hover:border-transparent font-semibold text-xs flex items-center justify-center gap-2 transition-all shadow-sm hover:shadow-glow-violet/30 active:scale-[0.98]"
          >
            <span>{isFull ? 'View / Join Waitlist' : 'View & Register'}</span>
            <ArrowRight className="w-3.5 h-3.5 group-hover:translate-x-1 transition-transform" />
          </Link>
        </div>
      </div>
    </div>
  );
};
