from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select, and_, desc, func, or_
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_user, get_tenant_context
from app.models.student_network import StudentProfile, StudyGroup, StudyGroupMember
from app.models.user import User
from app.schemas.modules import (
    StudentProfileUpdate,
    StudentDirectoryResponse,
    StudyGroupCreate,
    StudyGroupResponse,
)

router = APIRouter(prefix="/api/network", tags=["student_network"])


@router.get("/directory", response_model=List[StudentDirectoryResponse])
async def list_student_directory(
    department: Optional[str] = None,
    skill: Optional[str] = None,
    is_mentor_only: Optional[bool] = None,
    current_user=Depends(get_current_user),
    tenant_id: int = Depends(get_tenant_context),
    db: AsyncSession = Depends(get_db),
):
    """Discover student peers and mentors within your institution."""
    query = (
        select(User, StudentProfile)
        .outerjoin(StudentProfile, User.id == StudentProfile.user_id)
        .where(
            and_(
                User.institution_id == tenant_id,
                User.is_active == True,
                or_(StudentProfile.is_directory_visible == True, StudentProfile.id.is_(None)),
            )
        )
    )

    if department:
        query = query.where(User.department == department)
    if is_mentor_only:
        query = query.where(StudentProfile.is_mentor == True)
    if skill:
        query = query.where(StudentProfile.skills.ilike(f"%{skill}%"))

    result = await db.execute(query.limit(50))
    peers = []
    for user_obj, profile in result.all():
        peers.append(
            StudentDirectoryResponse(
                id=user_obj.id,
                full_name=user_obj.full_name,
                department=user_obj.department,
                role=user_obj.role,
                bio=profile.bio if profile else None,
                skills=profile.skills if profile else None,
                interests=profile.interests if profile else None,
                is_mentor=profile.is_mentor if profile else False,
                github_url=profile.github_url if profile else None,
                linkedin_url=profile.linkedin_url if profile else None,
            )
        )
    return peers


@router.get("/profile")
async def get_my_network_profile(
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Retrieve my peer profile."""
    result = await db.execute(select(StudentProfile).where(StudentProfile.user_id == current_user.id))
    profile = result.scalar_one_or_none()
    return {
        "user_id": current_user.id,
        "full_name": current_user.full_name,
        "department": current_user.department,
        "bio": profile.bio if profile else "",
        "skills": profile.skills if profile else "",
        "interests": profile.interests if profile else "",
        "is_mentor": profile.is_mentor if profile else False,
        "github_url": profile.github_url if profile else "",
        "linkedin_url": profile.linkedin_url if profile else "",
        "is_directory_visible": profile.is_directory_visible if profile else True,
    }


@router.put("/profile")
async def update_my_network_profile(
    data: StudentProfileUpdate,
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Update my peer profile, skills, and mentorship availability."""
    result = await db.execute(select(StudentProfile).where(StudentProfile.user_id == current_user.id))
    profile = result.scalar_one_or_none()

    if not profile:
        profile = StudentProfile(
            user_id=current_user.id,
            bio=data.bio,
            skills=data.skills,
            interests=data.interests,
            is_mentor=data.is_mentor or False,
            github_url=data.github_url,
            linkedin_url=data.linkedin_url,
            is_directory_visible=data.is_directory_visible if data.is_directory_visible is not None else True,
        )
        db.add(profile)
    else:
        if data.bio is not None:
            profile.bio = data.bio
        if data.skills is not None:
            profile.skills = data.skills
        if data.interests is not None:
            profile.interests = data.interests
        if data.is_mentor is not None:
            profile.is_mentor = data.is_mentor
        if data.github_url is not None:
            profile.github_url = data.github_url
        if data.linkedin_url is not None:
            profile.linkedin_url = data.linkedin_url
        if data.is_directory_visible is not None:
            profile.is_directory_visible = data.is_directory_visible

    await db.commit()
    await db.refresh(profile)
    return {"status": "updated", "is_mentor": profile.is_mentor}


@router.get("/study-groups", response_model=List[StudyGroupResponse])
async def list_study_groups(
    current_user=Depends(get_current_user),
    tenant_id: int = Depends(get_tenant_context),
    db: AsyncSession = Depends(get_db),
):
    """List peer study groups."""
    groups_query = await db.execute(
        select(StudyGroup).where(StudyGroup.institution_id == tenant_id).order_by(desc(StudyGroup.created_at))
    )
    groups = groups_query.scalars().all()

    # Get user memberships
    user_memberships = await db.execute(
        select(StudyGroupMember.group_id).where(StudyGroupMember.user_id == current_user.id)
    )
    user_group_ids = set(user_memberships.scalars().all())

    # Get counts
    counts_query = await db.execute(
        select(StudyGroupMember.group_id, func.count(StudyGroupMember.id)).group_by(StudyGroupMember.group_id)
    )
    counts_map = dict(counts_query.all())

    resp = []
    for g in groups:
        item = StudyGroupResponse.model_validate(g)
        item.is_member = g.id in user_group_ids
        item.member_count = counts_map.get(g.id, 1)
        resp.append(item)
    return resp


@router.post("/study-groups", response_model=StudyGroupResponse, status_code=status.HTTP_201_CREATED)
async def create_study_group(
    data: StudyGroupCreate,
    current_user=Depends(get_current_user),
    tenant_id: int = Depends(get_tenant_context),
    db: AsyncSession = Depends(get_db),
):
    """Create a collaborative study group."""
    group = StudyGroup(
        institution_id=tenant_id,
        created_by=current_user.id,
        name=data.name,
        subject=data.subject,
        department=data.department,
        description=data.description,
        max_members=data.max_members,
        meeting_link=data.meeting_link,
    )
    db.add(group)
    await db.commit()
    await db.refresh(group)

    # Add creator as member
    member = StudyGroupMember(group_id=group.id, user_id=current_user.id)
    db.add(member)
    await db.commit()

    resp = StudyGroupResponse.model_validate(group)
    resp.is_member = True
    resp.member_count = 1
    return resp


@router.post("/study-groups/{group_id}/join")
async def join_or_leave_group(
    group_id: int,
    current_user=Depends(get_current_user),
    tenant_id: int = Depends(get_tenant_context),
    db: AsyncSession = Depends(get_db),
):
    """Join or leave a study group."""
    group_res = await db.execute(
        select(StudyGroup).where(and_(StudyGroup.id == group_id, StudyGroup.institution_id == tenant_id))
    )
    group = group_res.scalar_one_or_none()
    if not group:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Study group not found")

    existing = await db.execute(
        select(StudyGroupMember).where(
            and_(StudyGroupMember.group_id == group_id, StudyGroupMember.user_id == current_user.id)
        )
    )
    member = existing.scalar_one_or_none()

    if member:
        await db.delete(member)
        await db.commit()
        return {"status": "left", "group_id": group_id, "is_member": False}
    else:
        # Check capacity
        count = (
            await db.execute(select(func.count(StudyGroupMember.id)).where(StudyGroupMember.group_id == group_id))
        ).scalar_one() or 0
        if count >= group.max_members:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Study group has reached maximum member capacity ({group.max_members})",
            )

        from sqlalchemy.exc import IntegrityError

        new_member = StudyGroupMember(group_id=group_id, user_id=current_user.id)
        db.add(new_member)
        try:
            await db.commit()
        except IntegrityError:
            await db.rollback()
            return {"status": "joined", "group_id": group_id, "is_member": True}
        return {"status": "joined", "group_id": group_id, "is_member": True}
