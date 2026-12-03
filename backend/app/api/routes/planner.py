from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_user, get_tenant_context
from app.models.planner import AcademicSchedule
from app.schemas.modules import ScheduleCreate, ScheduleResponse

router = APIRouter(prefix="/api/planner", tags=["planner"])


@router.get("/schedule", response_model=List[ScheduleResponse])
async def get_schedule(
    current_user=Depends(get_current_user),
    tenant_id: int = Depends(get_tenant_context),
    db: AsyncSession = Depends(get_db),
):
    """Get personal academic schedule and deadlines for the current user."""
    query = (
        select(AcademicSchedule)
        .where(
            and_(
                AcademicSchedule.institution_id == tenant_id,
                AcademicSchedule.user_id == current_user.id,
            )
        )
        .order_by(AcademicSchedule.start_time)
    )
    result = await db.execute(query)
    schedules = result.scalars().all()
    return [ScheduleResponse.model_validate(s) for s in schedules]


@router.post("/schedule", response_model=ScheduleResponse, status_code=status.HTTP_201_CREATED)
async def create_schedule_item(
    data: ScheduleCreate,
    current_user=Depends(get_current_user),
    tenant_id: int = Depends(get_tenant_context),
    db: AsyncSession = Depends(get_db),
):
    """Add a new class, exam, assignment deadline, or reminder to personal schedule."""
    schedule = AcademicSchedule(
        institution_id=tenant_id,
        user_id=current_user.id,
        title=data.title,
        type=data.type,
        day_of_week=data.day_of_week,
        date=data.date,
        start_time=data.start_time,
        end_time=data.end_time,
        location=data.location,
        notes=data.notes,
    )
    db.add(schedule)
    await db.commit()
    await db.refresh(schedule)
    return ScheduleResponse.model_validate(schedule)


@router.patch("/schedule/{schedule_id}/toggle", response_model=ScheduleResponse)
async def toggle_schedule_completion(
    schedule_id: int,
    current_user=Depends(get_current_user),
    tenant_id: int = Depends(get_tenant_context),
    db: AsyncSession = Depends(get_db),
):
    """Toggle completion status of a personal planner task or deadline."""
    result = await db.execute(
        select(AcademicSchedule).where(
            and_(
                AcademicSchedule.id == schedule_id,
                AcademicSchedule.institution_id == tenant_id,
                AcademicSchedule.user_id == current_user.id,
            )
        )
    )
    schedule = result.scalar_one_or_none()
    if not schedule:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Schedule item not found")

    schedule.is_completed = not bool(schedule.is_completed)
    await db.commit()
    await db.refresh(schedule)
    return ScheduleResponse.model_validate(schedule)


@router.delete("/schedule/{schedule_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_schedule_item(
    schedule_id: int,
    current_user=Depends(get_current_user),
    tenant_id: int = Depends(get_tenant_context),
    db: AsyncSession = Depends(get_db),
):
    """Delete a personal schedule item."""
    result = await db.execute(
        select(AcademicSchedule).where(
            and_(
                AcademicSchedule.id == schedule_id,
                AcademicSchedule.institution_id == tenant_id,
                AcademicSchedule.user_id == current_user.id,
            )
        )
    )
    schedule = result.scalar_one_or_none()
    if not schedule:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Schedule item not found")

    await db.delete(schedule)
    await db.commit()
    return None
