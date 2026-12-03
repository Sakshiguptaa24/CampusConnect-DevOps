import { clsx, type ClassValue } from 'clsx';
import { twMerge } from 'tailwind-merge';
import { format, parseISO, isValid } from 'date-fns';

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export function formatDate(dateStr: string): string {
  try {
    const date = parseISO(dateStr);
    if (!isValid(date)) return dateStr;
    return format(date, 'MMM dd, yyyy');
  } catch {
    return dateStr;
  }
}

export function formatTime(timeStr: string): string {
  try {
    if (timeStr.includes(':')) {
      const [hours, minutes] = timeStr.split(':').map(Number);
      const period = hours >= 12 ? 'PM' : 'AM';
      const h = hours % 12 || 12;
      return `${h}:${minutes.toString().padStart(2, '0')} ${period}`;
    }
    return timeStr;
  } catch {
    return timeStr;
  }
}

export function getStatusBadgeStyle(status: string): { bg: string; text: string; border: string; label: string } {
  switch (status.toLowerCase()) {
    case 'confirmed':
      return {
        bg: 'bg-emerald-950/80',
        text: 'text-emerald-400',
        border: 'border-emerald-700/50',
        label: 'Confirmed Seat',
      };
    case 'waitlisted':
      return {
        bg: 'bg-amber-950/80',
        text: 'text-amber-400',
        border: 'border-amber-700/50',
        label: 'Waitlist',
      };
    case 'attended':
      return {
        bg: 'bg-cyan-950/80',
        text: 'text-cyan-400',
        border: 'border-cyan-700/50',
        label: 'Checked In',
      };
    case 'cancelled':
      return {
        bg: 'bg-rose-950/80',
        text: 'text-rose-400',
        border: 'border-rose-700/50',
        label: 'Cancelled',
      };
    default:
      return {
        bg: 'bg-slate-800',
        text: 'text-slate-300',
        border: 'border-slate-700',
        label: status,
      };
  }
}

export function getCategoryIcon(category: string): string {
  switch (category.toLowerCase()) {
    case 'technology': return '💻';
    case 'hackathons': return '⚡';
    case 'cultural': return '🎭';
    case 'sports': return '⚽';
    case 'music': return '🎵';
    case 'design': return '🎨';
    case 'workshop': return '🔧';
    case 'seminar': return '📚';
    case 'career': return '💼';
    default: return '📌';
  }
}

export function getCategoryColor(category: string): string {
  switch (category.toLowerCase()) {
    case 'technology':
      return 'bg-indigo-950/70 text-indigo-300 border-indigo-700/40';
    case 'hackathons':
      return 'bg-cyan-950/70 text-cyan-300 border-cyan-700/40';
    case 'cultural':
      return 'bg-purple-950/70 text-purple-300 border-purple-700/40';
    case 'sports':
      return 'bg-emerald-950/70 text-emerald-300 border-emerald-700/40';
    case 'music':
      return 'bg-amber-950/70 text-amber-300 border-amber-700/40';
    case 'design':
      return 'bg-sky-950/70 text-sky-300 border-sky-700/40';
    case 'workshop':
      return 'bg-blue-950/70 text-blue-300 border-blue-700/40';
    case 'seminar':
      return 'bg-violet-950/70 text-violet-300 border-violet-700/40';
    default:
      return 'bg-slate-800 text-slate-300 border-slate-700';
  }
}

export const SAMPLE_EVENT_IMAGES: Record<string, string> = {
  'ai & cloud tech summit 2026': 'https://images.unsplash.com/photo-1540575467063-178a50c2df87?w=1200&auto=format&fit=crop&q=80',
  'campus hackathon 24h: hackthefuture': 'https://images.unsplash.com/photo-1504384308090-c894fdcc538d?w=1200&auto=format&fit=crop&q=80',
  'annual cultural fest - resonance 2026': 'https://images.unsplash.com/photo-1492684223066-81342ee5ff30?w=1200&auto=format&fit=crop&q=80',
  'inter-college football championship': 'https://images.unsplash.com/photo-1508098682722-e99c43a406b2?w=1200&auto=format&fit=crop&q=80',
  'sunset acoustic jam & open mic': 'https://images.unsplash.com/photo-1511671782779-c97d3d27a1d4?w=1200&auto=format&fit=crop&q=80',
  'design systems & modern ui/ux masterclass': 'https://images.unsplash.com/photo-1581291518857-4e27b48ff24e?w=1200&auto=format&fit=crop&q=80',
  'career fair & tech talent networking': 'https://images.unsplash.com/photo-1515187029135-18ee286d815b?w=1200&auto=format&fit=crop&q=80',
  'zero-day defense: cybersecurity ctf': 'https://images.unsplash.com/photo-1526374965328-7f61d4dc18c5?w=1200&auto=format&fit=crop&q=80',
};

export function getEventImage(title?: string, category?: string, imageUrl?: string): string {
  if (imageUrl && imageUrl.startsWith('http')) {
    return imageUrl;
  }
  const normalizedTitle = (title || '').toLowerCase().trim();
  for (const [key, url] of Object.entries(SAMPLE_EVENT_IMAGES)) {
    if (normalizedTitle.includes(key) || key.includes(normalizedTitle)) {
      return url;
    }
  }

  // Category based defaults
  switch ((category || '').toLowerCase()) {
    case 'technology':
    case 'hackathons':
      return 'https://images.unsplash.com/photo-1517245386807-bb43f82c33c4?w=1200&auto=format&fit=crop&q=80';
    case 'sports':
      return 'https://images.unsplash.com/photo-1508098682722-e99c43a406b2?w=1200&auto=format&fit=crop&q=80';
    case 'cultural':
    case 'music':
      return 'https://images.unsplash.com/photo-1492684223066-81342ee5ff30?w=1200&auto=format&fit=crop&q=80';
    case 'design':
      return 'https://images.unsplash.com/photo-1581291518857-4e27b48ff24e?w=1200&auto=format&fit=crop&q=80';
    case 'workshop':
    case 'seminar':
      return 'https://images.unsplash.com/photo-1515187029135-18ee286d815b?w=1200&auto=format&fit=crop&q=80';
    default:
      return 'https://images.unsplash.com/photo-1540575467063-178a50c2df87?w=1200&auto=format&fit=crop&q=80';
  }
}
