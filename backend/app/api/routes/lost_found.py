from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select, and_, desc
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_user, get_tenant_context
from app.models.lost_found import LostFoundItem, LostFoundClaim
from app.models.notification import Notification
from app.schemas.modules import (
    LostFoundCreate,
    LostFoundResponse,
    LostFoundClaimCreate,
)

router = APIRouter(prefix="/api/lost-found", tags=["lost_found"])


@router.get("", response_model=List[LostFoundResponse])
async def list_lost_found_items(
    type: Optional[str] = None,
    category: Optional[str] = None,
    status_val: Optional[str] = None,
    current_user=Depends(get_current_user),
    tenant_id: int = Depends(get_tenant_context),
    db: AsyncSession = Depends(get_db),
):
    """List reported lost & found belongings strictly isolated by campus tenant."""
    query = select(LostFoundItem).where(LostFoundItem.institution_id == tenant_id)

    if type:
        query = query.where(LostFoundItem.type == type)
    if category:
        query = query.where(LostFoundItem.category == category)
    if status_val:
        query = query.where(LostFoundItem.status == status_val)
    else:
        # Default: show active items
        query = query.where(LostFoundItem.status.in_(["open", "claimed"]))

    query = query.order_by(desc(LostFoundItem.created_at))
    result = await db.execute(query)
    return result.scalars().all()


@router.post("", response_model=LostFoundResponse, status_code=status.HTTP_201_CREATED)
async def report_item(
    data: LostFoundCreate,
    current_user=Depends(get_current_user),
    tenant_id: int = Depends(get_tenant_context),
    db: AsyncSession = Depends(get_db),
):
    """Report a lost or found item on campus."""
    item = LostFoundItem(
        institution_id=tenant_id,
        reporter_id=current_user.id,
        type=data.type,
        category=data.category,
        title=data.title,
        description=data.description,
        location=data.location,
        date_reported=data.date_reported,
        image_url=data.image_url,
        contact_masked=data.contact_masked or (current_user.email[:3] + "***@" + current_user.email.split("@")[-1]),
        status="open",
    )
    db.add(item)
    await db.commit()
    await db.refresh(item)
    return item


@router.post("/{item_id}/claim")
async def claim_item(
    item_id: int,
    data: LostFoundClaimCreate,
    current_user=Depends(get_current_user),
    tenant_id: int = Depends(get_tenant_context),
    db: AsyncSession = Depends(get_db),
):
    """Submit proof of ownership / claim request for an item."""
    result = await db.execute(
        select(LostFoundItem).where(and_(LostFoundItem.id == item_id, LostFoundItem.institution_id == tenant_id))
    )
    item = result.scalar_one_or_none()
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Item not found")
    if item.status == "resolved":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="This listing is already resolved.")
    if item.reporter_id == current_user.id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="You cannot claim your own listing.")

    existing_claim = await db.execute(
        select(LostFoundClaim).where(
            and_(LostFoundClaim.item_id == item.id, LostFoundClaim.claimant_id == current_user.id)
        )
    )
    if existing_claim.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You have already submitted an ownership claim for this item.",
        )

    claim = LostFoundClaim(
        item_id=item.id,
        claimant_id=current_user.id,
        verification_details=data.verification_details,
        status="pending",
    )
    db.add(claim)
    item.status = "claimed"
    await db.commit()

    # Workflow notification for item reporter
    if item.reporter_id != current_user.id:
        notif = Notification(
            institution_id=tenant_id,
            user_id=item.reporter_id,
            title=f"Claim Submitted: {item.title}",
            message=f"A student submitted a claim with verification proof for '{item.title}'.",
            type="alert",
            link="/lost-found",
        )
        db.add(notif)
        await db.commit()

    return {"status": "claim_submitted", "item_id": item.id}


@router.patch("/{item_id}/resolve")
async def resolve_item(
    item_id: int,
    current_user=Depends(get_current_user),
    tenant_id: int = Depends(get_tenant_context),
    db: AsyncSession = Depends(get_db),
):
    """Close/resolve a lost-and-found listing once item is returned."""
    result = await db.execute(
        select(LostFoundItem).where(and_(LostFoundItem.id == item_id, LostFoundItem.institution_id == tenant_id))
    )
    item = result.scalar_one_or_none()
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Item not found")

    if current_user.role not in ["super_admin", "institution_admin"] and item.reporter_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Cannot resolve other users' items")

    item.status = "resolved"
    await db.commit()
    return {"status": "resolved", "item_id": item.id}
