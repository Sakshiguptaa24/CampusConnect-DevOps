# CampusConnect 3.0 — ₹0 Free Full-Stack Public Deployment Guide

This guide explains how to deploy the **complete CampusConnect 3.0 multi-tenant application** (React frontend + FastAPI backend + PostgreSQL database + all 15 modules + mobile/tablet/desktop responsive UI) on public HTTPS URLs for **₹0 / $0 without enabling billing, entering payment details, or exposing administrative privileges**.

---

## 1. Streamlit Portal vs. Complete CampusConnect 3.0 Application

| Capability | `streamlit_app.py` (Streamlit Cloud) | Complete Stack (React + FastAPI + Neon Postgres) |
| :--- | :---: | :---: |
| **Events, Registrations, Waitlists & QR Scanner** | Included (Event Hub subset) | Full production module + Axios SPA |
| **14 Additional 3.0 Modules** (Feed, Clubs, Resources, Facilities, Helpdesk, Lost & Found, Network, Planner, Marketplace, Polls, Notifications, Search, AI Assistant, Super Admin) | **Omitted** (Not implemented in Streamlit) | **100% Included** |
| **Multi-Tenant Isolation & `X-Tenant-ID` Guards** | Single-DB demo mode | Full RBAC + row-level tenant isolation |
| **Persistence Across Container Restarts** | Ephemeral SQLite inside container | Durable external **Neon PostgreSQL** |
| **Desktop / Tablet / Phone Responsive UI** | Basic Streamlit layout | Tailored Tailwind responsive SPA + mobile drawer |

> **Recommendation:** Do **not** rely on Streamlit alone if you want to share the complete CampusConnect 3.0 operating system. Use the 3-component ₹0 architecture below.

---

## 2. Simplest ₹0 Public Architecture (Zero Credit Card Required)

| Component | Recommended Free Provider | Credit Card Required? | Role & Configuration |
| :--- | :--- | :---: | :--- |
| **PostgreSQL Database** | **Neon Free Serverless Postgres** | **No** | Durable multi-tenant relational DB (`1 GB` storage, `100 CU-hours/mo`). Scales to zero after 5 min idle and wakes automatically (unlike Render Free Postgres which expires after 30 days). |
| **FastAPI Backend API** | **Render Free Web Service** | **No** | Hosts `backend/` (`uvicorn app.main:app --host 0.0.0.0 --port $PORT`) via [render.yaml](render.yaml) on public HTTPS. |
| **React + Vite Frontend** | **Cloudflare Pages** *(recommended)* or **Vercel Hobby** | **No** | Hosts `frontend/dist` on global HTTPS CDN with `VITE_API_URL` and `VITE_PUBLIC_DEMO_MODE=true`. |

---

## 3. Public Demo Account Security Strategy

### Audit of All 8 Seeded Roles
Local development (`backend/app/core/seed.py`) seeds 8 accounts, including `superadmin@campusconnect.com`, `admin@campusconnect.com`, `admin@metro.edu`, and `faculty@campusconnect.com`. **Running local dev seeding against a public internet database would expose unrestricted Super Admin and destructive Institution Admin accounts.**

### Safeguarded One-Time Public Demo Initializer (`app.core.public_demo_seed`)
For remote Neon PostgreSQL initialization, CampusConnect 3.0 provides a dedicated, non-destructive, idempotent production initializer:

```bash
cd backend
ENVIRONMENT=production \
ENABLE_DEMO_SEED=false \
SECRET_KEY="<your-strong-256-bit-production-secret>" \
DATABASE_URL="<your-neon-postgres-url>" \
python -m app.core.public_demo_seed --confirm-public-demo-init
```

**Built-in Safeguards:**
1. **Production Mode Enforced:** Refuses to run under `ENVIRONMENT=development` or with weak/missing/`known-dev-default` `SECRET_KEY` values (`validate_runtime_security()`).
2. **Explicit Confirmation Flag:** Refuses to execute unless `--confirm-public-demo-init` is supplied.
3. **Zero Unrestricted Super Admin:** Does **not** create `superadmin@campusconnect.com`. Zero Super Admin accounts exist on the public demo.
4. **Locked Internal Admin & Faculty Owners:** `admin@campusconnect.com`, `admin@metro.edu`, and `faculty@campusconnect.com` are created purely as database foreign-key owners for seeded events/notices with **cryptographically random 32-byte unguessable passwords** (`secrets.token_urlsafe(32)`). Anonymous visitors cannot log in as admins to deactivate accounts, delete events, or tamper with platform tenants.
5. **Strictly Non-Destructive & Idempotent:** Never runs `drop_all`, `TRUNCATE`, `DELETE`, or `UPDATE` on existing tables. If any institutions or users already exist, it exits cleanly without modifying any row.

### Publicly Documented Demo Accounts (Tenant-Scoped Non-Admin Only)
Set `VITE_PUBLIC_DEMO_MODE=true` on Cloudflare Pages / Vercel so the login screen exposes **only** non-destructive, tenant-scoped student quick-login buttons (`Apex Student` and `Metro Student`), hiding `Demo Admin`:

| Role | Email | Demo Password | Assigned Institution | Permitted Public Demo Actions |
| :--- | :--- | :--- | :--- | :--- |
| **Student (Apex)** | `student@campusconnect.com` | `Student@123` | Apex Institute (`tenant_id=1`) | Events, QR passes, feed, clubs, resources, facilities, helpdesk, planner, marketplace, polls, search, AI assistant |
| **Club Leader (Apex)** | `sarah.chen@campusconnect.com` | `Student@123` | Apex Institute (`tenant_id=1`) | Club community discussions & standard student workflows (no institution admin privileges) |
| **Student (Peer, Apex)** | `rahul.sharma@campusconnect.com` | `Student@123` | Apex Institute (`tenant_id=1`) | Waitlist testing, peer network, study groups |
| **Student (Metro)** | `student@metro.edu` | `MetroStudent@123` | Metro State (`tenant_id=2`) | Verifies strict cross-tenant isolation against Apex data (`403` / `404` on cross-tenant access) |

*(Self-registration at `/register` enforces `role="student"`, preventing privilege escalation.)*

---

## 4. Free-Hosting & Storage Limitations

1. **Resource Hub Uploaded Files Are Temporary (`backend/uploads/`):**
   - Free persistent S3-compatible object storage without a credit card is not available on standard providers (Cloudflare R2, AWS S3, and GCS require payment/card verification; Render Free containers use an **ephemeral local filesystem**).
   - **Behavior in Public Demo:** Resource catalog entries, download counters, and all 15 modules' relational records persist permanently in **Neon PostgreSQL**, while newly uploaded file attachments stored on Render's local disk are temporary and reset whenever the backend sleeps or restarts. This limitation is explicitly labeled in the Resource Hub UI.
2. **Container Sleep / Cold Starts:**
   - **Render Free Web Service** spins down after **15 minutes** of inactivity; the first request after sleep takes **30–60 seconds** to wake up.
   - **Neon Free Postgres** scales to zero after **5 minutes** of inactivity (~1–3s wake time).
3. **Single-Instance Concurrency Lock:**
   - `_facility_booking_mutex` uses Python `asyncio.Lock`, which protects concurrent slot bookings inside Render's single free process. Multi-instance horizontal scaling requires Redis Redlock.
4. **No Secrets in Frontend Build Output:**
   - The React Vite build consumes only public build-time flags (`VITE_API_URL` and `VITE_PUBLIC_DEMO_MODE`). `DATABASE_URL`, `SECRET_KEY`, and `ADMIN_PASSWORD` remain strictly server-side on Render.

---

## 5. Step-by-Step Deployment Checklist (Wait for Authorization)

### Step A — Create Free PostgreSQL Database (Neon)
1. Sign in to **Neon** with GitHub (no credit card).
2. Create a database project and copy the PostgreSQL URL (`postgresql://...?sslmode=require`). `backend/app/core/database.py` automatically handles `postgresql+asyncpg://` and SSL conversion.
3. Run the safeguarded one-time public demo initializer from `backend/` (setting `ENVIRONMENT=production`, `ENABLE_DEMO_SEED=false`, strong generated `SECRET_KEY`, `DATABASE_URL`, and `--confirm-public-demo-init`).

### Step B — Deploy FastAPI Backend (Render Free Web Service)
1. Sign in to **Render** with GitHub (no credit card).
2. Create a Web Service (or Blueprint from `render.yaml`) with:
   - **Root Directory:** `backend`
   - **Instance Type:** `Free`
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
   - **Health Check Path:** `/health`
3. Set Environment Variables:
   - `ENVIRONMENT=production`
   - `ENABLE_DEMO_SEED=false`
   - `SECRET_KEY=<generated 256-bit key>`
   - `DATABASE_URL=<Neon connection string>`
   - `CORS_ORIGINS=https://<your-frontend-domain>`
4. Verify `https://<your-backend>.onrender.com/health` returns `200 OK`.

### Step C — Deploy React Frontend (Cloudflare Pages or Vercel Hobby)
1. Sign in to **Cloudflare Pages** (recommended) or **Vercel** with GitHub (no credit card).
2. Connect `Sakshiguptaa24/CampusConnect-DevOps`:
   - **Root Directory:** `frontend`
   - **Build Command:** `npm run build`
   - **Build Output Directory:** `dist`
   - **SPA Routing:** Pre-configured via `frontend/public/_redirects` and `frontend/vercel.json`.
3. Set Environment Variables:
   - `VITE_API_URL=https://<your-backend>.onrender.com` *(no trailing slash)*
   - `VITE_PUBLIC_DEMO_MODE=true`
4. Deploy and update `CORS_ORIGINS` on Render to match your exact Cloudflare Pages / Vercel HTTPS origin.
