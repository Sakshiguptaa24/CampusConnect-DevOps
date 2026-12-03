import React from 'react';

interface BadgeProps {
  children: React.ReactNode;
  variant?: 'primary' | 'secondary' | 'success' | 'warning' | 'danger' | 'info' | 'neutral';
  size?: 'sm' | 'md';
  className?: string;
}

export const Badge: React.FC<BadgeProps> = ({
  children,
  variant = 'neutral',
  size = 'md',
  className = '',
}) => {
  const variantStyles = {
    primary: 'bg-primary-950/80 text-primary-300 border-primary-700/50 shadow-sm shadow-primary-950/50',
    secondary: 'bg-accent-950/80 text-accent-sky border-accent-sky/40',
    success: 'bg-emerald-950/80 text-emerald-300 border-emerald-700/50',
    warning: 'bg-amber-950/80 text-amber-300 border-amber-700/50',
    danger: 'bg-rose-950/80 text-rose-300 border-rose-700/50',
    info: 'bg-sky-950/80 text-sky-300 border-sky-700/50',
    neutral: 'bg-slate-800/80 text-slate-300 border-slate-700/50',
  };

  const sizeStyles = {
    sm: 'text-[11px] px-2 py-0.5',
    md: 'text-xs font-semibold px-2.5 py-1',
  };

  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border backdrop-blur-sm ${variantStyles[variant]} ${sizeStyles[size]} tracking-wide ${className}`}
    >
      <span className="w-1.5 h-1.5 rounded-full bg-current opacity-80" />
      {children}
    </span>
  );
};
