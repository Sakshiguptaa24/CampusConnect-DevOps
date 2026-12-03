import React from 'react';
import { Loader2 } from 'lucide-react';

interface LoadingSpinnerProps {
  size?: 'sm' | 'md' | 'lg';
  text?: string;
  className?: string;
}

export const LoadingSpinner: React.FC<LoadingSpinnerProps> = ({
  size = 'md',
  text,
  className = '',
}) => {
  const sizeClasses = {
    sm: 'w-4 h-4',
    md: 'w-8 h-8',
    lg: 'w-12 h-12',
  };

  return (
    <div className={`flex flex-col items-center justify-center p-6 ${className}`}>
      <Loader2 className={`${sizeClasses[size]} animate-spin text-primary-500`} />
      {text && <p className="mt-3 text-xs text-dark-muted font-medium tracking-wide">{text}</p>}
    </div>
  );
};

export const LoadingSkeleton: React.FC<{ count?: number; className?: string }> = ({
  count = 3,
  className = '',
}) => {
  return (
    <div className={`grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6 ${className}`}>
      {Array.from({ length: count }).map((_, i) => (
        <div
          key={i}
          className="bg-dark-card/60 rounded-3xl border border-dark-border overflow-hidden animate-pulse flex flex-col justify-between h-[420px]"
        >
          <div className="h-48 w-full bg-slate-800/50" />
          <div className="p-6 flex-1 space-y-4">
            <div className="h-5 bg-slate-800/80 rounded-lg w-3/4" />
            <div className="space-y-2">
              <div className="h-3.5 bg-slate-800/50 rounded w-full" />
              <div className="h-3.5 bg-slate-800/50 rounded w-5/6" />
            </div>
            <div className="pt-4 border-t border-dark-border/40 space-y-2">
              <div className="h-3 bg-slate-800/40 rounded w-1/2" />
              <div className="h-2 bg-slate-800/40 rounded-full w-full" />
              <div className="h-9 bg-slate-800/70 rounded-xl w-full mt-2" />
            </div>
          </div>
        </div>
      ))}
    </div>
  );
};
