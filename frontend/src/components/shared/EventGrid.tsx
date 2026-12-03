import React from 'react';
import type { Event } from '@/types';
import { EventCard } from './EventCard';
import { LoadingSkeleton } from './LoadingSpinner';
import { EmptyState } from './EmptyState';

interface EventGridProps {
  events: Event[];
  isLoading?: boolean;
  emptyTitle?: string;
  emptyDescription?: string;
  onClearFilters?: () => void;
  className?: string;
}

export const EventGrid: React.FC<EventGridProps> = ({
  events,
  isLoading = false,
  emptyTitle = 'No events found',
  emptyDescription = 'Try adjusting your search criteria or category filter to discover campus happenings.',
  onClearFilters,
  className = '',
}) => {
  if (isLoading) {
    return <LoadingSkeleton count={6} className={className} />;
  }

  if (events.length === 0) {
    return (
      <EmptyState
        title={emptyTitle}
        description={emptyDescription}
        actionLabel={onClearFilters ? 'Clear Filters' : undefined}
        onAction={onClearFilters}
        className={className}
      />
    );
  }

  return (
    <div className={`grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6 ${className}`}>
      {events.map((event) => (
        <EventCard key={event.id} event={event} />
      ))}
    </div>
  );
};
