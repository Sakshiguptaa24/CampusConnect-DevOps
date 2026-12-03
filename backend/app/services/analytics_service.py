from typing import Optional
from sqlalchemy import select, func, or_
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.event import Event
from app.models.registration import Registration
from app.models.user import User


async def get_dashboard_stats(db: AsyncSession, institution_id: Optional[int] = None) -> dict:
    """Get overall dashboard statistics scoped by tenant if provided."""
    # Total events
    ev_query = select(func.count(Event.id)).where(Event.is_active == True)
    user_query = select(func.count(User.id)).where(User.is_active == True)
    reg_query = (
        select(func.count(Registration.id))
        .join(Event, Registration.event_id == Event.id)
        .where(Registration.status.notin_(["cancelled"]))
    )
    att_query = (
        select(func.count(Registration.id))
        .join(Event, Registration.event_id == Event.id)
        .where(Registration.status == "attended")
    )
    conf_query = (
        select(func.count(Registration.id))
        .join(Event, Registration.event_id == Event.id)
        .where(Registration.status.in_(["confirmed", "attended"]))
    )

    if institution_id is not None:
        tenant_filter = or_(Event.institution_id == institution_id, Event.institution_id.is_(None))
        ev_query = ev_query.where(tenant_filter)
        reg_query = reg_query.where(tenant_filter)
        att_query = att_query.where(tenant_filter)
        conf_query = conf_query.where(tenant_filter)
        user_query = user_query.where(or_(User.institution_id == institution_id, User.institution_id.is_(None)))

    total_events = (await db.execute(ev_query)).scalar() or 0
    total_users = (await db.execute(user_query)).scalar() or 0
    total_registrations = (await db.execute(reg_query)).scalar() or 0
    total_attended = (await db.execute(att_query)).scalar() or 0
    confirmed_plus_attended = (await db.execute(conf_query)).scalar() or 0
    attendance_rate = (total_attended / confirmed_plus_attended * 100) if confirmed_plus_attended > 0 else 0

    return {
        "total_events": total_events,
        "total_users": total_users,
        "total_registrations": total_registrations,
        "total_attended": total_attended,
        "attendance_rate": round(attendance_rate, 2),
    }


async def get_event_analytics(db: AsyncSession, event_id: int) -> dict:
    """Get analytics for a specific event."""
    event_result = await db.execute(select(Event).where(Event.id == event_id))
    event = event_result.scalar_one_or_none()
    if not event:
        return {}

    # Registration counts by status
    status_counts_result = await db.execute(
        select(Registration.status, func.count(Registration.id))
        .where(Registration.event_id == event_id)
        .group_by(Registration.status)
    )
    status_counts = {row[0]: row[1] for row in status_counts_result.all()}

    confirmed = status_counts.get("confirmed", 0)
    attended = status_counts.get("attended", 0)
    waitlisted = status_counts.get("waitlisted", 0)
    cancelled = status_counts.get("cancelled", 0)

    fill_rate = (event.registered_count / event.capacity * 100) if event.capacity > 0 else 0
    attendance_rate = (attended / (confirmed + attended) * 100) if (confirmed + attended) > 0 else 0

    return {
        "event_id": event.id,
        "event_title": event.title,
        "capacity": event.capacity,
        "registered_count": event.registered_count,
        "confirmed": confirmed,
        "attended": attended,
        "waitlisted": waitlisted,
        "cancelled": cancelled,
        "fill_rate": round(fill_rate, 2),
        "attendance_rate": round(attendance_rate, 2),
    }


async def get_category_stats(db: AsyncSession, institution_id: Optional[int] = None) -> list:
    """Get statistics grouped by event category."""
    query = select(
        Event.category,
        func.count(Event.id).label("event_count"),
        func.sum(Event.registered_count).label("total_registrations"),
        func.sum(Event.capacity).label("total_capacity"),
    ).where(Event.is_active == True)
    if institution_id is not None:
        query = query.where(or_(Event.institution_id == institution_id, Event.institution_id.is_(None)))
    query = query.group_by(Event.category).order_by(func.count(Event.id).desc())
    result = await db.execute(query)
    rows = result.all()
    categories = []
    for row in rows:
        total_cap = row.total_capacity or 1
        total_reg = row.total_registrations or 0
        categories.append(
            {
                "category": row.category,
                "event_count": row.event_count,
                "total_registrations": total_reg,
                "total_capacity": row.total_capacity or 0,
                "fill_rate": round(total_reg / total_cap * 100, 2),
            }
        )
    return categories


async def get_registration_trends(db: AsyncSession, institution_id: Optional[int] = None) -> list:
    """Get registration trends over time."""
    query = (
        select(
            func.date(Registration.registered_at).label("date"),
            func.count(Registration.id).label("count"),
        )
        .join(Event, Registration.event_id == Event.id)
        .where(Registration.status.notin_(["cancelled"]))
    )
    if institution_id is not None:
        query = query.where(or_(Event.institution_id == institution_id, Event.institution_id.is_(None)))
    query = query.group_by(func.date(Registration.registered_at)).order_by(func.date(Registration.registered_at).asc())
    result = await db.execute(query)
    rows = result.all()
    return [{"date": str(row.date), "count": row.count} for row in rows]
