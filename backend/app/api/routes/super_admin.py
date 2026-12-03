from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import require_super_admin
from app.models.institution import Institution, AuditLog
from app.models.user import User
from app.models.event import Event
from app.models.registration import Registration
from app.schemas.institution import InstitutionResponse, SuperAdminOverview

router = APIRouter(prefix="/api/super-admin", tags=["super_admin"])


@router.get("/overview", response_model=SuperAdminOverview)
async def get_super_admin_overview(
    current_user=Depends(require_super_admin),
    db: AsyncSession = Depends(get_db),
):
    """Platform-wide system metrics for Platform Super Admins."""
    inst_count = (await db.execute(select(func.count(Institution.id)))).scalar_one() or 0
    active_inst = (
        await db.execute(select(func.count(Institution.id)).where(Institution.is_active == True))
    ).scalar_one() or 0
    users_count = (await db.execute(select(func.count(User.id)))).scalar_one() or 0
    events_count = (await db.execute(select(func.count(Event.id)))).scalar_one() or 0
    reg_count = (await db.execute(select(func.count(Registration.id)))).scalar_one() or 0

    # Plan distribution
    plan_query = await db.execute(select(Institution.plan, func.count(Institution.id)).group_by(Institution.plan))
    plan_dict = {plan or "free": count for plan, count in plan_query.all()}

    return SuperAdminOverview(
        total_institutions=inst_count,
        active_institutions=active_inst,
        total_users=users_count,
        total_events=events_count,
        total_registrations=reg_count,
        plan_distribution=plan_dict,
        system_health="operational",
    )


@router.get("/institutions", response_model=List[InstitutionResponse])
async def list_all_institutions_admin(
    current_user=Depends(require_super_admin),
    db: AsyncSession = Depends(get_db),
):
    """List all institutions (including inactive/suspended) for Super Admin."""
    result = await db.execute(select(Institution).order_by(Institution.id.desc()))
    return result.scalars().all()


@router.patch("/institutions/{institution_id}/status")
async def toggle_institution_status(
    institution_id: int,
    current_user=Depends(require_super_admin),
    db: AsyncSession = Depends(get_db),
):
    """Activate or suspend an institution."""
    result = await db.execute(select(Institution).where(Institution.id == institution_id))
    inst = result.scalar_one_or_none()
    if not inst:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Institution not found")

    inst.is_active = not inst.is_active
    await db.commit()

    # Log audit
    audit = AuditLog(
        institution_id=inst.id,
        user_id=current_user.id,
        action="toggle_institution_status",
        resource_type="institution",
        resource_id=str(inst.id),
        details=f"Set is_active to {inst.is_active}",
    )
    db.add(audit)
    await db.commit()

    return {"id": inst.id, "name": inst.name, "is_active": inst.is_active}


@router.patch("/institutions/{institution_id}/plan")
async def update_institution_plan(
    institution_id: int,
    plan: str,
    current_user=Depends(require_super_admin),
    db: AsyncSession = Depends(get_db),
):
    """Upgrade or change SaaS tier for an institution (free, standard, enterprise)."""
    if plan not in ["free", "standard", "enterprise"]:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid plan tier")

    result = await db.execute(select(Institution).where(Institution.id == institution_id))
    inst = result.scalar_one_or_none()
    if not inst:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Institution not found")

    inst.plan = plan
    await db.commit()

    audit = AuditLog(
        institution_id=inst.id,
        user_id=current_user.id,
        action="update_institution_plan",
        resource_type="institution",
        resource_id=str(inst.id),
        details=f"Upgraded plan to {plan}",
    )
    db.add(audit)
    await db.commit()

    return {"id": inst.id, "name": inst.name, "plan": inst.plan}


@router.get("/audit-logs")
async def get_audit_logs(
    current_user=Depends(require_super_admin),
    db: AsyncSession = Depends(get_db),
):
    """View platform audit events."""
    result = await db.execute(select(AuditLog).order_by(AuditLog.id.desc()).limit(100))
    logs = result.scalars().all()
    return [
        {
            "id": log_entry.id,
            "institution_id": log_entry.institution_id,
            "user_id": log_entry.user_id,
            "action": log_entry.action,
            "resource_type": log_entry.resource_type,
            "resource_id": log_entry.resource_id,
            "details": log_entry.details,
            "created_at": log_entry.created_at.isoformat(),
        }
        for log_entry in logs
    ]
