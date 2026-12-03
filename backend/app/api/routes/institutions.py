from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import require_institution_admin, require_super_admin
from app.models.institution import Institution, AuditLog
from app.schemas.institution import InstitutionCreate, InstitutionUpdate, InstitutionResponse

router = APIRouter(prefix="/api/institutions", tags=["institutions"])


@router.get("", response_model=List[InstitutionResponse])
async def list_institutions(db: AsyncSession = Depends(get_db)):
    """List active institutions available on the platform."""
    result = await db.execute(select(Institution).where(Institution.is_active == True).order_by(Institution.name))
    return result.scalars().all()


@router.post("", response_model=InstitutionResponse, status_code=status.HTTP_201_CREATED)
async def create_institution(
    data: InstitutionCreate,
    current_user=Depends(require_super_admin),
    db: AsyncSession = Depends(get_db),
):
    """Onboard a new university / college tenant (Super Admin only)."""
    # Check if slug or name is taken
    existing = await db.execute(select(Institution).where(Institution.slug == data.slug))
    if existing.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"An institution with identifier '{data.slug}' already exists.",
        )

    inst = Institution(
        name=data.name,
        slug=data.slug,
        domain=data.domain,
        plan=data.plan,
        logo_url=data.logo_url,
        primary_color=data.primary_color,
        is_active=True,
    )
    db.add(inst)
    await db.commit()
    await db.refresh(inst)

    # Log audit event
    audit = AuditLog(
        institution_id=inst.id,
        action="onboard_institution",
        resource_type="institution",
        resource_id=str(inst.id),
        details=f"Onboarded institution {inst.name} ({inst.slug})",
    )
    db.add(audit)
    await db.commit()

    return inst


@router.get("/{id_or_slug}", response_model=InstitutionResponse)
async def get_institution(
    id_or_slug: str,
    db: AsyncSession = Depends(get_db),
):
    """Retrieve institution details by numeric ID or slug."""
    if id_or_slug.isdigit():
        result = await db.execute(select(Institution).where(Institution.id == int(id_or_slug)))
    else:
        result = await db.execute(select(Institution).where(Institution.slug == id_or_slug))

    inst = result.scalar_one_or_none()
    if not inst:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Institution not found")
    return inst


@router.put("/{institution_id}", response_model=InstitutionResponse)
async def update_institution(
    institution_id: int,
    data: InstitutionUpdate,
    current_user=Depends(require_institution_admin),
    db: AsyncSession = Depends(get_db),
):
    """Update institution details and module configuration."""
    if current_user.role != "super_admin" and current_user.institution_id != institution_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only configure your own institution.",
        )

    result = await db.execute(select(Institution).where(Institution.id == institution_id))
    inst = result.scalar_one_or_none()
    if not inst:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Institution not found")

    if data.name is not None:
        inst.name = data.name
    if data.domain is not None:
        inst.domain = data.domain
    if data.logo_url is not None:
        inst.logo_url = data.logo_url
    if data.primary_color is not None:
        inst.primary_color = data.primary_color
    if data.settings_json is not None:
        inst.settings_json = data.settings_json
    if data.is_active is not None and current_user.role == "super_admin":
        inst.is_active = data.is_active
    if data.plan is not None and current_user.role == "super_admin":
        inst.plan = data.plan

    await db.commit()
    await db.refresh(inst)
    return inst
