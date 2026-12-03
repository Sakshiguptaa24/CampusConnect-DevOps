from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_admin, get_tenant_context
from app.services import analytics_service

router = APIRouter(prefix="/api/analytics", tags=["analytics"])


@router.get("/dashboard")
async def get_dashboard_stats(
    current_user=Depends(get_current_admin),
    tenant_id: int = Depends(get_tenant_context),
    db: AsyncSession = Depends(get_db),
):
    stats = await analytics_service.get_dashboard_stats(db, institution_id=tenant_id)
    return stats


@router.get("/events/{event_id}")
async def get_event_analytics(
    event_id: int,
    current_user=Depends(get_current_admin),
    tenant_id: int = Depends(get_tenant_context),
    db: AsyncSession = Depends(get_db),
):
    from sqlalchemy import select
    from app.models.event import Event

    event_res = await db.execute(select(Event).where(Event.id == event_id))
    event = event_res.scalar_one_or_none()
    if not event:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found")
    if current_user.role != "super_admin":
        if event.institution_id and event.institution_id != tenant_id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Cross-tenant access forbidden.")

    analytics = await analytics_service.get_event_analytics(db, event_id)
    return analytics


@router.get("/categories")
async def get_category_stats(
    current_user=Depends(get_current_admin),
    tenant_id: int = Depends(get_tenant_context),
    db: AsyncSession = Depends(get_db),
):
    stats = await analytics_service.get_category_stats(db, institution_id=tenant_id)
    return stats


@router.get("/trends")
async def get_registration_trends(
    current_user=Depends(get_current_admin),
    tenant_id: int = Depends(get_tenant_context),
    db: AsyncSession = Depends(get_db),
):
    trends = await analytics_service.get_registration_trends(db, institution_id=tenant_id)
    return trends
