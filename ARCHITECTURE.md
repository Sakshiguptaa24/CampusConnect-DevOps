# CampusConnect 3.0 — Architecture & System Design Specification

This document provides the technical architecture, data model, security boundaries, and concurrency strategies powering **CampusConnect 3.0 Multi-Tenant Campus Operating System**.

---

## 1. High-Level Architectural Overview

CampusConnect 3.0 is built on a modern decoupled architecture:
1. **Frontend Presentation Layer:** React 18 + TypeScript + Vite with Tailwind CSS. Utilizes dynamic `React.lazy()` route splitting, long-term vendor chunk caching, and centralized Axios interceptors for automatic JWT and `X-Tenant-ID` transmission.
2. **Application & API Layer:** Python 3.11 + FastAPI with asynchronous SQLAlchemy 2.0. Operates as an event-driven REST API server handling request validation (Pydantic v2), authentication (Jose/JWT), and concurrency synchronization.
3. **Data Persistence Layer:** Multi-tenant relational schema supported on SQLite (local dev) and PostgreSQL (production).
4. **Telemetry & Observability:** Real-time Prometheus metrics exporter (`/metrics`) instrumenting HTTP request latencies, status codes, active sessions, and event registration throughput.

```mermaid
flowchart TD
    subgraph ClientLayer ["Client Presentation Layer (Port 5173)"]
        Browser["Web Browser (Desktop & Mobile)"]
        ReactApp["React 18 + Vite (Tailwind CSS, Lucide, Recharts)"]
        AxiosClient["Axios Interceptor (Auth Token + X-Tenant-ID)"]
        Browser --> ReactApp
        ReactApp --> AxiosClient
    end

    subgraph APILayer ["FastAPI Gateway & Micro-Services (Port 8000)"]
        Router["FastAPI Application Router"]
        TenantGuard["get_tenant_context (Tenant Isolation Guard)"]
        AuthZ["Role-Based Security Guard (RBAC)"]
        MutexLock["_facility_booking_mutex (Concurrency Lock)"]
        
        AxiosClient -- "JSON / Bearer Token" --> Router
        Router --> TenantGuard
        TenantGuard --> AuthZ
        AuthZ --> MutexLock
    end

    subgraph ServiceLayer ["Domain Services & Business Logic"]
        EventSvc["Event & Waitlist Service"]
        AttendanceSvc["QR Verification Service"]
        AnalyticsSvc["Turnout & Metrics Service"]
        FilePipeline["Secure File Upload Pipeline"]
        NotifEngine["Workflow Notification Engine"]
        AISvc["Campus Intelligence Assistant (RAG)"]
        
        MutexLock --> EventSvc
        MutexLock --> AttendanceSvc
        MutexLock --> AnalyticsSvc
        MutexLock --> FilePipeline
        MutexLock --> NotifEngine
        MutexLock --> AISvc
    end

    subgraph StorageLayer ["Data & Persistence Layer"]
        DB[(Relational DB: SQLite / PostgreSQL)]
        DiskStore[("Private Tenant File Storage (/uploads/tenant_id/)")]
        
        EventSvc --> DB
        AttendanceSvc --> DB
        AnalyticsSvc --> DB
        NotifEngine --> DB
        FilePipeline --> DiskStore
        FilePipeline --> DB
    end
```

---

## 2. Multi-Tenant Data Architecture

CampusConnect 3.0 utilizes a **Shared Database, Shared Schema with Row-Level Tenant Partitioning** pattern:

### 1. Tenant Partition Key
Every domain entity model stores an `institution_id` foreign key referencing the `institutions` table:
```python
institution_id = Column(
    Integer, 
    ForeignKey("institutions.id", ondelete="CASCADE"), 
    nullable=False, 
    index=True
)
```

### 2. Tenant Gating Enforcement
When an HTTP request enters the API, `get_tenant_context` performs strict boundary validation:
- If user has `role == "super_admin"`, they can switch tenant context arbitrarily or inspect global data.
- For all other roles (`institution_admin`, `faculty`, `club_admin`, `student`), the user's assigned `current_user.institution_id` is the strict source of truth. If a client attempts to supply a mismatched `X-Tenant-ID` header, the request is immediately rejected with `403 Forbidden`.

### 3. Cascading Deletion
Foreign key constraints explicitly specify `ondelete="CASCADE"`. If a tenant institution is deactivated or offboarded, all its events, registrations, announcements, study groups, tickets, and notifications are cleanly purged without leaving orphan records.

### 4. JWT Signing, Secret Validation & Environment Policy
1. **Validated Configuration (`backend/app/core/config.py`):**
   - `Settings` enforces an explicit `ENVIRONMENT` mode (`development`, `dev`, `local`, `test`, `testing`, `staging`, `production`, `prod`).
   - In `production`, startup is refused (`ValueError`) if `SECRET_KEY` is missing, empty, shorter than 16 characters, or matches any known development/template default.
   - `create_access_token()` and `verify_token()` in `backend/app/core/security.py` both call `settings.get_validated_secret_key()` so JWT signing and verification share the same validated configuration.
   - JWT payloads encode `{"sub": "<user_id>", "email": "<email>", "is_admin": <bool>, "exp": <utc_timestamp>}`; `get_current_user` loads `role`, `is_active`, and `institution_id` authoritatively from the database on each request.
2. **Configurable Demo Seeding (`ENABLE_DEMO_SEED`):**
   - In `development`, `ENABLE_DEMO_SEED` defaults to `true` for first-run local evaluation, skipping execution cleanly if any institutions or users already exist.
   - In `production`, `ENABLE_DEMO_SEED` defaults to `false`, and explicitly setting `ENABLE_DEMO_SEED=true` is rejected at startup.

---

## 3. Concurrency & Race-Condition Safety

High-concurrency university workflows (e.g. popular hackathon registrations, seminar hall reservations) require multi-layered concurrency protection:

```mermaid
sequenceDiagram
    autonumber
    actor User1 as Student 1 (Booking)
    actor User2 as Student 2 (Conflicting Booking)
    participant Mutex as _facility_booking_mutex (asyncio.Lock)
    participant DB as Database Engine

    par Parallel Requests
        User1->>Mutex: Acquire Mutex Lock
        User2->>Mutex: Wait for Mutex Lock
    end

    Note over Mutex, DB: Student 1 acquires lock first
    Mutex->>DB: Query Conflicting Bookings in Slot
    DB-->>Mutex: No Conflicts Found
    Mutex->>DB: INSERT INTO facility_bookings
    DB-->>Mutex: Booking Committed (ID: 15)
    Mutex-->>User1: 201 Created (Booking Confirmed)
    
    Note over Mutex, DB: Student 2 enters critical section
    Mutex->>DB: Query Conflicting Bookings in Slot
    DB-->>Mutex: Conflict Found with Booking 15!
    Mutex-->>User2: 400 Bad Request ("Time slot conflict...")
```

1. **Facility Booking Mutex:**
   - Evaluated within an `asyncio.Lock()` critical section (`_facility_booking_mutex`).
   - Prevents overlapping intervals (`start_time < b.end_time AND end_time > b.start_time`) from race conditions.
2. **Database-Level Unique Constraints:**
   - **`uq_poll_user_vote` (`poll_votes`):** Disallows multiple votes by the same user on the same poll at the SQL storage engine level.
   - **`uq_club_user_member` (`club_members`):** Disallows duplicate memberships in the same club.
   - **`uq_study_group_member` (`study_group_members`):** Disallows duplicate join entries in study groups.
   - **`uq_active_registration` (`registrations`):** Disallows duplicate active registrations for the same event.
3. **Automated Waitlist Promotion:**
   - Handled inside atomic transactions. When an attendee cancels, `event.registered_count` is adjusted and the next waitlisted user (`ORDER BY waitlist_position ASC LIMIT 1`) is promoted to `confirmed`.

---

## 4. Role-Based Access Control (RBAC) Hierarchy

| Role Hierarchy | Permissions & Scope | Accessible Endpoints |
| :--- | :--- | :--- |
| **`super_admin`** | Platform-level super administrator. Global visibility across all tenant institutions, license plans, and system overviews. | `/api/super-admin/*`, `/api/institutions` (Create), and all tenant endpoints |
| **`institution_admin`**| Campus administrator. Full management of events, user accounts, announcements, support tickets, and QR scanner within their university. | `/api/admin/*`, `/api/events` (Create/Update/Delete), `/api/attendance/verify`, `/api/feed` (Create) |
| **`faculty`** | Academic faculty. Manage course notes, moderate study groups, and review academic resources. | `/api/resources/*`, `/api/network/study-groups/*` |
| **`club_admin`** | Student leader. Create club announcements, moderate discussion boards, and manage club memberships. | `/api/clubs/{id}/posts`, `/api/clubs/*` |
| **`student`** | Standard student user. Register for events, download notes, book labs, open helpdesk tickets, join study groups, and vote in polls. | All standard student module endpoints |

---

## 5. Secure File Upload & Download Pipeline

Academic resources (lecture notes, syllabi, previous year questions) are handled through a dedicated secure file pipeline:

1. **Streaming Size Limit:** Files are read in memory chunks; exceeding `15 MB` (`MAX_FILE_SIZE = 15 * 1024 * 1024`) immediately raises `413 Request Entity Too Large`.
2. **Extension Whitelist:** Only `.pdf`, `.docx`, `.pptx`, `.txt`, `.zip`, `.png`, `.jpg`, `.jpeg` are accepted. Shell scripts (`.sh`), executables (`.exe`), and server scripts (`.py`, `.php`) are rejected with `400 Bad Request`.
3. **MIME Verification:** Validates `content_type` headers against registered document formats.
4. **Path Traversal Defense:** Filenames are sanitized via `re.sub(r'[^a-zA-Z0-9_.-]', '_', os.path.basename(filename))` prepended with a random `uuid.uuid4().hex[:12]` prefix. Files are saved under `backend/uploads/tenant_{id}/`. The absolute path is validated against the base directory using `os.path.abspath`.
5. **Private Authenticated Downloads:** Files are never exposed via public static directory mounts. Students must authenticate, and `GET /api/resources/{id}/file` asserts that the resource belongs to the student's active tenant before streaming via `FileResponse`.

---

## 6. Genuinely Implemented vs. Simulated Capabilities

To ensure complete architectural transparency, the table below outlines which features are genuinely implemented and which are architecturally modeled or simulated:

| Architectural Component | Implementation Status | Implementation Details |
| :--- | :---: | :--- |
| **Multi-Tenant Row Isolation** | **GENUINE (100%)** | Real SQL schema with `institution_id` indexes and `get_tenant_context` security middleware. |
| **QR Code Gate Check-In** | **GENUINE (100%)** | Generates real RFC-compliant QR codes (Base64 data URI); decodes and verifies against database records with duplicate entry prevention. |
| **Waitlist Auto-Promotion** | **GENUINE (100%)** | Real transactional priority queue promoting waitlisted registrations upon attendee cancellation. |
| **Database Unique Constraints** | **GENUINE (100%)** | Real SQLite / PostgreSQL unique constraints catching collisions via `IntegrityError`. |
| **File Upload Pipeline** | **GENUINE (100%)** | Real disk storage under `backend/uploads/` with MIME checks and streaming download responses. |
| **Frontend Code Splitting** | **GENUINE (100%)** | Real `React.lazy()` chunking with Vite Rollup vendor separation (133 kB core bundle). |
| **Campus AI Assistant** | **DETERMINISTIC RAG (₹0)** | Performs structured semantic search and contextual RAG synthesis from the active tenant's real event schedule and campus notices, operating locally at ₹0 cost without paid external LLM billing. |
| **Concurrency Locking** | **LOCAL MUTEX (₹0)** | Uses Python `asyncio.Lock` for zero-cost single-instance local safety; production multi-pod scaling would connect to a Redis Redlock instance. |
| **Distributed Metrics** | **STANDALONE EXPORTER (₹0)** | Native `/metrics` endpoint exports Prometheus telemetry directly from FastAPI memory counters. |
