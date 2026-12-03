from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import Response
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_admin
from app.models.user import User
from app.models.event import Event
from app.schemas.user import UserResponse
from app.services import registration_service
from app.utils.csv_export import export_registrations_csv, export_attendees_csv

router = APIRouter(prefix="/api/admin", tags=["admin"])


@router.get("/users", response_model=List[UserResponse])
async def list_users(
    current_user=Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    query = select(User)
    # Tenant scoping: Non-super-admins can only see users belonging to their institution
    if current_user.role != "super_admin":
        user_tenant = current_user.institution_id or 1
        query = query.where(User.institution_id == user_tenant)
    result = await db.execute(query.order_by(User.created_at.desc()))
    users = result.scalars().all()
    return users


@router.put("/users/{user_id}/toggle-active", response_model=UserResponse)
async def toggle_user_active(
    user_id: int,
    current_user=Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )
    if user.id == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot deactivate yourself",
        )
    # Tenant isolation check
    if current_user.role != "super_admin":
        current_tenant = current_user.institution_id or 1
        target_tenant = user.institution_id or 1
        if current_tenant != target_tenant:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Cross-tenant administration is forbidden.",
            )
        # Prevent non-super-admins from deactivating admins
        if user.role in ["super_admin", "institution_admin"]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Cannot modify administrator accounts.",
            )
    user.is_active = not user.is_active
    await db.commit()
    await db.refresh(user)
    return user


@router.put("/users/{user_id}/toggle-admin", response_model=UserResponse)
async def toggle_user_admin(
    user_id: int,
    current_user=Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )
    if user.id == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot change your own admin status",
        )
    # Tenant isolation check
    if current_user.role != "super_admin":
        current_tenant = current_user.institution_id or 1
        target_tenant = user.institution_id or 1
        if current_tenant != target_tenant:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Cross-tenant administration is forbidden.",
            )
    user.is_admin = not user.is_admin
    user.role = "institution_admin" if user.is_admin else "student"
    await db.commit()
    await db.refresh(user)
    return user


@router.get("/events/{event_id}/export/registrations")
@router.get("/events/{event_id}/export-csv")
async def export_event_registrations(
    event_id: int,
    current_user=Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    # Verify event exists
    event_result = await db.execute(select(Event).where(Event.id == event_id))
    event = event_result.scalar_one_or_none()
    if not event:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Event not found",
        )
    # Tenant check
    if current_user.role != "super_admin":
        current_tenant = current_user.institution_id or 1
        if event.institution_id and event.institution_id != current_tenant:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Cannot export events from another institution.",
            )

    participants = await registration_service.get_event_participants(db, event_id)
    csv_data = export_registrations_csv(participants)

    return Response(
        content=csv_data,
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="event_{event_id}_registrations.csv"'},
    )


@router.get("/events/{event_id}/export/attendees")
async def export_event_attendees(
    event_id: int,
    current_user=Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    event_result = await db.execute(select(Event).where(Event.id == event_id))
    event = event_result.scalar_one_or_none()
    if not event:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Event not found",
        )
    # Tenant check
    if current_user.role != "super_admin":
        current_tenant = current_user.institution_id or 1
        if event.institution_id and event.institution_id != current_tenant:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Cannot export events from another institution.",
            )

    participants = await registration_service.get_event_participants(db, event_id)
    attendees = [p for p in participants if p["status"] == "attended"]
    csv_data = export_attendees_csv(attendees)

    return Response(
        content=csv_data,
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="event_{event_id}_attendees.csv"'},
    )
