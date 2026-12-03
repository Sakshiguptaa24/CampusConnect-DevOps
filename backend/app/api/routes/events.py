import math
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_admin
from app.models.user import User
from app.schemas.event import EventCreate, EventUpdate, EventResponse, EventList
from app.services import event_service

router = APIRouter(prefix="/api/events", tags=["events"])


@router.get("", response_model=EventList)
async def list_events(
    request: Request,
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    search: Optional[str] = Query(None),
    category: Optional[str] = Query(None),
    date_from: Optional[str] = Query(None),
    date_to: Optional[str] = Query(None),
    institution_id: Optional[int] = Query(None),
    db: AsyncSession = Depends(get_db),
):
    header_tenant = request.headers.get("X-Tenant-ID") or request.headers.get("X-Institution-ID")
    eff_institution_id = institution_id
    if header_tenant and not eff_institution_id:
        try:
            eff_institution_id = int(header_tenant)
        except ValueError:
            pass

    events, total = await event_service.get_events(
        db,
        page=page,
        page_size=page_size,
        search=search,
        category=category,
        date_from=date_from,
        date_to=date_to,
        institution_id=eff_institution_id,
    )
    total_pages = math.ceil(total / page_size) if total > 0 else 1
    return EventList(
        events=[EventResponse.model_validate(e) for e in events],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@router.get("/{event_id}", response_model=EventResponse)
async def get_event(event_id: int, db: AsyncSession = Depends(get_db)):
    event = await event_service.get_event(db, event_id)
    if not event:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Event not found",
        )
    return event


@router.post("", response_model=EventResponse, status_code=status.HTTP_201_CREATED)
async def create_event(
    event_data: EventCreate,
    current_user: User = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    event = await event_service.create_event(
        db,
        title=event_data.title,
        description=event_data.description,
        date=event_data.date,
        time=event_data.time,
        end_time=event_data.end_time,
        location=event_data.location,
        category=event_data.category,
        capacity=event_data.capacity,
        image_url=event_data.image_url,
        created_by=current_user.id,
        institution_id=current_user.institution_id or 1,
    )
    return event


@router.put("/{event_id}", response_model=EventResponse)
async def update_event(
    event_id: int,
    event_data: EventUpdate,
    current_user: User = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    existing = await event_service.get_event(db, event_id)
    if not existing:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Event not found",
        )
    if current_user.role != "super_admin":
        user_tenant = current_user.institution_id or 1
        if existing.institution_id and existing.institution_id != user_tenant:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Cannot modify events from another institution.",
            )

    update_dict = event_data.model_dump(exclude_unset=True)
    event = await event_service.update_event(db, event_id, **update_dict)
    return event


@router.delete("/{event_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_event(
    event_id: int,
    current_user: User = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    existing = await event_service.get_event(db, event_id)
    if not existing:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Event not found",
        )
    if current_user.role != "super_admin":
        user_tenant = current_user.institution_id or 1
        if existing.institution_id and existing.institution_id != user_tenant:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Cannot delete events from another institution.",
            )

    await event_service.delete_event(db, event_id)
    return None
