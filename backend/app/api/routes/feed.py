from typing import List, Optional
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select, and_, desc
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_user, require_faculty_or_admin, get_tenant_context
from app.models.feed import Announcement, AnnouncementRead
from app.models.notification import Notification
from app.schemas.modules import AnnouncementCreate, AnnouncementResponse

router = APIRouter(prefix="/api/feed", tags=["feed"])


@router.get("", response_model=List[AnnouncementResponse])
async def list_announcements(
    category: Optional[str] = None,
    priority: Optional[str] = None,
    current_user=Depends(get_current_user),
    tenant_id: int = Depends(get_tenant_context),
    db: AsyncSession = Depends(get_db),
):
    """Retrieve campus announcements strictly isolated by tenant institution."""
    query = select(Announcement).where(Announcement.institution_id == tenant_id)

    if category:
        query = query.where(Announcement.category == category)
    if priority:
        query = query.where(Announcement.priority == priority)

    query = query.order_by(desc(Announcement.is_pinned), desc(Announcement.published_at))
    result = await db.execute(query)
    announcements = result.scalars().all()

    # Get user's read announcement IDs
    read_query = await db.execute(
        select(AnnouncementRead.announcement_id).where(AnnouncementRead.user_id == current_user.id)
    )
    read_ids = set(read_query.scalars().all())

    response_items = []
    for item in announcements:
        resp = AnnouncementResponse.model_validate(item)
        resp.is_read = item.id in read_ids
        response_items.append(resp)

    return response_items


@router.post("", response_model=AnnouncementResponse, status_code=status.HTTP_201_CREATED)
async def create_announcement(
    data: AnnouncementCreate,
    current_user=Depends(require_faculty_or_admin),
    tenant_id: int = Depends(get_tenant_context),
    db: AsyncSession = Depends(get_db),
):
    """Publish a new announcement for the current institution."""
    announcement = Announcement(
        institution_id=tenant_id,
        author_id=current_user.id,
        title=data.title,
        content=data.content,
        category=data.category,
        priority=data.priority,
        target_department=data.target_department,
        target_role=data.target_role,
        is_pinned=data.is_pinned,
        published_at=datetime.now(timezone.utc),
    )
    db.add(announcement)
    await db.commit()
    await db.refresh(announcement)

    # Trigger notification if priority is urgent or high
    if data.priority in ["high", "urgent"]:
        notification = Notification(
            institution_id=tenant_id,
            user_id=current_user.id,
            title=f"New Announcement: {data.title}",
            message=data.content[:120] + "...",
            type="alert" if data.priority == "urgent" else "info",
            link="/feed",
            is_read=False,
        )
        db.add(notification)
        await db.commit()

    resp = AnnouncementResponse.model_validate(announcement)
    resp.is_read = True
    return resp


@router.post("/{announcement_id}/read")
async def mark_announcement_read(
    announcement_id: int,
    current_user=Depends(get_current_user),
    tenant_id: int = Depends(get_tenant_context),
    db: AsyncSession = Depends(get_db),
):
    """Mark an announcement as read by the student."""
    # Ensure announcement belongs to tenant
    ann_res = await db.execute(
        select(Announcement).where(and_(Announcement.id == announcement_id, Announcement.institution_id == tenant_id))
    )
    if not ann_res.scalar_one_or_none():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Announcement not found")

    existing = await db.execute(
        select(AnnouncementRead).where(
            and_(
                AnnouncementRead.announcement_id == announcement_id,
                AnnouncementRead.user_id == current_user.id,
            )
        )
    )
    if not existing.scalar_one_or_none():
        read_entry = AnnouncementRead(announcement_id=announcement_id, user_id=current_user.id)
        db.add(read_entry)
        await db.commit()

    return {"status": "success", "announcement_id": announcement_id, "is_read": True}


@router.delete("/{announcement_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_announcement(
    announcement_id: int,
    current_user=Depends(require_faculty_or_admin),
    tenant_id: int = Depends(get_tenant_context),
    db: AsyncSession = Depends(get_db),
):
    """Delete an announcement (author or administrator)."""
    result = await db.execute(
        select(Announcement).where(and_(Announcement.id == announcement_id, Announcement.institution_id == tenant_id))
    )
    announcement = result.scalar_one_or_none()
    if not announcement:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Announcement not found")

    if current_user.role not in ["super_admin", "institution_admin"] and announcement.author_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Cannot delete other authors' announcements")

    await db.delete(announcement)
    await db.commit()
    return None
