from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_user, get_current_admin
from app.schemas.registration import AttendanceVerify
from app.services import attendance_service

router = APIRouter(prefix="/api/attendance", tags=["attendance"])


@router.post("/verify")
async def verify_attendance(
    data: AttendanceVerify,
    current_user=Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    try:
        admin_tenant = None if current_user.role == "super_admin" else (current_user.institution_id or 1)
        result = await attendance_service.mark_attended(db, qr_code=data.qr_code, admin_tenant_id=admin_tenant)
        return result
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )


@router.get("/verify/{qr_code}")
async def lookup_qr(
    qr_code: str,
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    info = await attendance_service.verify_qr_code(db, qr_code=qr_code)
    if not info:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Invalid QR code",
        )
    is_owner = info["user_id"] == current_user.id
    is_super = current_user.role == "super_admin"
    is_same_tenant_admin = bool(current_user.is_admin or current_user.role == "institution_admin") and (
        info.get("institution_id") or 1
    ) == (current_user.institution_id or 1)
    if not (is_owner or is_super or is_same_tenant_admin):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to view this QR ticket",
        )
    return info


@router.get("/stats/{event_id}")
async def get_attendance_stats(
    event_id: int,
    current_user=Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    from sqlalchemy import select
    from app.models.event import Event

    event_res = await db.execute(select(Event).where(Event.id == event_id))
    event = event_res.scalar_one_or_none()
    if not event:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found")
    if current_user.role != "super_admin":
        user_tenant = current_user.institution_id or 1
        if event.institution_id and event.institution_id != user_tenant:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Cross-tenant access forbidden.")

    stats = await attendance_service.get_attendance_stats(db, event_id=event_id)
    return stats
