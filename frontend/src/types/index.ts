export interface User {
  id: number;
  email: string;
  full_name: string;
  is_admin: boolean;
  role: 'super_admin' | 'institution_admin' | 'faculty' | 'club_admin' | 'student';
  institution_id?: number;
  is_active: boolean;
  phone?: string;
  department?: string;
  created_at: string;
}

export interface Institution {
  id: number;
  slug: string;
  name: string;
  domain?: string;
  plan: 'free' | 'standard' | 'enterprise';
  logo_url?: string;
  primary_color?: string;
  is_active: boolean;
  created_at: string;
  settings_json?: string;
}

export interface Event {
  id: number;
  institution_id?: number;
  title: string;
  description: string;
  date: string;
  time: string;
  end_time?: string;
  location: string;
  category: string;
  capacity: number;
  registered_count: number;
  image_url?: string;
  is_active: boolean;
  created_by: number;
  created_at: string;
  updated_at?: string;
}

export interface Registration {
  id: number;
  user_id: number;
  event_id: number;
  status: 'confirmed' | 'waitlisted' | 'cancelled' | 'attended';
  qr_code: string;
  registered_at: string;
  cancelled_at?: string;
  waitlist_position?: number;
  event?: Event;
  user?: User;
}

export interface EventFilters {
  search?: string;
  category?: string;
  date_from?: string;
  date_to?: string;
  is_active?: boolean;
  page?: number;
  limit?: number;
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  limit: number;
  pages: number;
}

export interface AuthResponse {
  access_token: string;
  token_type: string;
  user: User;
}

export interface DashboardStats {
  total_events: number;
  total_registrations: number;
  attendance_rate: number;
  active_events: number;
  total_users?: number;
  upcoming_events?: number;
}

export interface Analytics {
  registrations_over_time: { date: string; count: number }[];
  category_breakdown: { category: string; count: number }[];
  attendance_stats: { event_title: string; registered: number; attended: number; rate: number }[];
  top_events: { title: string; registrations: number }[];
  capacity_utilization: { title: string; capacity: number; registered: number; utilization: number }[];
}

export interface StudentDashboardStats {
  total_registered: number;
  upcoming_events: number;
  attended: number;
  waitlisted: number;
}

// --- CampusConnect 3.0 Multi-Tenant Module Interfaces ---

export interface Announcement {
  id: number;
  institution_id: number;
  author_id: number;
  title: string;
  content: string;
  category: 'general' | 'academic' | 'event' | 'facility' | 'urgent';
  priority: 'low' | 'medium' | 'high' | 'urgent';
  target_department?: string;
  target_role?: string;
  is_pinned: boolean;
  is_read?: boolean;
  published_at: string;
  created_at: string;
}

export interface Club {
  id: number;
  institution_id: number;
  name: string;
  slug: string;
  description?: string;
  category: string;
  lead_user_id?: number;
  logo_url?: string;
  banner_url?: string;
  is_active: boolean;
  member_count?: number;
  is_member?: boolean;
  created_at: string;
}

export interface ClubPost {
  id: number;
  club_id: number;
  author_id: number;
  author_name?: string;
  content: string;
  image_url?: string;
  created_at: string;
}

export interface AcademicResource {
  id: number;
  institution_id: number;
  uploader_id: number;
  title: string;
  description?: string;
  department: string;
  semester: string;
  subject: string;
  resource_type: 'notes' | 'pyq' | 'syllabus' | 'lab_manual' | 'reference';
  file_url: string;
  file_name: string;
  file_size_kb: number;
  download_count: number;
  is_verified: boolean;
  created_at: string;
}

export interface Facility {
  id: number;
  institution_id: number;
  name: string;
  type: string;
  location: string;
  capacity: number;
  is_available: boolean;
  image_url?: string;
}

export interface FacilityBooking {
  id: number;
  facility_id: number;
  facility_name?: string;
  institution_id: number;
  user_id: number;
  user_name?: string;
  date: string;
  start_time: string;
  end_time: string;
  purpose: string;
  status: 'confirmed' | 'pending' | 'cancelled' | 'rejected';
  created_at: string;
}

export interface HelpdeskTicket {
  id: number;
  institution_id: number;
  ticket_number: string;
  user_id: number;
  user_name?: string;
  assigned_to?: number;
  category: string;
  priority: 'low' | 'medium' | 'high' | 'urgent';
  title: string;
  description: string;
  status: 'open' | 'in_progress' | 'resolved' | 'closed';
  created_at: string;
  updated_at: string;
  resolved_at?: string;
  messages?: TicketMessage[];
}

export interface TicketMessage {
  id: number;
  ticket_id: number;
  sender_id: number;
  sender_name?: string;
  message: string;
  created_at: string;
}

export interface LostFoundItem {
  id: number;
  institution_id: number;
  reporter_id: number;
  type: 'lost' | 'found';
  category: string;
  title: string;
  description: string;
  location: string;
  date_reported: string;
  image_url?: string;
  status: 'open' | 'claimed' | 'resolved';
  contact_masked?: string;
  created_at: string;
}

export interface StudentProfile {
  id: number;
  full_name: string;
  department?: string;
  role: string;
  bio?: string;
  skills?: string;
  interests?: string;
  is_mentor: boolean;
  github_url?: string;
  linkedin_url?: string;
}

export interface StudyGroup {
  id: number;
  institution_id: number;
  created_by: number;
  name: string;
  subject: string;
  department: string;
  description?: string;
  max_members: number;
  member_count?: number;
  is_member?: boolean;
  meeting_link?: string;
  created_at: string;
}

export interface AcademicSchedule {
  id: number;
  institution_id: number;
  user_id: number;
  title: string;
  type: 'class' | 'exam' | 'assignment' | 'holiday';
  day_of_week?: string;
  date?: string;
  start_time: string;
  end_time: string;
  location?: string;
  notes?: string;
  created_at: string;
}

export interface MarketplaceListing {
  id: number;
  institution_id: number;
  seller_id: number;
  seller_name?: string;
  title: string;
  description: string;
  category: string;
  price: number;
  condition: 'new' | 'like_new' | 'good' | 'fair';
  status: 'available' | 'reserved' | 'sold';
  image_url?: string;
  created_at: string;
}

export interface PollOption {
  id: number;
  text: string;
  vote_count: number;
}

export interface CampusPoll {
  id: number;
  institution_id: number;
  creator_id: number;
  title: string;
  question: string;
  is_anonymous: boolean;
  expires_at?: string;
  created_at: string;
  options: PollOption[];
  user_voted_option_id?: number;
  total_votes: number;
}

export interface Notification {
  id: number;
  institution_id: number;
  user_id: number;
  title: string;
  message: string;
  type: 'info' | 'alert' | 'success' | 'booking' | 'ticket' | 'event';
  link?: string;
  is_read: boolean;
  created_at: string;
}

export interface UniversalSearchResults {
  query: string;
  total_matches: number;
  events: Array<{ id: number; title: string; category: string; date: string; venue: string; type: string }>;
  announcements: Array<{ id: number; title: string; category: string; priority: string; type: string }>;
  clubs: Array<{ id: number; name: string; category: string; slug: string; type: string }>;
  resources: Array<{ id: number; title: string; subject: string; department: string; type: string }>;
  facilities: Array<{ id: number; name: string; location: string; type_name: string; type: string }>;
  marketplace: Array<{ id: number; title: string; price: number; category: string; type: string }>;
}

export interface IntelligenceResponse {
  response: string;
  intent: string;
  suggestions: string[];
}
