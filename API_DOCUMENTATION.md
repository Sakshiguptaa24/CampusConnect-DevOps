# CampusConnect 3.0 — REST API Specification & Reference

**Base URL (Local):** `http://127.0.0.1:8000`  
**Swagger Interactive UI:** `http://127.0.0.1:8000/docs`  
**ReDoc Reference:** `http://127.0.0.1:8000/redoc`

---

## 1. Authentication & Common Request Headers

Except for public endpoints (such as `/health`, `/api/auth/login`, and `/api/auth/register`), all API requests must supply an HTTP Bearer JWT token in the `Authorization` header:

```http
Authorization: Bearer <jwt_access_token>
X-Tenant-ID: 1
```

### Response Status Codes
- `200 OK`: Request succeeded.
- `201 Created`: Resource successfully created.
- `204 No Content`: Resource successfully deleted.
- `400 Bad Request`: Validation failure, duplicate constraint violation, or time slot conflict.
- `401 Unauthorized`: Missing or invalid Bearer JWT token.
- `403 Forbidden`: Insufficient role privileges or cross-tenant access violation.
- `404 Not Found`: Resource does not exist or belongs to another institution.
- `413 Payload Too Large`: Uploaded file exceeds the 15 MB size limit.

---

## 2. Core Endpoint Index

### System Health & Telemetry
- `GET /health`: Uptime status and software version.
- `GET /ready`: Readiness check asserting database connectivity.
- `GET /metrics`: Prometheus-compatible metric counters and gauges.

---

### Authentication (`/api/auth`)
- `POST /api/auth/register`: Register new student account. Forces `role="student"` to prevent privilege escalation.
  - **Body:** `{"email": "student@apex.edu", "full_name": "Jane Doe", "password": "Password@123", "institution_id": 1, "department": "CSE"}`
- `POST /api/auth/login`: Authenticate with email and password. Returns access token and user metadata.
  - **Body:** `{"email": "student@campusconnect.com", "password": "Student@123"}`
  - **JWT Claims:** Signed with HS256 containing `{"sub": "<user_id>", "email": "<email>", "is_admin": <bool>, "exp": <utc_timestamp>}`. On each request, `get_current_user` loads authoritative `role`, `is_active`, and `institution_id` from the database.
  - **Response:** `{"access_token": "...", "token_type": "bearer", "user": {...}}`
- `GET /api/auth/me`: Retrieve current authenticated profile.
- `PUT /api/auth/me`: Update personal profile (phone, department, full name).

---

### Institutions & Super Admin (`/api/institutions`, `/api/super-admin`)
- `GET /api/institutions`: Public list of active university tenants on the platform.
- `POST /api/institutions`: Onboard a new institution tenant. **Restricted to Super Admin**.
  - **Body:** `{"name": "Metro State University", "slug": "metro", "domain": "metro.edu", "plan": "enterprise"}`
- `GET /api/institutions/{id_or_slug}`: Retrieve tenant branding, theme colors, and module settings.
- `PUT /api/institutions/{institution_id}`: Update institution settings and enabled module flags. **Institution Admin only**.
- `GET /api/super-admin/overview`: Global platform metrics across all universities (institutions count, total users, global events). **Super Admin only**.
- `GET /api/super-admin/institutions`: List all institutions (active and inactive). **Super Admin only**.
- `PATCH /api/super-admin/institutions/{institution_id}/status`: Toggle institution active/suspended status. **Super Admin only**.
- `PATCH /api/super-admin/institutions/{institution_id}/plan`: Update institution subscription plan. **Super Admin only**.
- `GET /api/super-admin/audit-logs`: Retrieve platform-level audit trail. **Super Admin only**.

---

### Campus Events (`/api/events`)
- `GET /api/events`: Search and browse events. Supports `?search=...`, `?category=...`, `?date_from=...`, `?date_to=...`, `?page=1`, `?institution_id=...`.
- `GET /api/events/{id}`: Retrieve detailed event metadata, remaining seats, and registration status.
- `POST /api/events`: Create an event. **Institution Admin only**.
  - **Body:** `{"title": "AI Summit", "date": "2026-12-15", "time": "10:00", "location": "Hall A", "category": "Technical", "capacity": 100}`
- `PUT /api/events/{id}`: Update event details. **Institution Admin only**.
- `DELETE /api/events/{id}`: Soft-delete/deactivate an event. **Institution Admin only**.

---

### Registrations & Waitlists (`/api/registrations`)
- `POST /api/registrations`: Register for an event. Automatically places user on the priority waitlist if capacity is reached.
  - **Body:** `{"event_id": 1}`
  - **Response:** `{"id": 10, "status": "confirmed", "qr_code": "uuid-v4-token", "waitlist_position": null}`
- `DELETE /api/registrations/{event_id}`: Cancel registration. If the cancelled ticket was confirmed, automatically promotes the next waitlisted student and notifies them.
- `GET /api/registrations/my`: Retrieve active registrations, QR codes, and waitlist positions for current student.
- `GET /api/registrations/event/{event_id}/participants`: List registered participants for an event. **Institution Admin only**.
- `GET /api/registrations/{registration_id}/qr`: Generate Base64 QR code image URI for offline pass rendering.

---

### Gate Attendance Verification (`/api/attendance`)
- `POST /api/attendance/verify`: Verify and check in an attendee at the gate. Rejects duplicate check-ins, cancelled tickets, or cross-tenant passes. **Institution Admin only**.
  - **Body:** `{"qr_code": "uuid-token"}`
  - **Response:** `{"valid": true, "status": "attended", "message": "Successfully checked in", "student": {...}}`
- `GET /api/attendance/verify/{qr_code}`: Lookup registration details without marking attendance.
- `GET /api/attendance/stats/{event_id}`: Real-time attendance ratios and turnout velocity. **Institution Admin only**.

---

### Administration & Export (`/api/admin`) & Analytics (`/api/analytics`)
- `GET /api/admin/users`: List users within the administrator's active institution. **Institution Admin only**.
- `PUT /api/admin/users/{user_id}/toggle-active`: Activate or deactivate a student account. Cross-tenant tampering is blocked. **Institution Admin only**.
- `PUT /api/admin/users/{user_id}/toggle-admin`: Promote or demote an administrator within the same institution. **Institution Admin only**.
- `GET /api/admin/events/{event_id}/export/registrations` (alias: `GET /api/admin/events/{event_id}/export-csv`): Generate and stream RFC 4180 compliant CSV registration rosters. **Institution Admin only**.
- `GET /api/admin/events/{event_id}/export/attendees`: Generate and stream RFC 4180 compliant CSV check-in attendee rosters. **Institution Admin only**.
- `GET /api/analytics/dashboard`: Aggregate KPI metrics for the administrator's active institution. **Institution Admin only**.
- `GET /api/analytics/events/{event_id}`: Event-specific registration and turnout breakdown. **Institution Admin only**.
- `GET /api/analytics/categories`: Event distribution by category. **Institution Admin only**.
- `GET /api/analytics/trends`: Registration time-series trend data. **Institution Admin only**.

---

### Campus Feed (`/api/feed`)
- `GET /api/feed`: Retrieve university announcements filtered by category (`Academic`, `Notice`, `Urgent`, `Event`).
- `POST /api/feed`: Publish an official campus announcement. Supports `is_pinned: true`. **Institution Admin only**.
- `POST /api/feed/{announcement_id}/read`: Mark an announcement as read.
- `DELETE /api/feed/{announcement_id}`: Delete an announcement (`204 No Content`). **Institution Admin only**.

---

### Student Clubs & Communities (`/api/clubs`)
- `GET /api/clubs`: Discover student clubs and communities in the institution.
- `POST /api/clubs`: Register a new club.
- `GET /api/clubs/{id}`: Detailed club profile and member count.
- `POST /api/clubs/{id}/join`: Toggle club membership (join / leave). Enforces database unique constraint against duplicate memberships.
- `GET /api/clubs/{id}/posts`: Retrieve discussion feed for a club.
- `POST /api/clubs/{id}/posts`: Post an update to the club's discussion board.

---

### Academic Resources & Notes (`/api/resources`)
- `GET /api/resources`: Filter notes and question papers by department, semester, subject, and type.
- `POST /api/resources/upload-file`: Multipart file upload. Enforces 15 MB limit, extension whitelist, MIME validation, and path traversal defense.
- `POST /api/resources`: Register uploaded file in the university catalog.
- `GET /api/resources/{resource_id}/file`: Authenticated streaming download endpoint via `FileResponse`. Rejects cross-tenant access.
- `POST /api/resources/{resource_id}/download`: Track resource download count.
- `DELETE /api/resources/{resource_id}`: Delete a resource record (`204 No Content`). **Owner or Institution Admin**.

---

### Facilities & Laboratory Bookings (`/api/facilities`)
- `GET /api/facilities`: List reservable labs, auditoriums, and seminar halls.
- `POST /api/facilities`: Register a new facility. **Institution Admin only**.
- `GET /api/facilities/bookings`: List confirmed bookings on the campus calendar.
- `POST /api/facilities/{id}/book`: Reserve a facility. Protected by `_facility_booking_mutex` against concurrent double-booking.
  - **Body:** `{"date": "2026-12-15", "start_time": "14:00", "end_time": "16:00", "purpose": "Robotics Lab"}`
- `DELETE /api/facilities/bookings/{booking_id}`: Cancel a facility booking (`200 OK`, returns `{"status": "cancelled", "booking_id": <id>}`).

---

### Campus Helpdesk (`/api/helpdesk`)
- `GET /api/helpdesk/tickets`: List tickets. Students see their own; Admins see all tickets in their institution.
- `POST /api/helpdesk/tickets`: Open a new support ticket (IT, Hostel, Maintenance, Academics).
- `GET /api/helpdesk/tickets/{id}`: Complete ticket conversation thread.
- `POST /api/helpdesk/tickets/{id}/reply`: Post a reply message to the ticket thread.
- `PATCH /api/helpdesk/tickets/{id}/status`: Update ticket resolution status (`open`, `in_progress`, `resolved`, `closed`). **Institution Admin only**.

---

### Lost & Found (`/api/lost-found`)
- `GET /api/lost-found`: Browse reported lost and found campus belongings with masked contact emails.
- `POST /api/lost-found`: Report a lost or found item with location and date.
- `POST /api/lost-found/{id}/claim`: Submit proof of ownership claim. Automatically triggers notification to the item reporter.
- `PATCH /api/lost-found/{id}/resolve`: Mark item as returned/resolved.

---

### Student Peer Network & Study Groups (`/api/network`)
- `GET /api/network/directory`: Discover student peers and mentors filtered by department and skills.
- `GET /api/network/profile`: Get my peer network profile.
- `PUT /api/network/profile`: Update skills, bio, mentorship availability, and directory visibility.
- `GET /api/network/study-groups`: List collaborative study groups.
- `POST /api/network/study-groups`: Create a study group with a maximum member capacity.
- `POST /api/network/study-groups/{id}/join`: Join or leave a study group. Enforces capacity limits and unique constraints.

---

### Academic Planner (`/api/planner`)
- `GET /api/planner/schedule`: Retrieve personal timetable, assignment deadlines, and exam schedules.
- `POST /api/planner/schedule`: Add an academic schedule item or reminder.
- `DELETE /api/planner/schedule/{id}`: Delete an academic schedule item.

---

### Campus Marketplace (`/api/marketplace`)
- `GET /api/marketplace`: Browse peer-to-peer textbook and electronics listings.
- `POST /api/marketplace`: Post an item for sale (₹0 platform fee).
- `PATCH /api/marketplace/{id}/status`: Update listing status (`available`, `reserved`, `sold`).
- `DELETE /api/marketplace/{id}`: Remove a listing.

---

### Campus Polls (`/api/polls`)
- `GET /api/polls`: Retrieve active campus polls and live voting percentages.
- `POST /api/polls`: Create a poll with defined voting choices.
- `POST /api/polls/{id}/vote`: Cast a vote. Strictly enforces 1 vote per user at the database level (`uq_poll_user_vote`).

---

### Notification Engine (`/api/notifications`)
- `GET /api/notifications`: Retrieve user's personal notifications within their institution.
- `PATCH /api/notifications/{id}/read`: Mark single notification as read.
- `POST /api/notifications/read-all`: Mark all notifications as read.

---

### Universal Search (`/api/search`)
- `GET /api/search?q={term}`: Unified search index scanning events, announcements, clubs, notes, facilities, and marketplace items within the user's institution.

---

### Campus Intelligence Assistant (`/api/intelligence`)
- `POST /api/intelligence/query`: Tenant-aware rule-based RAG assistant synthesizing contextual answers from live campus modules (events, schedule, clubs, resources, facilities, helpdesk, feed).
  - **Body:** `{"query": "What hackathons or workshops are coming up?"}`
  - **Response:** `{"response": "Here are the upcoming campus events for your institution: ...", "intent": "events", "suggestions": ["..."]}`
