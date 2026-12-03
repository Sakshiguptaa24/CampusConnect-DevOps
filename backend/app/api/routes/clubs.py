from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select, and_, func, desc
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_user, get_tenant_context
from app.models.club import Club, ClubMember, ClubPost
from app.models.user import User
from app.models.notification import Notification
from app.schemas.modules import ClubCreate, ClubResponse, ClubPostCreate, ClubPostResponse

router = APIRouter(prefix="/api/clubs", tags=["clubs"])


@router.get("", response_model=List[ClubResponse])
async def list_clubs(
    category: Optional[str] = None,
    current_user=Depends(get_current_user),
    tenant_id: int = Depends(get_tenant_context),
    db: AsyncSession = Depends(get_db),
):
    """List clubs in the student's university institution."""
    query = select(Club).where(and_(Club.institution_id == tenant_id, Club.is_active == True))
    if category:
        query = query.where(Club.category == category)
    query = query.order_by(Club.name)

    result = await db.execute(query)
    clubs = result.scalars().all()

    # Get user memberships
    user_memberships = await db.execute(
        select(ClubMember.club_id).where(and_(ClubMember.user_id == current_user.id, ClubMember.status == "approved"))
    )
    user_club_ids = set(user_memberships.scalars().all())

    # Member counts
    counts_query = await db.execute(
        select(ClubMember.club_id, func.count(ClubMember.id))
        .where(ClubMember.status == "approved")
        .group_by(ClubMember.club_id)
    )
    counts_map = dict(counts_query.all())

    response = []
    for c in clubs:
        item = ClubResponse.model_validate(c)
        item.is_member = c.id in user_club_ids
        item.member_count = counts_map.get(c.id, 0)
        response.append(item)

    return response


@router.post("", response_model=ClubResponse, status_code=status.HTTP_201_CREATED)
async def create_club(
    data: ClubCreate,
    current_user=Depends(get_current_user),
    tenant_id: int = Depends(get_tenant_context),
    db: AsyncSession = Depends(get_db),
):
    """Create a new campus student club / community."""
    existing = await db.execute(select(Club).where(and_(Club.institution_id == tenant_id, Club.slug == data.slug)))
    if existing.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Club identifier '{data.slug}' already exists in your institution.",
        )

    club = Club(
        institution_id=tenant_id,
        name=data.name,
        slug=data.slug,
        description=data.description,
        category=data.category,
        lead_user_id=current_user.id,
        logo_url=data.logo_url,
        banner_url=data.banner_url,
        is_active=True,
    )
    db.add(club)
    await db.commit()
    await db.refresh(club)

    # Automatically add creator as club admin member
    membership = ClubMember(
        club_id=club.id,
        user_id=current_user.id,
        role="admin",
        status="approved",
    )
    db.add(membership)
    await db.commit()

    resp = ClubResponse.model_validate(club)
    resp.is_member = True
    resp.member_count = 1
    return resp


@router.get("/{club_id}", response_model=ClubResponse)
async def get_club_details(
    club_id: int,
    current_user=Depends(get_current_user),
    tenant_id: int = Depends(get_tenant_context),
    db: AsyncSession = Depends(get_db),
):
    """Get single club details."""
    result = await db.execute(select(Club).where(and_(Club.id == club_id, Club.institution_id == tenant_id)))
    club = result.scalar_one_or_none()
    if not club:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Club not found")

    membership = await db.execute(
        select(ClubMember).where(
            and_(
                ClubMember.club_id == club_id,
                ClubMember.user_id == current_user.id,
                ClubMember.status == "approved",
            )
        )
    )
    count = (
        await db.execute(
            select(func.count(ClubMember.id)).where(
                and_(ClubMember.club_id == club_id, ClubMember.status == "approved")
            )
        )
    ).scalar_one() or 0

    resp = ClubResponse.model_validate(club)
    resp.is_member = membership.scalar_one_or_none() is not None
    resp.member_count = count
    return resp


@router.post("/{club_id}/join")
async def join_or_leave_club(
    club_id: int,
    current_user=Depends(get_current_user),
    tenant_id: int = Depends(get_tenant_context),
    db: AsyncSession = Depends(get_db),
):
    """Join or leave a campus club."""
    club_res = await db.execute(select(Club).where(and_(Club.id == club_id, Club.institution_id == tenant_id)))
    club = club_res.scalar_one_or_none()
    if not club:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Club not found")

    existing = await db.execute(
        select(ClubMember).where(and_(ClubMember.club_id == club_id, ClubMember.user_id == current_user.id))
    )
    member = existing.scalar_one_or_none()

    if member:
        # Leave club
        await db.delete(member)
        await db.commit()
        return {"status": "left", "club_id": club_id, "is_member": False}
    else:
        # Join club
        from sqlalchemy.exc import IntegrityError

        new_member = ClubMember(
            club_id=club_id,
            user_id=current_user.id,
            role="member",
            status="approved",
        )
        db.add(new_member)
        try:
            await db.commit()
        except IntegrityError:
            await db.rollback()
            return {"status": "joined", "club_id": club_id, "is_member": True}

        # Send notification to club leader
        if club.lead_user_id and club.lead_user_id != current_user.id:
            notif = Notification(
                institution_id=tenant_id,
                user_id=club.lead_user_id,
                title=f"New Member: {club.name}",
                message=f"{current_user.full_name} has joined {club.name}.",
                type="info",
                link="/clubs",
            )
            db.add(notif)
            await db.commit()

        return {"status": "joined", "club_id": club_id, "is_member": True}


@router.get("/{club_id}/posts", response_model=List[ClubPostResponse])
async def list_club_posts(
    club_id: int,
    current_user=Depends(get_current_user),
    tenant_id: int = Depends(get_tenant_context),
    db: AsyncSession = Depends(get_db),
):
    """Retrieve discussion feed for a club."""
    # Verify club belongs to tenant
    club_res = await db.execute(select(Club).where(and_(Club.id == club_id, Club.institution_id == tenant_id)))
    if not club_res.scalar_one_or_none():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Club not found")

    result = await db.execute(
        select(ClubPost, User.full_name)
        .join(User, ClubPost.author_id == User.id)
        .where(ClubPost.club_id == club_id)
        .order_by(desc(ClubPost.created_at))
        .limit(30)
    )
    posts = []
    for post, author_name in result.all():
        resp = ClubPostResponse.model_validate(post)
        resp.author_name = author_name
        posts.append(resp)
    return posts


@router.post("/{club_id}/posts", response_model=ClubPostResponse, status_code=status.HTTP_201_CREATED)
async def create_club_post(
    club_id: int,
    data: ClubPostCreate,
    current_user=Depends(get_current_user),
    tenant_id: int = Depends(get_tenant_context),
    db: AsyncSession = Depends(get_db),
):
    """Post an update or discussion item to a club."""
    club_res = await db.execute(select(Club).where(and_(Club.id == club_id, Club.institution_id == tenant_id)))
    if not club_res.scalar_one_or_none():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Club not found")

    post = ClubPost(
        club_id=club_id,
        author_id=current_user.id,
        content=data.content,
        image_url=data.image_url,
    )
    db.add(post)
    await db.commit()
    await db.refresh(post)

    resp = ClubPostResponse.model_validate(post)
    resp.author_name = current_user.full_name
    return resp
