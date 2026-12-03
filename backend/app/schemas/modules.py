from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel


# --- Announcement Schemas ---
class AnnouncementCreate(BaseModel):
    title: str
    content: str
    category: str = "general"
    priority: str = "medium"
    target_department: Optional[str] = None
    target_role: Optional[str] = None
    is_pinned: bool = False


class AnnouncementResponse(BaseModel):
    id: int
    institution_id: int
    author_id: int
    title: str
    content: str
    category: str
    priority: str
    target_department: Optional[str] = None
    target_role: Optional[str] = None
    is_pinned: bool
    published_at: datetime
    created_at: datetime
    is_read: Optional[bool] = False

    model_config = {"from_attributes": True}


class AnnouncementCommentCreate(BaseModel):
    content: str


class AnnouncementCommentResponse(BaseModel):
    id: int
    announcement_id: int
    author_id: int
    author_name: Optional[str] = None
    content: str
    created_at: datetime

    model_config = {"from_attributes": True}


class AnnouncementReactionRequest(BaseModel):
    reaction: str = "like"


# --- Club Schemas ---
class ClubCreate(BaseModel):
    name: str
    slug: str
    description: Optional[str] = None
    category: str = "General"
    logo_url: Optional[str] = None
    banner_url: Optional[str] = None


class ClubResponse(BaseModel):
    id: int
    institution_id: int
    name: str
    slug: str
    description: Optional[str] = None
    category: str
    lead_user_id: Optional[int] = None
    logo_url: Optional[str] = None
    banner_url: Optional[str] = None
    is_active: bool
    member_count: Optional[int] = 0
    is_member: Optional[bool] = False
    created_at: datetime

    model_config = {"from_attributes": True}


class ClubPostCreate(BaseModel):
    content: str
    image_url: Optional[str] = None


class ClubPostResponse(BaseModel):
    id: int
    club_id: int
    author_id: int
    author_name: Optional[str] = None
    content: str
    image_url: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}


# --- Academic Resource Schemas ---
class ResourceCreate(BaseModel):
    title: str
    description: Optional[str] = None
    department: str
    semester: str
    subject: str
    resource_type: str = "notes"
    file_url: str
    file_name: str
    file_size_kb: int = 1024


class ResourceResponse(BaseModel):
    id: int
    institution_id: int
    uploader_id: int
    title: str
    description: Optional[str] = None
    department: str
    semester: str
    subject: str
    resource_type: str
    file_url: str
    file_name: str
    file_size_kb: int
    download_count: int
    is_verified: bool
    created_at: datetime

    model_config = {"from_attributes": True}


# --- Facility & Booking Schemas ---
class FacilityCreate(BaseModel):
    name: str
    type: str
    location: str
    capacity: int = 30
    image_url: Optional[str] = None


class FacilityResponse(BaseModel):
    id: int
    institution_id: int
    name: str
    type: str
    location: str
    capacity: int
    is_available: bool
    image_url: Optional[str] = None

    model_config = {"from_attributes": True}


class FacilityBookingCreate(BaseModel):
    facility_id: Optional[int] = None
    date: str  # YYYY-MM-DD
    start_time: str  # HH:MM
    end_time: str  # HH:MM
    purpose: str


class FacilityBookingResponse(BaseModel):
    id: int
    facility_id: int
    facility_name: Optional[str] = None
    institution_id: int
    user_id: int
    user_name: Optional[str] = None
    date: str
    start_time: str
    end_time: str
    purpose: str
    status: str
    created_at: datetime

    model_config = {"from_attributes": True}


# --- Helpdesk Ticket Schemas ---
class HelpdeskTicketCreate(BaseModel):
    title: str
    description: str
    category: str
    priority: str = "medium"


class TicketMessageCreate(BaseModel):
    message: str


class TicketMessageResponse(BaseModel):
    id: int
    ticket_id: int
    sender_id: int
    sender_name: Optional[str] = None
    message: str
    created_at: datetime

    model_config = {"from_attributes": True}


class HelpdeskTicketResponse(BaseModel):
    id: int
    institution_id: int
    ticket_number: str
    user_id: int
    user_name: Optional[str] = None
    assigned_to: Optional[int] = None
    category: str
    priority: str
    title: str
    description: str
    status: str
    created_at: datetime
    updated_at: datetime
    resolved_at: Optional[datetime] = None
    messages: Optional[List[TicketMessageResponse]] = []

    model_config = {"from_attributes": True}


# --- Lost & Found Schemas ---
class LostFoundCreate(BaseModel):
    type: str  # lost, found
    category: str
    title: str
    description: str
    location: str
    date_reported: str
    image_url: Optional[str] = None
    contact_masked: Optional[str] = None


class LostFoundResponse(BaseModel):
    id: int
    institution_id: int
    reporter_id: int
    type: str
    category: str
    title: str
    description: str
    location: str
    date_reported: str
    image_url: Optional[str] = None
    status: str
    contact_masked: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class LostFoundClaimCreate(BaseModel):
    verification_details: str


# --- Student Network & Study Group Schemas ---
class StudentProfileUpdate(BaseModel):
    bio: Optional[str] = None
    skills: Optional[str] = None
    interests: Optional[str] = None
    is_mentor: Optional[bool] = None
    github_url: Optional[str] = None
    linkedin_url: Optional[str] = None
    is_directory_visible: Optional[bool] = None


class StudentDirectoryResponse(BaseModel):
    id: int
    full_name: str
    department: Optional[str] = None
    role: str
    bio: Optional[str] = None
    skills: Optional[str] = None
    interests: Optional[str] = None
    is_mentor: bool = False
    github_url: Optional[str] = None
    linkedin_url: Optional[str] = None


class StudyGroupCreate(BaseModel):
    name: str
    subject: str
    department: str
    description: Optional[str] = None
    max_members: int = 6
    meeting_link: Optional[str] = None


class StudyGroupResponse(BaseModel):
    id: int
    institution_id: int
    created_by: int
    name: str
    subject: str
    department: str
    description: Optional[str] = None
    max_members: int
    member_count: Optional[int] = 1
    is_member: Optional[bool] = False
    meeting_link: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}


# --- Academic Schedule Schemas ---
class ScheduleCreate(BaseModel):
    title: str
    type: str = "class"
    day_of_week: Optional[str] = None
    date: Optional[str] = None
    start_time: str
    end_time: str
    location: Optional[str] = None
    notes: Optional[str] = None


class ScheduleResponse(BaseModel):
    id: int
    institution_id: int
    user_id: int
    title: str
    type: str
    day_of_week: Optional[str] = None
    date: Optional[str] = None
    start_time: str
    end_time: str
    location: Optional[str] = None
    notes: Optional[str] = None
    is_completed: bool = False
    created_at: datetime

    model_config = {"from_attributes": True}


# --- Marketplace Schemas ---
class MarketplaceCreate(BaseModel):
    title: str
    description: str
    category: str
    price: int
    condition: str = "good"
    image_url: Optional[str] = None


class MarketplaceResponse(BaseModel):
    id: int
    institution_id: int
    seller_id: int
    seller_name: Optional[str] = None
    title: str
    description: str
    category: str
    price: int
    condition: str
    status: str
    image_url: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}


# --- Poll Schemas ---
class PollOptionInput(BaseModel):
    text: str


class PollCreate(BaseModel):
    title: str
    question: str
    is_anonymous: bool = False
    expires_at: Optional[str] = None
    options: List[str]


class PollOptionResponse(BaseModel):
    id: int
    text: str
    vote_count: int

    model_config = {"from_attributes": True}


class PollResponse(BaseModel):
    id: int
    institution_id: int
    creator_id: int
    title: str
    question: str
    is_anonymous: bool
    expires_at: Optional[str] = None
    created_at: datetime
    options: List[PollOptionResponse] = []
    user_voted_option_id: Optional[int] = None
    total_votes: Optional[int] = 0

    model_config = {"from_attributes": True}


# --- Notification Schemas ---
class NotificationResponse(BaseModel):
    id: int
    institution_id: int
    user_id: int
    title: str
    message: str
    type: str
    link: Optional[str] = None
    is_read: bool
    created_at: datetime

    model_config = {"from_attributes": True}
