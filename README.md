# CampusConnect 3.0 🎓⚡
### Multi-Tenant Campus Operating System & Higher Education Platform

[![FastAPI](https://img.shields.io/badge/Backend-FastAPI_0.104+-009688.svg?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![React](https://img.shields.io/badge/Frontend-React_18_TypeScript-61DAFB.svg?logo=react&logoColor=black)](https://react.dev)
[![Vite](https://img.shields.io/badge/Build-Vite_5.4_Code_Split-646CFF.svg?logo=vite&logoColor=white)](https://vitejs.dev)
[![Tailwind CSS](https://img.shields.io/badge/Styling-Tailwind_CSS_v3-38B2AC.svg?logo=tailwind-css&logoColor=white)](https://tailwindcss.com)
[![Database](https://img.shields.io/badge/Database-SQLite_%7C_PostgreSQL-4169E1.svg?logo=postgresql&logoColor=white)](https://www.postgresql.org)
[![Streamlit App](https://img.shields.io/badge/Live_App-Streamlit_Community_Cloud-FF4B4B.svg?logo=streamlit&logoColor=white)](https://share.streamlit.io/deploy?repository=Sakshiguptaa24/CampusConnect-DevOps&branch=main&mainModule=streamlit_app.py)
[![CI/CD Pipeline](https://github.com/Sakshiguptaa24/CampusConnect-DevOps/actions/workflows/ci.yml/badge.svg)](https://github.com/Sakshiguptaa24/CampusConnect-DevOps/actions/workflows/ci.yml)

CampusConnect 3.0 is an enterprise multi-tenant higher education operating system. Beyond smart event management, it unifies campus life across **15 production-ready modules** — including academic schedules, collaborative study groups, facility reservations, peer marketplace, academic resources, club discussions, lost & found, support tickets, and tenant-aware campus AI assistance.

---

## 🌟 15 Production Modules

| # | Module | Description & Capabilities | Target Persona |
| :-: | :--- | :--- | :--- |
| **1** | **Campus Events Hub** | Real-time seat reservation, category filters, automated waitlist promotion, offline-verifiable QR passes, gate attendance scanner, and RFC 4180 CSV export. | All Roles |
| **2** | **Campus Feed** | Official university announcements with priority badges (`Urgent`, `Exam`, `Event`, `Notice`), pinning, and category filtering. | All Roles |
| **3** | **Student Clubs** | Discover technical, cultural, sports, and arts clubs. Join communities, post updates, and engage in threaded discussions. | Students / Club Leads |
| **4** | **Academic Resources** | Multipart upload and download of notes, previous year question papers (PYQs), and syllabi with 15MB streaming limits and MIME validation. | Students / Faculty |
| **5** | **Facilities & Labs** | Multi-purpose reservation system for seminar halls, AI labs, and maker spaces with concurrency collision prevention (`_facility_booking_mutex`). | Students / Staff |
| **6** | **Campus Helpdesk** | Student ticket submission with priorities (`Low`, `Medium`, `High`, `Urgent`), message threads, and administrator resolution workflows. | Students / IT Admins |
| **7** | **Lost & Found** | University-wide lost item reporting, privacy-masked contact emails, and ownership claims with verification details. | Students / Security |
| **8** | **Student Network** | Searchable peer directory by skills, department, and mentor availability; collaborative study groups with member caps. | Students / Mentors |
| **9** | **Academic Planner** | Personal academic schedule manager for lectures, assignment deadlines, exam timetables, and study goals. | Students |
| **10**| **Campus Marketplace**| Peer-to-peer textbook and electronics exchange with ₹0 platform fees, condition ratings, and reservation locks. | Students |
| **11**| **Campus Polls** | Anonymous and verified campus voting with strict database-level 1-vote-per-user enforcement (`uq_poll_user_vote`). | Students / Student Council |
| **12**| **Notification Engine**| Real-time alerts for booking confirmations, ticket resolutions, event waitlist promotions, and ownership claims. | All Roles |
| **13**| **Universal Search** | Cross-module indexed search across events, announcements, clubs, academic notes, facilities, and marketplace items. | All Roles |
| **14**| **Campus Assistant** | Tenant-aware RAG AI assistant answering natural language questions about exams, schedules, and university policies. | Students |
| **15**| **SaaS Super Admin** | Multi-tenant platform console with tenant onboarding, plan management (`Free`, `Standard`, `Enterprise`), and platform analytics. | Platform Super Admins |

---

## 🏛️ Multi-Tenant Architecture & Security

CampusConnect 3.0 employs a **Row-Level Tenant Isolation** architecture with centralized database persistence:
- **Tenant Context Enforcement:** Every request carries an `X-Tenant-ID` header validated against `current_user.institution_id` in `get_tenant_context`. Standard users cannot tamper with headers to access another university's records.
- **IDOR Immunity:** Cross-tenant resource retrieval, CSV attendee exports, user deactivations, and ticket reads are rejected with `403 Forbidden` or `404 Not Found`.
- **Database Integrity:** Foreign keys enforce `ondelete="CASCADE"`. Hard unique constraints protect poll voting (`uq_poll_user_vote`), club memberships (`uq_club_user_member`), and study groups (`uq_study_group_member`).
- **Concurrency Mutex:** Time-slot overlap detection during facility booking is guarded by `_facility_booking_mutex` (`asyncio.Lock`), preventing parallel race-condition overbooking.

---

## 🚀 Quick Start (Local Setup for ₹0)

### 1. Prerequisites
- **Python 3.11+** installed
- **Node.js 20+** & **npm** installed
- Git installed

### 2. Backend Setup
```bash
# Navigate to backend directory
cd backend

# Create virtual environment (optional but recommended)
python -m venv venv
# Windows:
.\venv\Scripts\activate
# Linux/macOS:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Start FastAPI server with live reload (default port: 8000)
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```
*Note on Database Initialization & Seeding:*
- In **`ENVIRONMENT=development`** (default), `ENABLE_DEMO_SEED` defaults to `true`. On first startup with an empty database, `create_all_tables()` creates the schema and `seed_database()` idempotently seeds demo data for Apex Institute (`id=1`) and Metro State University (`id=2`). If any institutions or users already exist, seeding is skipped so existing data is never overwritten.
- In **`ENVIRONMENT=production`**, `ENABLE_DEMO_SEED` defaults to `false` (and explicitly setting `ENABLE_DEMO_SEED=true` is rejected at startup), and the server refuses to start unless `SECRET_KEY` is set to a strong non-default secret (at least 16 characters; generate a 256-bit key with `openssl rand -hex 32` or `python -c "import secrets; print(secrets.token_urlsafe(48))"`).

### 3. Frontend Setup
In a new terminal window:
```bash
# Navigate to frontend directory
cd frontend

# Install Node dependencies
npm install

# Start Vite development server (default port: 5173)
npm run dev -- --host 127.0.0.1 --port 5173
```

### 4. Interactive URLs & Public ₹0 Deployment
- **Web Application:** [http://127.0.0.1:5173](http://127.0.0.1:5173)
- **FastAPI Interactive Docs (Swagger):** [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)
- **ReDoc API Reference:** [http://127.0.0.1:8000/redoc](http://127.0.0.1:8000/redoc)
- **Health Check:** [http://127.0.0.1:8000/health](http://127.0.0.1:8000/health)
- **Prometheus Telemetry:** [http://127.0.0.1:8000/metrics](http://127.0.0.1:8000/metrics)
- **Public ₹0 Full-Stack Hosting Guide:** See [DEPLOYMENT_FREE.md](DEPLOYMENT_FREE.md) for deploying the complete 15-module React + FastAPI + Neon PostgreSQL stack on mobile/tablet/desktop with zero credit card required. *(Note: `streamlit_app.py` provides only the legacy Event Hub subset, not the complete 15-module platform.)*

---

## 🔑 Pre-Seeded Development Demo Accounts

All accounts are pre-seeded for demonstration and local testing only:

| Role | Email | Password | Institution | Demonstration Focus |
| :--- | :--- | :--- | :--- | :--- |
| **Super Admin** | `superadmin@campusconnect.com` | `SuperAdmin@123` | Global / All | Multi-tenant console, platform KPIs, tenant onboarding |
| **Institution Admin** | `admin@campusconnect.com` | `Admin@123` | Apex Institute (`tenant_id=1`) | Campus administration, event CRUD, QR scanner, CSV export |
| **Institution Admin 2** | `admin@metro.edu` | `MetroAdmin@123` | Metro State (`tenant_id=2`) | Second university admin, verifies tenant isolation |
| **Faculty** | `faculty@campusconnect.com` | `Faculty@123` | Apex Institute (`tenant_id=1`) | Academic resources and study group oversight |
| **Student** | `student@campusconnect.com` | `Student@123` | Apex Institute (`tenant_id=1`) | Core student workflows, event registration, QR pass |
| **Club Admin** | `sarah.chen@campusconnect.com` | `Student@123` | Apex Institute (`tenant_id=1`) | Club discussions, community moderation |
| **Student (Peer)** | `rahul.sharma@campusconnect.com` | `Student@123` | Apex Institute (`tenant_id=1`) | Waitlist promotion, peer networking, and study groups |
| **Student (Metro)** | `student@metro.edu` | `MetroStudent@123` | Metro State (`tenant_id=2`) | Cross-tenant student persona |

*(Tip: On the `/login` screen, quick-fill buttons are provided for the primary **Student** and **Admin** demo accounts; all other seeded accounts can be entered manually.)*

---

## 🧪 Comprehensive Test Suites

Run the complete verification test harness from the root directory:

```bash
# 1. Frontend TypeScript Validation (Zero errors)
cd frontend
npx tsc --noEmit

# 2. Frontend Production Bundling (133 kB core bundle)
npm run build

# 3. Complete Backend Test Suite (34 isolated pytest tests covering unit, API, security, multi-tenancy, E2E, config & persistence)
cd ../backend
python -m pytest tests/ -v --tb=short

# 4. Backend Linting & Formatting (matches GitHub Actions CI)
ruff check app/
ruff format app/ --check
```

---

## 📁 Repository Structure

```
CampusConnect-devops/
├── streamlit_app.py               # Mobile-friendly Streamlit app for Community Cloud
├── requirements.txt               # Root Python dependencies for Streamlit Cloud
├── .env.example                   # Environment configuration template
├── render.yaml                    # Render Free Web Service Blueprint for FastAPI backend
├── DEPLOYMENT_FREE.md             # ₹0 Full-Stack Deployment Guide (React + FastAPI + Neon Postgres)
├── README.md                      # Primary project overview (CampusConnect 3.0)
├── ARCHITECTURE.md                # System design & multi-tenant architecture
├── API_DOCUMENTATION.md           # OpenAPI REST endpoint reference
├── DEMO_GUIDE.md                  # Comprehensive evaluation & demonstration guide
├── FINAL_ACCEPTANCE_REPORT.md     # QA acceptance test evidence
├── RELEASE_READINESS_REPORT.md    # Release audit and deployment checklist
├── docs/                          # Legacy v1.0 documentation (historical reference only)
├── backend/
│   ├── app/
│   │   ├── api/routes/            # 21 REST Route Controllers
│   │   ├── core/                  # Security, Config Validation, DB Engine, Seed Data
│   │   ├── models/                # 15 SQLAlchemy Database Models
│   │   ├── schemas/               # Pydantic Request/Response Models
│   │   ├── services/              # Business Logic (Waitlist, Events, Attendance)
│   │   └── main.py                # FastAPI App, Lifespan, CORS, Metrics
│   ├── tests/                     # Pytest Unit/Integration & Live E2E Test Suites
│   └── requirements.txt           # Backend Python Dependencies
├── frontend/
│   ├── src/
│   │   ├── components/            # Layouts & Shared Reusable UI
│   │   ├── contexts/              # AuthContext (JWT & Tenant Switching)
│   │   ├── pages/                 # 26 Lazy-Loaded Portal Pages
│   │   ├── lib/                   # Axios API Client with Auto-Headers
│   │   └── App.tsx                # Dynamic Route Registry & Role Guards
│   ├── package.json               # Frontend Node.js Dependencies
│   └── vite.config.ts             # Vite Configuration & Vendor Chunking
├── docker/                        # Nginx Reverse Proxy Configuration
├── monitoring/                    # Prometheus & Grafana Dashboards
└── .github/workflows/ci.yml       # GitHub Actions CI Workflow
```

---

## 📄 License
No open-source license has been selected for this repository yet. All rights remain reserved by the repository author until an explicit `LICENSE` file is added.
