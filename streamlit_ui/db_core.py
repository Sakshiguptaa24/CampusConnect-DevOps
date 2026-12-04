import asyncio
import os
import re
import sys
import tempfile
from PIL import Image
import qrcode
from sqlalchemy import event, func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool
import streamlit as st

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BACKEND_DIR = os.path.join(BASE_DIR, "backend")
ASSETS_DIR = os.path.join(BASE_DIR, "assets")
EVENTS_ASSETS_DIR = os.path.join(ASSETS_DIR, "events")
TEMP_UPLOAD_DIR = os.path.join(tempfile.gettempdir(), "campusconnect_streamlit_uploads")
STREAMLIT_DB_PATH = os.path.join(tempfile.gettempdir(), "campusconnect_streamlit_eventhub.db")

if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

# Always bind Streamlit demo persistence strictly to isolated temporary SQLite
# so it never touches backend/campusconnect.db or any external production DB.
os.environ["DATABASE_URL"] = f"sqlite+aiosqlite:///{STREAMLIT_DB_PATH}"
try:
    os.makedirs(TEMP_UPLOAD_DIR, exist_ok=True)
except OSError:
    pass

from app.core.database import Base  # noqa: E402
from app.core.security import get_password_hash, verify_password  # noqa: E402
from app.core.seed import _seed_demo_entities  # noqa: E402
from app.models.club import Club, ClubMember, ClubPost  # noqa: E402
from app.models.event import Event  # noqa: E402
from app.models.facility import Facility, FacilityBooking  # noqa: E402
from app.models.feed import Announcement, AnnouncementComment, AnnouncementReaction, AnnouncementRead  # noqa: E402
from app.models.helpdesk import HelpdeskTicket, TicketMessage  # noqa: E402
from app.models.institution import AuditLog, Institution  # noqa: E402
from app.models.lost_found import LostFoundClaim, LostFoundItem  # noqa: E402
from app.models.marketplace import MarketplaceListing  # noqa: E402
from app.models.notification import Notification  # noqa: E402
from app.models.planner import AcademicSchedule  # noqa: E402
from app.models.poll import CampusPoll, PollOption, PollVote  # noqa: E402
from app.models.registration import Registration  # noqa: E402
from app.models.resource import AcademicResource  # noqa: E402
from app.models.student_network import StudentProfile, StudyGroup, StudyGroupMember  # noqa: E402
from app.models.user import User  # noqa: E402
from app.services import analytics_service, attendance_service, event_service, registration_service  # noqa: E402
from app.utils.csv_export import export_attendees_csv, export_registrations_csv  # noqa: E402

# Use NullPool for Streamlit so each asyncio.run() opens & closes clean SQLite connections
# without cross-loop Future errors, with FK & busy_timeout pragmas enforced.
streamlit_engine = create_async_engine(
    f"sqlite+aiosqlite:///{STREAMLIT_DB_PATH}",
    echo=False,
    poolclass=NullPool,
    connect_args={"check_same_thread": False, "timeout": 15},
)


@event.listens_for(streamlit_engine.sync_engine, "connect")
def _on_sqlite_connect(dbapi_conn, _connection_record):
    cursor = dbapi_conn.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.execute("PRAGMA busy_timeout=5000")
    cursor.close()


async_session_maker = async_sessionmaker(streamlit_engine, class_=AsyncSession, expire_on_commit=False)

_facility_lock = asyncio.Lock()


def run_async(coro):
    """Execute an async coroutine safely inside Streamlit's worker thread."""
    return asyncio.run(coro)


def normalize_hhmm(raw_val: str) -> str | None:
    """Validate strict 24-hour HH:MM strings so interval comparisons are exact."""
    val = (raw_val or "").strip()
    if not re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", val):
        return None
    return val


@st.cache_resource
def initialize_database() -> bool:
    """Create schema once and idempotently seed safe non-admin demo accounts & multi-tenant campus data."""

    async def _init():
        from sqlalchemy import inspect, text
        import app.models  # noqa: F401

        def _sync_schema(sync_conn):
            Base.metadata.create_all(sync_conn)
            inspector = inspect(sync_conn)
            if "academic_schedules" in inspector.get_table_names():
                cols = {col["name"] for col in inspector.get_columns("academic_schedules")}
                if "is_completed" not in cols:
                    sync_conn.execute(text("ALTER TABLE academic_schedules ADD COLUMN is_completed BOOLEAN NOT NULL DEFAULT 0"))

        async with streamlit_engine.begin() as conn:
            await conn.run_sync(_sync_schema)

        async with async_session_maker() as db:
            user_count = (await db.execute(select(func.count(User.id)))).scalar() or 0
            if user_count == 0:
                await _seed_demo_entities(
                    db,
                    include_super_admin=False,
                    use_random_privileged_passwords=True,
                )

    run_async(_init())
    return True


def ensure_database_ready() -> None:
    """Recover transparently if temporary SQLite file vanished between runs."""
    if not os.path.exists(STREAMLIT_DB_PATH):
        initialize_database.clear()
        initialize_database()


def login_session(user_dict: dict) -> None:
    """Reset any prior user state and establish a clean authenticated session."""
    for key in ("assistant_history", "selected_event_id", "spotlight_idx"):
        st.session_state.pop(key, None)
    st.session_state.authenticated = True
    st.session_state.user = user_dict
    st.session_state.role = "admin" if user_dict.get("is_admin") else "student"
    st.session_state.nav_module = "📊 Dashboard"


def logout_session() -> None:
    """Clear all user-specific session keys cleanly."""
    for key in list(st.session_state.keys()):
        if key in ("authenticated", "user", "role", "nav_module", "selected_event_id", "spotlight_idx", "assistant_history") or key.startswith(
            ("adm_", "confirm_")
        ):
            st.session_state.pop(key, None)
    st.session_state.authenticated = False
    st.session_state.user = None
    st.session_state.role = None
    st.session_state.nav_module = "📊 Dashboard"
    st.session_state.selected_event_id = None


def resolve_event_image(title: str, category: str = "") -> str:
    """Map event titles/categories cleanly to optimized local dark-theme WebP artwork."""
    t = (title or "").lower()
    c = (category or "").lower()
    if "ai" in t or "cloud" in t or "summit" in t:
        fname = "ai_cloud_summit.webp"
    elif "hackathon" in t or "code" in t or "hack" in t:
        fname = "campus_hackathon.webp"
    elif "cultural" in t or "resonance" in t or "fest" in t or "cultural" in c:
        fname = "cultural_fest.webp"
    elif "design" in t or "ui/ux" in t or "figma" in t or "workshop" in c:
        fname = "design_masterclass.webp"
    elif "robot" in t or "autonomous" in t or "expo" in t:
        fname = "robotics_expo.webp"
    else:
        fname = "campus_default.webp"
    path = os.path.join(EVENTS_ASSETS_DIR, fname)
    if not os.path.exists(path):
        return os.path.join(EVENTS_ASSETS_DIR, "campus_default.webp")
    return path


def get_logo_path() -> str:
    return os.path.join(ASSETS_DIR, "campusconnect_logo.webp")


def make_qr_image(payload: str) -> Image.Image:
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=9,
        border=3,
    )
    qr.add_data(payload)
    qr.make(fit=True)
    return qr.make_image(fill_color="#0F172A", back_color="#F8FAFC").convert("RGB")


def navigate_to(module_name: str, selected_event_id: int | None = None) -> None:
    st.session_state.nav_module = module_name
    st.session_state.selected_event_id = selected_event_id
    st.rerun()


async def create_notification(
    db,
    *,
    institution_id: int,
    user_id: int,
    title: str,
    message: str,
    notif_type: str = "info",
    link: str = "/",
) -> None:
    db.add(
        Notification(
            institution_id=institution_id,
            user_id=user_id,
            title=title,
            message=message,
            type=notif_type,
            link=link,
        )
    )


async def run_campus_assistant_query(db, *, tenant_id: int, user_id: int, query: str) -> tuple[str, list[str]]:
    """Tenant-aware deterministic assistant backed by live database tables (zero paid external LLM API)."""
    q = (query or "").lower().strip()
    suggestions = [
        "What events are coming up?",
        "Show my registered passes & tickets",
        "Check my schedule & deadlines",
        "Which student clubs can I join?",
        "Find study notes & resources",
        "How do I book a lab or seminar hall?",
    ]

    if any(k in q for k in ("pass", "ticket", "qr", "my registration")):
        regs = await registration_service.get_user_registrations(db, user_id=user_id)
        active = [r for r in regs if r["status"] != "cancelled"]
        if not active:
            return "You have no active event passes yet. Open **Campus Events** to reserve a seat or join a waitlist.", suggestions
        lines = ["Here are your active event registrations:\n"]
        for r in active[:6]:
            wl = f" (Waitlist #{r['waitlist_position']})" if r.get("waitlist_position") else ""
            lines.append(f"- **{r['event_title']}** — `{r['status'].upper()}{wl}` on `{r['event_date']}` at `{r['event_location']}`")
        return "\n".join(lines), suggestions

    if any(k in q for k in ("event", "hackathon", "workshop", "fest", "summit", "robotics")):
        evs = (
            await db.execute(
                select(Event)
                .where(Event.is_active == True, (Event.institution_id == tenant_id) | (Event.institution_id.is_(None)))
                .order_by(Event.date.asc())
                .limit(6)
            )
        ).scalars().all()
        if not evs:
            return "No active events are scheduled for your institution right now.", suggestions
        lines = ["Here are upcoming events at your institution:\n"]
        for ev in evs:
            rem = max(0, ev.capacity - ev.registered_count)
            lines.append(f"- **{ev.title}** ({ev.category}) • `{ev.date}` `{ev.time}` @ `{ev.location}` ({rem} seats left)")
        return "\n".join(lines), suggestions

    if any(k in q for k in ("schedule", "planner", "class", "exam", "assignment", "deadline", "task")):
        items = (
            await db.execute(
                select(AcademicSchedule)
                .where(AcademicSchedule.institution_id == tenant_id, AcademicSchedule.user_id == user_id)
                .order_by(AcademicSchedule.date.asc(), AcademicSchedule.start_time.asc())
            )
        ).scalars().all()
        if not items:
            return "Your Academic Planner is empty right now. Add lectures, exams, or deadlines in **Academic Planner**.", suggestions
        lines = ["Your upcoming Academic Planner entries:\n"]
        for it in items[:8]:
            done = "✅" if getattr(it, "is_completed", False) else "⏳"
            when = f"{it.date or it.day_of_week or ''} {it.start_time}-{it.end_time}".strip()
            lines.append(f"- {done} **{it.title}** (`{it.type.upper()}`) • {when} @ `{it.location or 'Campus'}`")
        return "\n".join(lines), suggestions

    if any(k in q for k in ("club", "society", "community", "join")):
        clubs = (await db.execute(select(Club).where(Club.institution_id == tenant_id, Club.is_active == True).order_by(Club.name))).scalars().all()
        if not clubs:
            return "No student clubs found for your institution.", suggestions
        lines = ["Active student clubs in your campus:\n"]
        for c in clubs[:8]:
            lines.append(f"- **{c.name}** (`{c.category}`) — {c.description or ''}")
        return "\n".join(lines), suggestions

    if any(k in q for k in ("note", "resource", "pyq", "syllabus", "study", "material")):
        res = (await db.execute(select(AcademicResource).where(AcademicResource.institution_id == tenant_id).order_by(AcademicResource.download_count.desc()).limit(6))).scalars().all()
        if not res:
            return "No academic resources have been uploaded yet for your institution.", suggestions
        lines = ["Top academic resources in your institution:\n"]
        for r in res:
            lines.append(f"- **{r.title}** (`{r.resource_type.upper()}` • {r.subject}, {r.semester}) — {r.download_count} downloads")
        return "\n".join(lines), suggestions

    if any(k in q for k in ("facility", "lab", "hall", "room", "book", "court")):
        facs = (await db.execute(select(Facility).where(Facility.institution_id == tenant_id, Facility.is_available == True))).scalars().all()
        if not facs:
            return "No bookable facilities are currently listed for your institution.", suggestions
        lines = ["Available bookable campus facilities:\n"]
        for f in facs:
            lines.append(f"- **{f.name}** (`{f.type}`) @ `{f.location}` — Capacity {f.capacity}")
        lines.append("\nOpen **Facilities & Labs** to reserve a conflict-free time slot.")
        return "\n".join(lines), suggestions

    if any(k in q for k in ("feed", "notice", "announcement", "wifi", "exam")):
        anns = (await db.execute(select(Announcement).where(Announcement.institution_id == tenant_id).order_by(Announcement.is_pinned.desc(), Announcement.published_at.desc()).limit(4))).scalars().all()
        if not anns:
            return "There are no campus announcements posted right now.", suggestions
        lines = ["Latest campus feed notices:\n"]
        for a in anns:
            lines.append(f"- **{a.title}** (`{a.priority.upper()}`): {a.content[:140]}...")
        return "\n".join(lines), suggestions

    if any(k in q for k in ("help", "ticket", "support", "issue")):
        tickets = (await db.execute(select(HelpdeskTicket).where(HelpdeskTicket.institution_id == tenant_id, HelpdeskTicket.user_id == user_id))).scalars().all()
        return f"You currently have **{len(tickets)}** helpdesk ticket(s) on file. Use **Campus Helpdesk** to submit or track resolution threads.", suggestions

    ev_cnt = (await db.execute(select(func.count(Event.id)).where(Event.is_active == True, Event.institution_id == tenant_id))).scalar() or 0
    club_cnt = (await db.execute(select(func.count(Club.id)).where(Club.institution_id == tenant_id))).scalar() or 0
    fac_cnt = (await db.execute(select(func.count(Facility.id)).where(Facility.institution_id == tenant_id))).scalar() or 0
    return (
        f"I checked your live institution records: **{ev_cnt} active events**, **{club_cnt} clubs**, and **{fac_cnt} facilities** are available.\n\n"
        "Ask me about upcoming events, your QR passes, academic schedule, clubs, study notes, facilities, or campus announcements!",
        suggestions,
    )
