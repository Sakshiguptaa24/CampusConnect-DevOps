from datetime import datetime, timezone
from typing import List
from pydantic import BaseModel
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select, and_, desc
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_user, get_tenant_context
from app.models.poll import CampusPoll, PollOption, PollVote
from app.schemas.modules import PollCreate, PollResponse, PollOptionResponse

router = APIRouter(prefix="/api/polls", tags=["polls"])


class VoteRequest(BaseModel):
    option_id: int


@router.get("", response_model=List[PollResponse])
async def list_polls(
    current_user=Depends(get_current_user),
    tenant_id: int = Depends(get_tenant_context),
    db: AsyncSession = Depends(get_db),
):
    """Retrieve all campus polls for the current institution with live vote counts."""
    query = select(CampusPoll).where(CampusPoll.institution_id == tenant_id).order_by(desc(CampusPoll.created_at))
    result = await db.execute(query)
    polls = result.scalars().all()

    response_polls = []
    for poll in polls:
        # Load options
        opt_res = await db.execute(select(PollOption).where(PollOption.poll_id == poll.id).order_by(PollOption.id))
        options = opt_res.scalars().all()

        # Check if user already voted in this poll
        vote_res = await db.execute(
            select(PollVote.option_id).where(
                and_(
                    PollVote.poll_id == poll.id,
                    PollVote.user_id == current_user.id,
                )
            )
        )
        voted_option_id = vote_res.scalar_one_or_none()

        total_votes = sum(o.vote_count for o in options)

        poll_resp = PollResponse(
            id=poll.id,
            institution_id=poll.institution_id,
            creator_id=poll.creator_id,
            title=poll.title,
            question=poll.question,
            is_anonymous=poll.is_anonymous,
            expires_at=poll.expires_at,
            created_at=poll.created_at,
            options=[PollOptionResponse.model_validate(o) for o in options],
            user_voted_option_id=voted_option_id,
            total_votes=total_votes,
        )
        response_polls.append(poll_resp)

    return response_polls


@router.post("", response_model=PollResponse, status_code=status.HTTP_201_CREATED)
async def create_poll(
    data: PollCreate,
    current_user=Depends(get_current_user),
    tenant_id: int = Depends(get_tenant_context),
    db: AsyncSession = Depends(get_db),
):
    """Create a new campus poll with defined voting choices."""
    if len(data.options) < 2:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A poll must have at least 2 options",
        )

    poll = CampusPoll(
        institution_id=tenant_id,
        creator_id=current_user.id,
        title=data.title,
        question=data.question,
        is_anonymous=data.is_anonymous,
        expires_at=data.expires_at,
    )
    db.add(poll)
    await db.commit()
    await db.refresh(poll)

    # Add options
    created_options = []
    for opt_text in data.options:
        opt = PollOption(poll_id=poll.id, text=opt_text.strip(), vote_count=0)
        db.add(opt)
        created_options.append(opt)

    await db.commit()
    for opt in created_options:
        await db.refresh(opt)

    return PollResponse(
        id=poll.id,
        institution_id=poll.institution_id,
        creator_id=poll.creator_id,
        title=poll.title,
        question=poll.question,
        is_anonymous=poll.is_anonymous,
        expires_at=poll.expires_at,
        created_at=poll.created_at,
        options=[PollOptionResponse.model_validate(o) for o in created_options],
        user_voted_option_id=None,
        total_votes=0,
    )


@router.post("/{poll_id}/vote", response_model=PollResponse)
async def cast_vote(
    poll_id: int,
    data: VoteRequest,
    current_user=Depends(get_current_user),
    tenant_id: int = Depends(get_tenant_context),
    db: AsyncSession = Depends(get_db),
):
    """Cast a vote in a campus poll. Strictly enforces 1 vote per user."""
    # Check poll exists in tenant
    poll_res = await db.execute(
        select(CampusPoll).where(and_(CampusPoll.id == poll_id, CampusPoll.institution_id == tenant_id))
    )
    poll = poll_res.scalar_one_or_none()
    if not poll:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Poll not found")

    today_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    if poll.expires_at and poll.expires_at < today_str:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="This poll has closed.")

    # Check if user already voted in this poll
    existing_vote_res = await db.execute(
        select(PollVote).where(
            and_(
                PollVote.poll_id == poll_id,
                PollVote.user_id == current_user.id,
            )
        )
    )
    if existing_vote_res.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You have already voted in this poll",
        )

    # Verify option belongs to this poll
    opt_res = await db.execute(
        select(PollOption).where(and_(PollOption.id == data.option_id, PollOption.poll_id == poll_id))
    )
    option = opt_res.scalar_one_or_none()
    if not option:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid option for this poll",
        )

    # Record vote and increment counter
    from sqlalchemy.exc import IntegrityError

    vote = PollVote(
        poll_id=poll_id,
        user_id=current_user.id,
        option_id=data.option_id,
    )
    db.add(vote)
    option.vote_count += 1
    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You have already voted in this poll",
        )

    # Re-fetch poll with updated counts
    all_opts_res = await db.execute(select(PollOption).where(PollOption.poll_id == poll.id).order_by(PollOption.id))
    options = all_opts_res.scalars().all()
    total_votes = sum(o.vote_count for o in options)

    return PollResponse(
        id=poll.id,
        institution_id=poll.institution_id,
        creator_id=poll.creator_id,
        title=poll.title,
        question=poll.question,
        is_anonymous=poll.is_anonymous,
        expires_at=poll.expires_at,
        created_at=poll.created_at,
        options=[PollOptionResponse.model_validate(o) for o in options],
        user_voted_option_id=data.option_id,
        total_votes=total_votes,
    )
