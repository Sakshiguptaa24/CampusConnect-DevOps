# CampusConnect 3.0 — Evaluation & Demonstration Guide

This guide walks through live evaluation of **CampusConnect 3.0 Multi-Tenant Campus Operating System** for project owners, evaluators, and stakeholders.

---

## 🔑 Pre-Seeded Development Demo Accounts

> **SECURITY NOTICE:** All credentials listed below are pre-seeded for local evaluation and testing only. Never use these credentials in production environments.

| Persona / Role | Email | Password | Assigned Institution | Evaluation Focus |
| :--- | :--- | :--- | :--- | :--- |
| **Super Admin** | `superadmin@campusconnect.com` | `SuperAdmin@123` | Global SaaS / All | Multi-tenant SaaS management, tenant onboarding, platform KPIs |
| **Institution Admin** | `admin@campusconnect.com` | `Admin@123` | Apex Institute of Technology (`tenant_id=1`) | Campus operations, event management, QR check-in, CSV export |
| **Institution Admin 2** | `admin@metro.edu` | `MetroAdmin@123` | Metro State University (`tenant_id=2`) | Second college admin, verifies strict cross-tenant isolation |
| **Faculty** | `faculty@campusconnect.com` | `Faculty@123` | Apex Institute of Technology (`tenant_id=1`) | Academic resources and study group oversight |
| **Student** | `student@campusconnect.com` | `Student@123` | Apex Institute of Technology (`tenant_id=1`) | Primary student experience, event registration, QR pass, planner |
| **Club Leader** | `sarah.chen@campusconnect.com` | `Student@123` | Apex Institute of Technology (`tenant_id=1`) | Club management, community discussions |
| **Student (Peer)** | `rahul.sharma@campusconnect.com` | `Student@123` | Apex Institute of Technology (`tenant_id=1`) | Waitlist promotion, peer networking, and study groups |
| **Student (Metro)** | `student@metro.edu` | `MetroStudent@123` | Metro State University (`tenant_id=2`) | Second college student, verifies distinct tenant data |

*(Tip: On the `/login` screen, quick-fill buttons are provided for the primary **Student** and **Admin** demo accounts; all other seeded accounts can be entered manually.)*

---

## 🎯 Step-by-Step Evaluation Journeys

### Journey 1: Student Experience (Alex Johnson — Apex Institute)

1. **Sign In:**
   - Open [http://127.0.0.1:5173/login](http://127.0.0.1:5173/login).
   - Click the **Student Demo** button (or enter `student@campusconnect.com` / `Student@123`) and click **Sign In**.
   - Notice the header displays `"Alex"`, the purple avatar with initial `"A"`, and a `"student"` role badge.
2. **Event Registration & QR Pass:**
   - Navigate to `/events`.
   - Click on an active event (e.g. **AI & Cloud Tech Summit**).
   - Click **Register for Event**.
   - Navigate to `/my-registrations`: notice your active registration card with status **Confirmed**.
   - Click **View Pass**: inspect the scannable QR ticket with unique token identifier.
3. **Collaborative Modules:**
   - **Campus Feed (`/feed`):** Read university notices; filter by `Academic` or `Urgent`.
   - **Clubs (`/clubs`):** Browse student clubs. Click **Join Club** on Robotics Club; notice the member count increments and your status updates to **Member**.
   - **Resources Hub (`/resources`):** Search for `"Operating Systems"` or `"Computer Science"`. Click **Download** on a syllabus or lecture note to verify file streaming.
   - **Facility Booking (`/facilities`):** Click **Book Facility** on Turing Lab. Pick a future date and time slot. Click **Confirm Reservation**; notice instant confirmation and real-time notification alert.
   - **Academic Planner (`/planner`):** View your timetable; click **Add Item** to insert a study goal or exam reminder.
   - **Campus Polls (`/polls`):** Review active polls and click to cast your vote. Notice the voting percentage updates immediately. Try voting again to observe the duplicate vote prevention guard!
   - **Campus AI Assistant:** Click the **AI Assistant** button in the navbar or hero. Ask: `"What hackathons or workshops are scheduled?"` Notice the assistant responds with your college's schedule.

---

### Journey 2: Campus Administrator (Dr. Vance — Apex Institute)

1. **Sign In:**
   - Sign out and log in as `admin@campusconnect.com` / `Admin@123`.
   - Notice the header badge shows `"institution_admin"` with an **Admin Console** button (`Shield` icon).
2. **Admin Console (`/admin`):**
   - Click **Admin** in the navbar to open the admin dashboard.
   - Inspect live metrics: Total Events, Registered Students, Turnout Ratio, and Category Breakdowns.
3. **Event Management (`/admin/events`):**
   - Click **Create Event**.
   - Enter title, date, time, venue, and a small capacity (e.g. `1`). Click **Publish Event**.
4. **Attendance QR Check-In (`/admin/attendance`):**
   - Use the QR attendance verification tool to simulate checking in an attendee at the gate.
   - Try scanning an invalid QR code or a code from another institution to observe the anti-tamper rejection.
5. **CSV Roster Export:**
   - In `/admin/events`, click **Export CSV** on any event.
   - Inspect the downloaded RFC 4180 CSV file containing verified participant names, emails, and ticket statuses.
6. **Support Ticket Resolution (`/helpdesk`):**
   - Open `/helpdesk`. Notice you have visibility into all support tickets submitted within Apex Institute.
   - Open a ticket, type an administrator response, and update status to **Resolved**.

---

### Journey 3: Multi-Tenancy & Cross-Tenant Boundary Verification

1. **Sign In as Metro State Administrator:**
   - Sign out and log in as `admin@metro.edu` / `MetroAdmin@123`.
   - Notice the active institution displays **Metro State University** (`tenant_id=2`) with cyan accents.
2. **Verify Tenant Isolation:**
   - Open `/admin/events`: Notice only Metro State events appear. Apex Institute events are completely hidden!
   - Open `/admin/users`: Notice only Metro State students appear (`Maya Lin`). Apex students are completely inaccessible.
   - Open `/feed`: Notice only Metro State announcements appear.
3. **Cross-Tenant Attack Simulation:**
   - An administrator or student from Metro State cannot read Apex Institute tickets, export Apex attendee CSVs, or book Apex facilities. The API rejects cross-tenant requests with `403 Forbidden` or `404 Not Found`.

---

### Journey 4: Platform Super Administrator (Platform Executive)

1. **Sign In:**
   - Sign out and log in as `superadmin@campusconnect.com` / `SuperAdmin@123`.
   - Notice the header renders a red **SaaS Console** button (`Building` icon).
2. **Super Admin Console (`/super-admin`):**
   - Click **SaaS Console**.
   - Inspect platform-wide telemetry across all connected universities: Total Institutions, Total Users, Platform-wide Events.
   - View the active tenant institution roster (Apex Institute of Technology, Metro State University).
   - Test the **Onboard Institution** form to provision a new university tenant.
