from typing import Dict, Any, List
from pydantic import BaseModel
from fastapi import APIRouter, Depends
from sqlalchemy import select, desc
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_user, get_tenant_context
from app.models.event import Event
from app.models.feed import Announcement
from app.models.club import Club
from app.models.resource import AcademicResource
from app.models.facility import Facility
from app.models.planner import AcademicSchedule
from app.models.helpdesk import HelpdeskTicket

router = APIRouter(prefix="/api/intelligence", tags=["intelligence"])


class IntelligenceQuery(BaseModel):
    query: str


@router.post("/query", response_model=Dict[str, Any])
async def query_campus_assistant(
    data: IntelligenceQuery,
    current_user=Depends(get_current_user),
    tenant_id: int = Depends(get_tenant_context),
    db: AsyncSession = Depends(get_db),
):
    """Tenant-aware rule-based campus AI assistant that synthesizes cross-module university data."""
    q = data.query.lower().strip()
    suggestions: List[str] = [
        "What events are happening this week?",
        "Show my class schedule and deadlines",
        "Which student clubs can I join?",
        "Are there study notes for computer science?",
        "How do I book a seminar hall or lab?",
    ]

    # 1. Events questions
    if any(k in q for k in ["event", "hackathon", "workshop", "fest", "seminar"]):
        res = await db.execute(
            select(Event)
            .where((Event.institution_id == tenant_id) | (Event.institution_id.is_(None)))
            .order_by(Event.date)
            .limit(5)
        )
        events = res.scalars().all()
        if events:
            lines = ["Here are the upcoming campus events for your institution:\n"]
            for ev in events:
                lines.append(
                    f"- **{ev.title}** ({ev.category}) on `{ev.date}` at `{ev.location}` — Capacity: {ev.capacity}"
                )
            lines.append(
                "\nYou can click into **Events** in the navigation bar to register and receive your QR access pass!"
            )
            response_text = "\n".join(lines)
        else:
            response_text = "No upcoming events are currently scheduled for your institution. Check back soon or contact your event coordinator!"

        return {"response": response_text, "intent": "events", "suggestions": suggestions}

    # 2. Schedule & Planner questions
    if any(k in q for k in ["schedule", "class", "exam", "assignment", "deadline", "planner", "routine"]):
        res = await db.execute(
            select(AcademicSchedule)
            .where(
                AcademicSchedule.institution_id == tenant_id,
                AcademicSchedule.user_id == current_user.id,
            )
            .order_by(AcademicSchedule.start_time)
        )
        schedules = res.scalars().all()
        if schedules:
            lines = ["Here is your personalized schedule:\n"]
            for item in schedules:
                when = f"{item.day_of_week or ''} {item.date or ''}".strip()
                lines.append(
                    f"- **{item.title}** (`{item.type.upper()}`): {when} from `{item.start_time}` to `{item.end_time}` at `{item.location or 'Online'}`"
                )
            lines.append(
                "\nYou can manage your timetable and deadlines directly inside the **Academic Planner** module."
            )
            response_text = "\n".join(lines)
        else:
            response_text = "You haven't added any classes, exams, or assignment deadlines to your **Academic Planner** yet. Head over to the Planner tab to customize your weekly timetable!"

        return {"response": response_text, "intent": "planner", "suggestions": suggestions}

    # 3. Clubs & Communities questions
    if any(k in q for k in ["club", "community", "society", "join", "chapter", "student body"]):
        res = await db.execute(select(Club).where(Club.institution_id == tenant_id).order_by(Club.name).limit(6))
        clubs = res.scalars().all()
        if clubs:
            lines = ["Here are some active student clubs at your campus:\n"]
            for cl in clubs:
                lines.append(f"- **{cl.name}** ({cl.category}): {cl.description or 'Active campus chapter'}")
            lines.append(
                "\nVisit the **Communities & Clubs** section to join clubs, participate in discussions, and view announcements!"
            )
            response_text = "\n".join(lines)
        else:
            response_text = "No active student clubs registered yet for your institution."

        return {"response": response_text, "intent": "clubs", "suggestions": suggestions}

    # 4. Academic Resources & Notes
    if any(k in q for k in ["resource", "note", "pyq", "syllabus", "study material", "lecture", "book"]):
        res = await db.execute(select(AcademicResource).where(AcademicResource.institution_id == tenant_id).limit(5))
        resources = res.scalars().all()
        if resources:
            lines = ["Here are some verified academic resources available in your campus hub:\n"]
            for r in resources:
                lines.append(
                    f"- **{r.title}** ({r.subject} | {r.department}): {r.resource_type.upper()} ({r.download_count} downloads)"
                )
            lines.append("\nGo to the **Resource Hub** to filter by department, semester, and download materials.")
            response_text = "\n".join(lines)
        else:
            response_text = "The academic resource repository is currently empty for your institution. Be the first to upload lecture notes or past papers!"

        return {"response": response_text, "intent": "resources", "suggestions": suggestions}

    # 5. Facility Booking
    if any(k in q for k in ["facility", "book", "hall", "lab", "room", "auditorium", "equipment", "ground"]):
        res = await db.execute(select(Facility).where(Facility.institution_id == tenant_id).limit(5))
        facilities = res.scalars().all()
        if facilities:
            lines = ["Campus facilities available for booking:\n"]
            for f in facilities:
                status_str = "Available" if f.is_available else "Under Maintenance"
                lines.append(f"- **{f.name}** ({f.type}): {f.location} (Capacity: {f.capacity}) — *{status_str}*")
            lines.append("\nUse the **Facility Booking** module to reserve a slot with automatic collision detection!")
            response_text = "\n".join(lines)
        else:
            response_text = "No facilities registered in the directory for your institution yet."

        return {"response": response_text, "intent": "facilities", "suggestions": suggestions}

    # 6. Helpdesk & Support Tickets
    if any(k in q for k in ["ticket", "helpdesk", "support", "issue", "complain", "complaint", "wifi", "hostel"]):
        res = await db.execute(
            select(HelpdeskTicket)
            .where(
                HelpdeskTicket.institution_id == tenant_id,
                HelpdeskTicket.user_id == current_user.id,
            )
            .order_by(desc(HelpdeskTicket.created_at))
            .limit(3)
        )
        tickets = res.scalars().all()
        if tickets:
            lines = ["Here are your latest support tickets:\n"]
            for t in tickets:
                lines.append(f"- **#{t.ticket_number}**: {t.title} (`{t.status.upper()}` | Priority: {t.priority})")
            lines.append("\nYou can open new requests or chat with university support under **Helpdesk**.")
            response_text = "\n".join(lines)
        else:
            response_text = "You do not have any open support tickets. Need help with Wi-Fi, hostel maintenance, or academic fees? Submit a ticket under the **Helpdesk** tab!"

        return {"response": response_text, "intent": "helpdesk", "suggestions": suggestions}

    # 7. Campus Announcements & Feed
    if any(k in q for k in ["announcement", "notice", "news", "feed", "circular"]):
        res = await db.execute(
            select(Announcement)
            .where(Announcement.institution_id == tenant_id)
            .order_by(desc(Announcement.published_at))
            .limit(4)
        )
        announcements = res.scalars().all()
        if announcements:
            lines = ["Latest official campus announcements:\n"]
            for an in announcements:
                lines.append(
                    f"- **{an.title}** ({an.priority.upper()} priority | {an.category}): {an.content[:100]}..."
                )
            lines.append("\nCheck the **Campus Feed** for full details and updates!")
            response_text = "\n".join(lines)
        else:
            response_text = "No recent campus circulars posted."

        return {"response": response_text, "intent": "feed", "suggestions": suggestions}

    # Default intelligent overview
    return {
        "response": (
            f"Hello {current_user.full_name}! I am your **CampusConnect AI Assistant**. "
            f"I can help you explore university events, check your class schedule, discover student clubs, "
            f"find lecture notes, book campus facilities, or check your support tickets. "
            f"Try asking one of the suggested prompts below!"
        ),
        "intent": "general",
        "suggestions": suggestions,
    }
