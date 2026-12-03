import React from 'react';
import { Sparkles } from 'lucide-react';

export interface CategoryOption {
  label: string;
  value: string;
  icon?: string;
}

export const DEFAULT_CAMPUS_CATEGORIES: CategoryOption[] = [
  { label: 'All Events', value: '', icon: '✨' },
  { label: 'Technology', value: 'Technology', icon: '💻' },
  { label: 'Hackathons', value: 'Hackathons', icon: '🚀' },
  { label: 'Sports', value: 'Sports', icon: '⚽' },
  { label: 'Music', value: 'Music', icon: '🎸' },
  { label: 'Design', value: 'Design', icon: '🎨' },
  { label: 'Cultural', value: 'Cultural', icon: '🎭' },
  { label: 'Workshops', value: 'Workshop', icon: '🛠️' },
  { label: 'Seminars', value: 'Seminar', icon: '🎙️' },
];

interface CategoryFiltersProps {
  categories?: CategoryOption[];
  activeCategory: string;
  onSelectCategory: (value: string) => void;
  className?: string;
}

export const CategoryFilters: React.FC<CategoryFiltersProps> = ({
  categories = DEFAULT_CAMPUS_CATEGORIES,
  activeCategory,
  onSelectCategory,
  className = '',
}) => {
  return (
    <div className={`flex items-center gap-2 overflow-x-auto pb-2 scrollbar-none ${className}`}>
      {categories.map((cat) => {
        const isActive = activeCategory === cat.value;
        return (
          <button
            key={cat.value}
            onClick={() => onSelectCategory(cat.value)}
            className={`px-4 py-2 rounded-xl text-xs font-semibold transition-all duration-200 whitespace-nowrap flex items-center gap-1.5 border active:scale-95 ${isActive
                ? 'bg-gradient-to-r from-futuristic-violet to-futuristic-cyan text-white border-transparent shadow-glow-violet/40 scale-[1.02]'
                : 'bg-dark-card/80 text-dark-muted hover:text-white hover:bg-dark-surface border-white/10 hover:border-white/20'
              }`}
          >
            {cat.icon && <span className="text-sm">{cat.icon}</span>}
            <span>{cat.label}</span>
          </button>
        );
      })}
    </div>
  );
};
