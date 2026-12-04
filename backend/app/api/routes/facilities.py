import asyncio
import re
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_user, require_institution_admin, get_tenant_context
from app.models.facility import Facility, FacilityBooking
from app.models.user import User
from app.models.notification import Notification
from app.schemas.modules import (
    FacilityCreate,
    FacilityResponse,
    FacilityBookingCreate,
    FacilityBookingResponse,
)

router = APIRouter(prefix="/api/facilities", tags=["facilities"])

# Concurrency mutex to prevent parallel race conditions during slot conflict checks
_facility_booking_mutex = asyncio.Lock()


@router.get("", response_model=List[FacilityResponse])
async def list_facilities(
    type: Optional[str] = None,
    current_user=Depends(get_current_user),
    tenant_id: int = Depends(get_tenant_context),
    db: AsyncSession = Depends(get_db),
):
    """List institution facilities and reservable equipment."""
    query = select(Facility).where(and_(Facility.institution_id == tenant_id, Facility.is_available == True))
    if type:
        query = query.where(Facility.type == type)
    result = await db.execute(query.order_by(Facility.name))
    return result.scalars().all()


@router.post("", response_model=FacilityResponse, status_code=status.HTTP_201_CREATED)
async def create_facility(
    data: FacilityCreate,
    current_user=Depends(require_institution_admin),
    tenant_id: int = Depends(get_tenant_context),
    db: AsyncSession = Depends(get_db),
):
    """Register a new facility or laboratory resource."""
    facility = Facility(
        institution_id=tenant_id,
        name=data.name,
        type=data.type,
        location=data.location,
        capacity=data.capacity,
        image_url=data.image_url,
        is_available=True,
    )
    db.add(facility)
    await db.commit()
    await db.refresh(facility)
    return facility


@router.get("/bookings", response_model=List[FacilityBookingResponse])
async def list_bookings(
    facility_id: Optional[int] = None,
    date: Optional[str] = None,
    current_user=Depends(get_current_user),
    tenant_id: int = Depends(get_tenant_context),
    db: AsyncSession = Depends(get_db),
):
    """List facility bookings within the current institution."""
    query = (
        select(FacilityBooking, Facility.name, User.full_name)
        .join(Facility, FacilityBooking.facility_id == Facility.id)
        .join(User, FacilityBooking.user_id == User.id)
        .where(FacilityBooking.institution_id == tenant_id)
    )

    if facility_id:
        query = query.where(FacilityBooking.facility_id == facility_id)
    if date:
        query = query.where(FacilityBooking.date == date)

    # Students see all confirmed bookings to view calendar availability
    query = query.order_by(FacilityBooking.date.desc(), FacilityBooking.start_time)
    result = await db.execute(query)

    bookings = []
    for booking, fac_name, user_name in result.all():
        resp = FacilityBookingResponse.model_validate(booking)
        resp.facility_name = fac_name
        resp.user_name = user_name
        bookings.append(resp)
    return bookings


def _parse_hhmm(raw_val: str) -> str:
    val = (raw_val or "").strip()
    if not re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", val):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Time values must be in strict 24-hour HH:MM format.",
        )
    return val


@router.post("/{facility_id}/book", response_model=FacilityBookingResponse, status_code=status.HTTP_201_CREATED)
async def book_facility(
    facility_id: int,
    data: FacilityBookingCreate,
    current_user=Depends(get_current_user),
    tenant_id: int = Depends(get_tenant_context),
    db: AsyncSession = Depends(get_db),
):
    """
    Reserve a seminar hall, lab, or equipment with strict overlap prevention.
    """
    norm_start = _parse_hhmm(data.start_time)
    norm_end = _parse_hhmm(data.end_time)
    if norm_start >= norm_end:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="End time must be strictly after start time.",
        )

    # 1. Verify facility belongs to tenant
    fac_res = await db.execute(
        select(Facility).where(and_(Facility.id == facility_id, Facility.institution_id == tenant_id))
    )
    facility = fac_res.scalar_one_or_none()
    if not facility:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Facility not found")

    if not facility.is_available:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Facility is currently decommissioned or undergoing maintenance.",
        )

    # 2. Strict conflict detection: overlapping interval check
    # [start_time, end_time) overlaps with existing [b.start_time, b.end_time)
    # when: start_time < b.end_time AND end_time > b.start_time
    async with _facility_booking_mutex:
        conflict_query = await db.execute(
            select(FacilityBooking).where(
                and_(
                    FacilityBooking.facility_id == facility_id,
                    FacilityBooking.date == data.date,
                    FacilityBooking.status == "confirmed",
                    FacilityBooking.start_time < norm_end,
                    FacilityBooking.end_time > norm_start,
                )
            )
        )
        conflict = conflict_query.scalar_one_or_none()
        if conflict:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Time slot conflict: {facility.name} is already booked from {conflict.start_time} to {conflict.end_time} on {data.date}.",
            )

        booking = FacilityBooking(
            facility_id=facility_id,
            institution_id=tenant_id,
            user_id=current_user.id,
            date=data.date,
            start_time=norm_start,
            end_time=norm_end,
            purpose=data.purpose,
            status="confirmed",
        )
        db.add(booking)
        await db.commit()
        await db.refresh(booking)

    # Send confirmation notification
    notif = Notification(
        institution_id=tenant_id,
        user_id=current_user.id,
        title=f"Facility Booking Confirmed: {facility.name}",
        message=f"Reserved for {data.date} ({data.start_time} - {data.end_time}) at {facility.location}.",
        type="booking",
        link="/bookings",
    )
    db.add(notif)
    await db.commit()

    resp = FacilityBookingResponse.model_validate(booking)
    resp.facility_name = facility.name
    resp.user_name = current_user.full_name
    return resp


@router.delete("/bookings/{booking_id}")
async def cancel_booking(
    booking_id: int,
    current_user=Depends(get_current_user),
    tenant_id: int = Depends(get_tenant_context),
    db: AsyncSession = Depends(get_db),
):
    """Cancel a facility booking."""
    result = await db.execute(
        select(FacilityBooking).where(
            and_(FacilityBooking.id == booking_id, FacilityBooking.institution_id == tenant_id)
        )
    )
    booking = result.scalar_one_or_none()
    if not booking:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Booking not found")

    if current_user.role not in ["super_admin", "institution_admin"] and booking.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Cannot cancel other users' bookings")

    booking.status = "cancelled"
    await db.commit()
    return {"status": "cancelled", "booking_id": booking.id}
