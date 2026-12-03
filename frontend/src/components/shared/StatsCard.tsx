import React from 'react';
import { LucideIcon } from 'lucide-react';

interface StatsCardProps {
  title: string;
  value: string | number;
  subtitle?: string;
  description?: string;
  icon: LucideIcon;
  trend?: {
    value: string;
    isPositive: boolean;
  };
  colorScheme?: 'violet' | 'indigo' | 'emerald' | 'cyan' | 'amber' | 'pink';
  color?: 'violet' | 'indigo' | 'emerald' | 'cyan' | 'amber' | 'sky';
}

export const StatsCard: React.FC<StatsCardProps> = ({
  title,
  value,
  subtitle,
  description,
  icon: Icon,
  trend,
  colorScheme,
  color,
}) => {
  const chosenColor = colorScheme || color || 'violet';

  const colorStyles: Record<string, { bg: string; glow: string; text: string }> = {
    violet: {
      bg: 'bg-futuristic-violet/20 border-futuristic-violet/40',
      text: 'text-futuristic-cyan',
      glow: 'shadow-glow-violet/30',
    },
    indigo: {
      bg: 'bg-indigo-950/70 border-indigo-500/40',
      text: 'text-indigo-400',
      glow: 'shadow-glow-violet/30',
    },
    emerald: {
      bg: 'bg-emerald-950/70 border-emerald-500/40',
      text: 'text-emerald-400',
      glow: '',
    },
    cyan: {
      bg: 'bg-futuristic-cyan/20 border-futuristic-cyan/40',
      text: 'text-futuristic-cyan',
      glow: 'shadow-glow-cyan/30',
    },
    sky: {
      bg: 'bg-sky-950/70 border-sky-500/40',
      text: 'text-sky-400',
      glow: 'shadow-glow-cyan/30',
    },
    amber: {
      bg: 'bg-amber-950/70 border-amber-500/40',
      text: 'text-amber-400',
      glow: '',
    },
    pink: {
      bg: 'bg-futuristic-pink/20 border-futuristic-pink/40',
      text: 'text-futuristic-pink',
      glow: 'shadow-glow-pink/30',
    },
  };

  const scheme = colorStyles[chosenColor] || colorStyles.violet;
  const displaySub = subtitle || description;

  return (
    <div className="bg-dark-card border border-white/10 rounded-2xl p-6 shadow-card hover:border-futuristic-violet/40 hover:shadow-glow-violet/20 transition-all duration-300 relative overflow-hidden group">
      {/* Subtle background glow */}
      <div className="absolute top-0 right-0 w-32 h-32 bg-futuristic-violet/5 rounded-full blur-2xl pointer-events-none group-hover:bg-futuristic-cyan/10 transition-colors" />

      <div className="flex items-center justify-between relative z-10">
        <div className="flex flex-col">
          <span className="text-xs font-semibold uppercase tracking-wider text-dark-muted mb-1.5">{title}</span>
          <span className="text-3xl font-extrabold text-white tracking-tight">{value}</span>
        </div>
        <div className={`w-12 h-12 rounded-xl border flex items-center justify-center ${scheme.bg} ${scheme.text} ${scheme.glow}`}>
          <Icon className="w-6 h-6" />
        </div>
      </div>
      {(displaySub || trend) && (
        <div className="mt-4 flex items-center gap-2 text-xs relative z-10">
          {trend && (
            <span
              className={`font-semibold px-2 py-0.5 rounded-full border ${trend.isPositive
                ? 'bg-emerald-950/70 border-emerald-700/40 text-emerald-400'
                : 'bg-rose-950/70 border-rose-700/40 text-rose-400'
                }`}
            >
              {trend.value}
            </span>
          )}
          {displaySub && <span className="text-dark-muted truncate">{displaySub}</span>}
        </div>
      )}
    </div>
  );
};
