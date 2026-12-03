import React, { useState, useEffect } from 'react';
import { Search, X } from 'lucide-react';

interface SearchBarProps {
  value: string;
  onChange: (value: string) => void;
  placeholder?: string;
  className?: string;
}

export const SearchBar: React.FC<SearchBarProps> = ({
  value,
  onChange,
  placeholder = 'Search events by title, keyword, or speaker...',
  className = '',
}) => {
  const [searchTerm, setSearchTerm] = useState(value);

  useEffect(() => {
    setSearchTerm(value);
  }, [value]);

  useEffect(() => {
    const timer = setTimeout(() => {
      if (searchTerm !== value) {
        onChange(searchTerm);
      }
    }, 300);
    return () => clearTimeout(timer);
  }, [searchTerm, onChange, value]);

  return (
    <div className={`relative flex items-center ${className}`}>
      <Search className="absolute left-4 w-4 h-4 text-dark-muted pointer-events-none" />
      <input
        type="text"
        value={searchTerm}
        onChange={(e) => setSearchTerm(e.target.value)}
        placeholder={placeholder}
        className="w-full pl-11 pr-10 py-3 bg-dark-card/90 border border-white/10 rounded-2xl text-sm placeholder:text-dark-muted/60 text-white focus:outline-none focus:border-futuristic-cyan/50 focus:ring-1 focus:ring-futuristic-cyan/30 transition-all shadow-inner backdrop-blur-md"
      />
      {searchTerm && (
        <button
          onClick={() => {
            setSearchTerm('');
            onChange('');
          }}
          className="absolute right-3.5 p-1 text-dark-muted hover:text-white rounded-full hover:bg-dark-surface transition-colors"
        >
          <X className="w-4 h-4" />
        </button>
      )}
    </div>
  );
};
