from typing import List, Optional
from pydantic import BaseModel
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy import select, and_, desc
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_user, get_tenant_context
from app.models.marketplace import MarketplaceListing
from app.models.user import User
from app.schemas.modules import MarketplaceCreate, MarketplaceResponse

router = APIRouter(prefix="/api/marketplace", tags=["marketplace"])


class StatusUpdate(BaseModel):
    status: str  # available, reserved, sold


@router.get("", response_model=List[MarketplaceResponse])
async def list_marketplace_items(
    category: Optional[str] = None,
    status_filter: Optional[str] = Query(None, alias="status"),
    search: Optional[str] = None,
    current_user=Depends(get_current_user),
    tenant_id: int = Depends(get_tenant_context),
    db: AsyncSession = Depends(get_db),
):
    """List peer-to-peer campus marketplace items strictly within the current institution."""
    query = (
        select(MarketplaceListing, User.full_name.label("seller_name"))
        .join(User, MarketplaceListing.seller_id == User.id)
        .where(MarketplaceListing.institution_id == tenant_id)
    )

    if category:
        query = query.where(MarketplaceListing.category == category)
    if status_filter:
        query = query.where(MarketplaceListing.status == status_filter)
    if search:
        query = query.where(
            MarketplaceListing.title.ilike(f"%{search}%") | MarketplaceListing.description.ilike(f"%{search}%")
        )

    query = query.order_by(desc(MarketplaceListing.created_at))
    result = await db.execute(query)
    rows = result.all()

    items = []
    for listing, seller_name in rows:
        resp = MarketplaceResponse.model_validate(listing)
        resp.seller_name = seller_name
        items.append(resp)
    return items


@router.post("", response_model=MarketplaceResponse, status_code=status.HTTP_201_CREATED)
async def create_marketplace_item(
    data: MarketplaceCreate,
    current_user=Depends(get_current_user),
    tenant_id: int = Depends(get_tenant_context),
    db: AsyncSession = Depends(get_db),
):
    """Post an item to the student marketplace (strictly ₹0 platform fee / direct peer-to-peer)."""
    if data.price < 0:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Price cannot be negative")
    listing = MarketplaceListing(
        institution_id=tenant_id,
        seller_id=current_user.id,
        title=data.title,
        description=data.description,
        category=data.category,
        price=data.price,
        condition=data.condition,
        status="available",
        image_url=data.image_url,
    )
    db.add(listing)
    await db.commit()
    await db.refresh(listing)

    resp = MarketplaceResponse.model_validate(listing)
    resp.seller_name = current_user.full_name
    return resp


@router.patch("/{item_id}/status", response_model=MarketplaceResponse)
async def update_item_status(
    item_id: int,
    data: StatusUpdate,
    current_user=Depends(get_current_user),
    tenant_id: int = Depends(get_tenant_context),
    db: AsyncSession = Depends(get_db),
):
    """Update item status (available, reserved, sold). Only seller or admin allowed."""
    result = await db.execute(
        select(MarketplaceListing).where(
            and_(
                MarketplaceListing.id == item_id,
                MarketplaceListing.institution_id == tenant_id,
            )
        )
    )
    listing = result.scalar_one_or_none()
    if not listing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Marketplace item not found")

    is_admin = getattr(current_user, "role", "") in ["super_admin", "institution_admin"]
    if listing.seller_id != current_user.id and not is_admin:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to edit this listing")
    if data.status not in ("available", "reserved", "sold"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid marketplace status")

    listing.status = data.status
    await db.commit()
    await db.refresh(listing)

    resp = MarketplaceResponse.model_validate(listing)
    resp.seller_name = current_user.full_name
    return resp


@router.delete("/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_item(
    item_id: int,
    current_user=Depends(get_current_user),
    tenant_id: int = Depends(get_tenant_context),
    db: AsyncSession = Depends(get_db),
):
    """Delete a marketplace listing."""
    result = await db.execute(
        select(MarketplaceListing).where(
            and_(
                MarketplaceListing.id == item_id,
                MarketplaceListing.institution_id == tenant_id,
            )
        )
    )
    listing = result.scalar_one_or_none()
    if not listing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Marketplace item not found")

    is_admin = getattr(current_user, "role", "") in ["super_admin", "institution_admin"]
    if listing.seller_id != current_user.id and not is_admin:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to delete this listing")

    await db.delete(listing)
    await db.commit()
    return None
