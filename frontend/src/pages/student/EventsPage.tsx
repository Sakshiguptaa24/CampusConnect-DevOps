import React, { useState, useEffect } from 'react';
import { useSearchParams } from 'react-router-dom';
import { useEvents } from '@/hooks/useEvents';
import { SearchBar } from '@/components/shared/SearchBar';
import { CategoryFilters, DEFAULT_CAMPUS_CATEGORIES } from '@/components/shared/CategoryFilters';
import { EventGrid } from '@/components/shared/EventGrid';
import { Compass, Sparkles, Filter, Layers } from 'lucide-react';

export const EventsPage: React.FC = () => {
  const [searchParams, setSearchParams] = useSearchParams();
  const urlCategory = searchParams.get('category') || '';
  const urlSearch = searchParams.get('search') || '';

  const [activeCategory, setActiveCategory] = useState(urlCategory);
  const [searchTerm, setSearchTerm] = useState(urlSearch);

  const { events, total, pages, isLoading, filters, updateFilters } = useEvents({
    page: 1,
    limit: 9,
    category: urlCategory ? urlCategory : undefined,
    search: urlSearch || undefined,
  });

  // Sync state if URL query params change
  useEffect(() => {
    if (urlCategory !== activeCategory) {
      setActiveCategory(urlCategory);
      updateFilters({ category: urlCategory ? urlCategory : undefined, page: 1 });
    }
  }, [urlCategory]);

  useEffect(() => {
    if (urlSearch !== searchTerm) {
      setSearchTerm(urlSearch);
      updateFilters({ search: urlSearch || undefined, page: 1 });
    }
  }, [urlSearch]);

  const handleCategoryChange = (cat: string) => {
    setActiveCategory(cat);
    if (!cat || cat === 'all') {
      searchParams.delete('category');
    } else {
      searchParams.set('category', cat);
    }
    setSearchParams(searchParams, { replace: true });
    updateFilters({ category: !cat || cat === 'all' ? undefined : cat, page: 1 });
  };

  const handleSearchChange = (term: string) => {
    setSearchTerm(term);
    if (term) {
      searchParams.set('search', term);
    } else {
      searchParams.delete('search');
    }
    setSearchParams(searchParams, { replace: true });
    updateFilters({ search: term || undefined, page: 1 });
  };

  const handleClearFilters = () => {
    setActiveCategory('');
    setSearchTerm('');
    setSearchParams({}, { replace: true });
    updateFilters({ search: undefined, category: undefined, page: 1 });
  };

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-10 space-y-8 animate-fadeIn">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 pb-6 border-b border-white/10">
        <div>
          <div className="flex items-center gap-2 text-futuristic-cyan text-xs font-bold uppercase tracking-wider mb-1">
            <Compass className="w-4 h-4 text-futuristic-violet" />
            <span>Campus Event Directory</span>
          </div>
          <h1 className="text-3xl sm:text-4xl font-extrabold text-white tracking-tight">
            Discover Campus <span className="ai-gradient-text">Experiences</span>
          </h1>
          <p className="text-xs sm:text-sm text-dark-muted mt-1 max-w-xl">
            Browse and register for upcoming conferences, hackathons, sports clashes, and cultural showcases with instant fast-pass generation.
          </p>
        </div>

        <div className="text-xs font-semibold text-white bg-dark-card border border-white/10 px-4 py-2.5 rounded-xl shadow-card self-start md:self-auto flex items-center gap-2.5">
          <span className="w-2 h-2 rounded-full bg-status-success animate-pulse" />
          <span>
            {total} {total === 1 ? 'Event' : 'Events'} Active
          </span>
        </div>
      </div>

      {/* Filter and Search Bar Section */}
      <div className="space-y-4">
        <SearchBar
          value={searchTerm}
          onChange={handleSearchChange}
          placeholder="Search events by title, description, or keyword..."
        />

        {/* Category Filter Pills */}
        <CategoryFilters
          categories={DEFAULT_CAMPUS_CATEGORIES}
          activeCategory={activeCategory}
          onSelectCategory={handleCategoryChange}
        />
      </div>

      {/* Main Event Grid */}
      <EventGrid
        events={events}
        isLoading={isLoading}
        emptyTitle="No matching events found"
        emptyDescription={
          searchTerm || activeCategory
            ? `No events matching "${searchTerm || activeCategory}". Try clearing your filters.`
            : 'There are currently no events scheduled. Check back soon!'
        }
        onClearFilters={searchTerm || activeCategory ? handleClearFilters : undefined}
      />

      {/* Pagination Controls */}
      {pages > 1 && (
        <div className="flex items-center justify-center gap-3 pt-6 border-t border-white/10">
          <button
            onClick={() => updateFilters({ page: (filters.page || 1) - 1 })}
            disabled={(filters.page || 1) <= 1}
            className="px-4 py-2 rounded-xl text-xs font-bold bg-dark-card border border-white/10 text-dark-muted hover:text-white disabled:opacity-30 disabled:pointer-events-none hover:bg-dark-surface transition-colors"
          >
            Previous
          </button>
          <span className="text-xs text-dark-muted font-medium px-2">
            Page {filters.page || 1} of {pages}
          </span>
          <button
            onClick={() => updateFilters({ page: (filters.page || 1) + 1 })}
            disabled={(filters.page || 1) >= pages}
            className="px-4 py-2 rounded-xl text-xs font-bold bg-dark-card border border-white/10 text-dark-muted hover:text-white disabled:opacity-30 disabled:pointer-events-none hover:bg-dark-surface transition-colors"
          >
            Next
          </button>
        </div>
      )}
    </div>
  );
};
