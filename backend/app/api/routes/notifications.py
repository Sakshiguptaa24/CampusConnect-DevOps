from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select, and_, desc, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_user, get_tenant_context
from app.models.notification import Notification
from app.schemas.modules import NotificationResponse

router = APIRouter(prefix="/api/notifications", tags=["notifications"])


@router.get("", response_model=List[NotificationResponse])
async def list_notifications(
    current_user=Depends(get_current_user),
    tenant_id: int = Depends(get_tenant_context),
    db: AsyncSession = Depends(get_db),
):
    """Retrieve notifications for the current authenticated user in their institution."""
    query = (
        select(Notification)
        .where(
            and_(
                Notification.institution_id == tenant_id,
                Notification.user_id == current_user.id,
            )
        )
        .order_by(desc(Notification.created_at))
        .limit(50)
    )
    result = await db.execute(query)
    notifications = result.scalars().all()
    return [NotificationResponse.model_validate(n) for n in notifications]


@router.patch("/{notification_id}/read", response_model=NotificationResponse)
async def mark_notification_as_read(
    notification_id: int,
    current_user=Depends(get_current_user),
    tenant_id: int = Depends(get_tenant_context),
    db: AsyncSession = Depends(get_db),
):
    """Mark an individual notification as read."""
    result = await db.execute(
        select(Notification).where(
            and_(
                Notification.id == notification_id,
                Notification.institution_id == tenant_id,
                Notification.user_id == current_user.id,
            )
        )
    )
    notification = result.scalar_one_or_none()
    if not notification:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Notification not found")

    notification.is_read = True
    await db.commit()
    await db.refresh(notification)
    return NotificationResponse.model_validate(notification)


@router.post("/read-all", status_code=status.HTTP_200_OK)
async def mark_all_as_read(
    current_user=Depends(get_current_user),
    tenant_id: int = Depends(get_tenant_context),
    db: AsyncSession = Depends(get_db),
):
    """Mark all notifications for the current user as read."""
    await db.execute(
        update(Notification)
        .where(
            and_(
                Notification.institution_id == tenant_id,
                Notification.user_id == current_user.id,
                Notification.is_read == False,
            )
        )
        .values(is_read=True)
    )
    await db.commit()
    return {"status": "success", "message": "All notifications marked as read"}
