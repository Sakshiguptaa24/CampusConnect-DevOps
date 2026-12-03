from typing import Dict, Any
from fastapi import APIRouter, Depends, Query
from sqlalchemy import select, or_
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_user, get_tenant_context
from app.models.event import Event
from app.models.feed import Announcement
from app.models.club import Club
from app.models.resource import AcademicResource
from app.models.facility import Facility
from app.models.marketplace import MarketplaceListing

router = APIRouter(prefix="/api/search", tags=["search"])


@router.get("", response_model=Dict[str, Any])
async def universal_search(
    q: str = Query(..., min_length=1, description="Search query string"),
    current_user=Depends(get_current_user),
    tenant_id: int = Depends(get_tenant_context),
    db: AsyncSession = Depends(get_db),
):
    """Multi-module search scoped strictly within the current tenant institution."""
    term = f"%{q}%"

    # 1. Events Search
    event_query = (
        select(Event.id, Event.title, Event.category, Event.date, Event.location)
        .where(
            (Event.institution_id == tenant_id) | (Event.institution_id.is_(None)),
            or_(
                Event.title.ilike(term),
                Event.description.ilike(term),
                Event.category.ilike(term),
                Event.location.ilike(term),
            ),
        )
        .limit(5)
    )
    event_res = await db.execute(event_query)
    events = [
        {
            "id": row.id,
            "title": row.title,
            "category": row.category,
            "date": row.date,
            "venue": row.location,
            "type": "event",
        }
        for row in event_res.all()
    ]

    # 2. Announcements Search
    feed_query = (
        select(Announcement.id, Announcement.title, Announcement.category, Announcement.priority)
        .where(
            Announcement.institution_id == tenant_id,
            or_(Announcement.title.ilike(term), Announcement.content.ilike(term)),
        )
        .limit(5)
    )
    feed_res = await db.execute(feed_query)
    announcements = [
        {"id": row.id, "title": row.title, "category": row.category, "priority": row.priority, "type": "announcement"}
        for row in feed_res.all()
    ]

    # 3. Clubs Search
    club_query = (
        select(Club.id, Club.name, Club.category, Club.slug)
        .where(
            Club.institution_id == tenant_id,
            or_(Club.name.ilike(term), Club.description.ilike(term), Club.category.ilike(term)),
        )
        .limit(5)
    )
    club_res = await db.execute(club_query)
    clubs = [
        {"id": row.id, "name": row.name, "category": row.category, "slug": row.slug, "type": "club"}
        for row in club_res.all()
    ]

    # 4. Resources Search
    res_query = (
        select(AcademicResource.id, AcademicResource.title, AcademicResource.subject, AcademicResource.department)
        .where(
            AcademicResource.institution_id == tenant_id,
            or_(
                AcademicResource.title.ilike(term),
                AcademicResource.subject.ilike(term),
                AcademicResource.department.ilike(term),
            ),
        )
        .limit(5)
    )
    res_results = await db.execute(res_query)
    resources = [
        {"id": row.id, "title": row.title, "subject": row.subject, "department": row.department, "type": "resource"}
        for row in res_results.all()
    ]

    # 5. Facilities Search
    fac_query = (
        select(Facility.id, Facility.name, Facility.location, Facility.type)
        .where(
            Facility.institution_id == tenant_id,
            or_(Facility.name.ilike(term), Facility.location.ilike(term), Facility.type.ilike(term)),
        )
        .limit(5)
    )
    fac_results = await db.execute(fac_query)
    facilities = [
        {"id": row.id, "name": row.name, "location": row.location, "type_name": row.type, "type": "facility"}
        for row in fac_results.all()
    ]

    # 6. Marketplace Search
    market_query = (
        select(MarketplaceListing.id, MarketplaceListing.title, MarketplaceListing.price, MarketplaceListing.category)
        .where(
            MarketplaceListing.institution_id == tenant_id,
            MarketplaceListing.status == "available",
            or_(MarketplaceListing.title.ilike(term), MarketplaceListing.description.ilike(term)),
        )
        .limit(5)
    )
    market_results = await db.execute(market_query)
    marketplace = [
        {"id": row.id, "title": row.title, "price": row.price, "category": row.category, "type": "marketplace"}
        for row in market_results.all()
    ]

    total_matches = len(events) + len(announcements) + len(clubs) + len(resources) + len(facilities) + len(marketplace)

    return {
        "query": q,
        "total_matches": total_matches,
        "events": events,
        "announcements": announcements,
        "clubs": clubs,
        "resources": resources,
        "facilities": facilities,
        "marketplace": marketplace,
    }
