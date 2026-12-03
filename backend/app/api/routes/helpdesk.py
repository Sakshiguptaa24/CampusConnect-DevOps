import random
from typing import List, Optional
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select, and_, desc
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_user, require_institution_admin, get_tenant_context
from app.models.helpdesk import HelpdeskTicket, TicketMessage
from app.models.user import User
from app.models.notification import Notification
from app.schemas.modules import (
    HelpdeskTicketCreate,
    HelpdeskTicketResponse,
    TicketMessageCreate,
    TicketMessageResponse,
)

router = APIRouter(prefix="/api/helpdesk", tags=["helpdesk"])


@router.get("/tickets", response_model=List[HelpdeskTicketResponse])
async def list_tickets(
    status: Optional[str] = None,
    category: Optional[str] = None,
    current_user=Depends(get_current_user),
    tenant_id: int = Depends(get_tenant_context),
    db: AsyncSession = Depends(get_db),
):
    """
    List support tickets. Students see their own tickets; admins see all tickets in the institution.
    """
    query = (
        select(HelpdeskTicket, User.full_name)
        .join(User, HelpdeskTicket.user_id == User.id)
        .where(HelpdeskTicket.institution_id == tenant_id)
    )

    # Role gating
    if current_user.role not in ["super_admin", "institution_admin"]:
        query = query.where(HelpdeskTicket.user_id == current_user.id)

    if status:
        query = query.where(HelpdeskTicket.status == status)
    if category:
        query = query.where(HelpdeskTicket.category == category)

    query = query.order_by(desc(HelpdeskTicket.created_at))
    result = await db.execute(query)

    tickets = []
    for ticket, user_name in result.all():
        resp = HelpdeskTicketResponse.model_validate(ticket)
        resp.user_name = user_name
        tickets.append(resp)
    return tickets


@router.post("/tickets", response_model=HelpdeskTicketResponse, status_code=status.HTTP_201_CREATED)
async def create_ticket(
    data: HelpdeskTicketCreate,
    current_user=Depends(get_current_user),
    tenant_id: int = Depends(get_tenant_context),
    db: AsyncSession = Depends(get_db),
):
    """Open a new support or maintenance ticket."""
    ticket_num = f"TICK-{random.randint(10000, 99999)}"
    now = datetime.now(timezone.utc)

    ticket = HelpdeskTicket(
        institution_id=tenant_id,
        ticket_number=ticket_num,
        user_id=current_user.id,
        category=data.category,
        priority=data.priority,
        title=data.title,
        description=data.description,
        status="open",
        created_at=now,
        updated_at=now,
    )
    db.add(ticket)
    await db.commit()
    await db.refresh(ticket)

    # Add initial description as the opening message
    init_msg = TicketMessage(
        ticket_id=ticket.id,
        sender_id=current_user.id,
        message=data.description,
        created_at=now,
    )
    db.add(init_msg)
    await db.commit()

    resp = HelpdeskTicketResponse.model_validate(ticket)
    resp.user_name = current_user.full_name
    return resp


@router.get("/tickets/{ticket_id}", response_model=HelpdeskTicketResponse)
async def get_ticket_details(
    ticket_id: int,
    current_user=Depends(get_current_user),
    tenant_id: int = Depends(get_tenant_context),
    db: AsyncSession = Depends(get_db),
):
    """Get complete ticket conversation thread."""
    result = await db.execute(
        select(HelpdeskTicket, User.full_name)
        .join(User, HelpdeskTicket.user_id == User.id)
        .where(and_(HelpdeskTicket.id == ticket_id, HelpdeskTicket.institution_id == tenant_id))
    )
    row = result.first()
    if not row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found")

    ticket, user_name = row
    if current_user.role not in ["super_admin", "institution_admin"] and ticket.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Cannot access other users' support tickets")

    # Fetch messages
    msg_query = await db.execute(
        select(TicketMessage, User.full_name)
        .join(User, TicketMessage.sender_id == User.id)
        .where(TicketMessage.ticket_id == ticket_id)
        .order_by(TicketMessage.created_at)
    )
    messages = []
    for msg, sender_name in msg_query.all():
        m_resp = TicketMessageResponse.model_validate(msg)
        m_resp.sender_name = sender_name
        messages.append(m_resp)

    resp = HelpdeskTicketResponse.model_validate(ticket)
    resp.user_name = user_name
    resp.messages = messages
    return resp


@router.post("/tickets/{ticket_id}/reply", response_model=TicketMessageResponse)
async def reply_to_ticket(
    ticket_id: int,
    data: TicketMessageCreate,
    current_user=Depends(get_current_user),
    tenant_id: int = Depends(get_tenant_context),
    db: AsyncSession = Depends(get_db),
):
    """Reply to an existing support ticket thread."""
    t_query = await db.execute(
        select(HelpdeskTicket).where(and_(HelpdeskTicket.id == ticket_id, HelpdeskTicket.institution_id == tenant_id))
    )
    ticket = t_query.scalar_one_or_none()
    if not ticket:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found")

    if current_user.role not in ["super_admin", "institution_admin"] and ticket.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Cannot reply to other users' tickets")

    now = datetime.now(timezone.utc)
    message = TicketMessage(
        ticket_id=ticket.id,
        sender_id=current_user.id,
        message=data.message,
        created_at=now,
    )
    db.add(message)

    # Update ticket updated_at and status if admin replies
    ticket.updated_at = now
    if current_user.role in ["super_admin", "institution_admin"] and ticket.status == "open":
        ticket.status = "in_progress"

    await db.commit()
    await db.refresh(message)

    # Notify student if admin replies
    if current_user.id != ticket.user_id:
        notif = Notification(
            institution_id=tenant_id,
            user_id=ticket.user_id,
            title=f"Update on {ticket.ticket_number}",
            message=f"Administrator responded: {data.message[:80]}...",
            type="ticket",
            link="/helpdesk",
        )
        db.add(notif)
        await db.commit()

    resp = TicketMessageResponse.model_validate(message)
    resp.sender_name = current_user.full_name
    return resp


@router.patch("/tickets/{ticket_id}/status")
async def update_ticket_status(
    ticket_id: int,
    status_val: str,
    current_user=Depends(require_institution_admin),
    tenant_id: int = Depends(get_tenant_context),
    db: AsyncSession = Depends(get_db),
):
    """Update ticket resolution status."""
    if status_val not in ["open", "in_progress", "resolved", "closed"]:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid status value")

    t_query = await db.execute(
        select(HelpdeskTicket).where(and_(HelpdeskTicket.id == ticket_id, HelpdeskTicket.institution_id == tenant_id))
    )
    ticket = t_query.scalar_one_or_none()
    if not ticket:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found")

    now = datetime.now(timezone.utc)
    ticket.status = status_val
    ticket.updated_at = now
    if status_val in ["resolved", "closed"]:
        ticket.resolved_at = now

    await db.commit()

    # Workflow notification: Notify student when status changes
    if status_val in ["resolved", "closed"]:
        notif = Notification(
            institution_id=tenant_id,
            user_id=ticket.user_id,
            title=f"Ticket {ticket.ticket_number} {status_val.capitalize()}",
            message=f"Your support ticket '{ticket.title}' has been marked as {status_val}.",
            type="ticket",
            link="/helpdesk",
        )
        db.add(notif)
        await db.commit()

    return {"id": ticket.id, "ticket_number": ticket.ticket_number, "status": ticket.status}
