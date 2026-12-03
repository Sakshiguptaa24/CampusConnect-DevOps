import React from 'react';
import { CalendarX } from 'lucide-react';

interface EmptyStateProps {
  icon?: React.ReactNode;
  title: string;
  description: string;
  actionLabel?: string;
  onAction?: () => void;
  className?: string;
}

export const EmptyState: React.FC<EmptyStateProps> = ({
  icon,
  title,
  description,
  actionLabel,
  onAction,
  className = '',
}) => {
  return (
    <div
      className={`flex flex-col items-center justify-center p-12 text-center rounded-2xl border border-white/10 bg-dark-card/60 backdrop-blur-xl ${className}`}
    >
      <div className="w-16 h-16 rounded-2xl bg-futuristic-violet/15 border border-futuristic-violet/30 flex items-center justify-center text-futuristic-cyan mb-4 shadow-glow-violet/30">
        {icon || <CalendarX className="w-8 h-8" />}
      </div>
      <h3 className="text-lg font-bold text-white mb-1.5">{title}</h3>
      <p className="text-xs sm:text-sm text-dark-muted max-w-sm mb-6 leading-relaxed">{description}</p>
      {actionLabel && onAction && (
        <button
          onClick={onAction}
          className="px-5 py-2.5 rounded-xl bg-gradient-to-r from-futuristic-violet to-futuristic-cyan text-white font-semibold text-xs transition-all duration-200 shadow-glow-violet/30 hover:brightness-110 active:scale-95"
        >
          {actionLabel}
        </button>
      )}
    </div>
  );
};
