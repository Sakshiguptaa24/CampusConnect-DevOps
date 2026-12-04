from datetime import datetime, timezone
import uuid
import pandas as pd
import plotly.express as px
import streamlit as st
from sqlalchemy import and_, desc, or_, select
from sqlalchemy.exc import IntegrityError

from streamlit_ui.db_core import (
    AcademicSchedule,
    CampusPoll,
    Facility,
    FacilityBooking,
    HelpdeskTicket,
    LostFoundClaim,
    LostFoundItem,
    MarketplaceListing,
    Notification,
    PollOption,
    PollVote,
    TicketMessage,
    User,
    _facility_lock,
    async_session_maker,
    create_notification,
    normalize_hhmm,
    run_async,
)
from streamlit_ui.theme import PALETTE, badge_html, esc, render_html, style_plotly_dark


def _mask_email(email: str) -> str:
    if "@" not in email:
        return "***"
    local, dom = email.split("@", 1)
    return f"{local[:2]}***@{dom}"


# =====================================================================
# MODULE 7: FACILITIES & LABS BOOKING
# =====================================================================
def render_facilities_page(user: dict) -> None:
    tenant_id = user.get("institution_id", 1)

    st.markdown("## 🏢 Facilities & Labs Booking")
    st.caption("Inspect real-time facility schedules, reserve labs or seminar halls with conflict prevention, and manage bookings.")

    t_browse, t_my = st.tabs(["🏛️ Discover & Book Facility", "📅 My Bookings"])

    with t_browse:
        type_filter = st.selectbox("Filter Facility Type", ["All", "seminar_hall", "lab", "meeting_room", "sports_court", "equipment"])

        async def _load_facs():
            async with async_session_maker() as db:
                q = select(Facility).where(Facility.institution_id == tenant_id, Facility.is_available == True)
                if type_filter != "All":
                    q = q.where(Facility.type == type_filter)
                facs = (await db.execute(q.order_by(Facility.name))).scalars().all()
                active_bks = (
                    await db.execute(
                        select(FacilityBooking).where(
                            FacilityBooking.institution_id == tenant_id,
                            FacilityBooking.status.in_(["confirmed", "pending"]),
                        )
                    )
                ).scalars().all()
                return facs, active_bks

        facs, active_bks = run_async(_load_facs())
        if not facs:
            st.info("No facilities listed for your institution yet.")
        else:
            for fac in facs:
                fac_bookings = [b for b in active_bks if b.facility_id == fac.id]
                render_html(
                    f"""
                    <div class="cc-card">
                        <div style="display:flex;justify-content:space-between;flex-wrap:wrap;gap:8px;">
                            {badge_html(fac.type.replace('_', ' ').title(), "violet")}
                            {badge_html(f"Capacity: {fac.capacity}", "cyan")}
                        </div>
                        <h3 style="margin:0.65rem 0 0.25rem 0;">{esc(fac.name)}</h3>
                        <div class="cc-muted">📍 {esc(fac.location)} • {len(fac_bookings)} upcoming active slot(s)</div>
                    </div>
                    """
                )

                with st.expander(f"📅 Reserve {fac.name} / Inspect Availability", expanded=False):
                    if fac_bookings:
                        st.markdown("**Currently Reserved Slots:**")
                        for b in sorted(fac_bookings, key=lambda x: (x.date, x.start_time)):
                            st.caption(f"• `{b.date}` `{b.start_time} - {b.end_time}` ({esc(b.purpose)}) — `{b.status.upper()}`")
                    else:
                        st.caption("All slots currently open!")

                    with st.form(f"book_fac_{fac.id}", clear_on_submit=True):
                        bc1, bc2, bc3 = st.columns(3)
                        with bc1:
                            b_date = st.date_input("Date", min_value=datetime.now().date(), key=f"fdate_{fac.id}")
                        with bc2:
                            b_start = st.text_input("Start (24h HH:MM)", value="14:00", key=f"fstart_{fac.id}")
                        with bc3:
                            b_end = st.text_input("End (24h HH:MM)", value="16:00", key=f"fend_{fac.id}")
                        b_purpose = st.text_input("Purpose *", placeholder="e.g. Robotics Team Sprint Review", key=f"fpurp_{fac.id}")

                        if st.form_submit_button("Reserve Time Slot", type="primary"):
                            norm_start = normalize_hhmm(b_start)
                            norm_end = normalize_hhmm(b_end)
                            d_str = str(b_date)
                            if not b_purpose.strip():
                                st.error("Please provide a booking purpose.")
                            elif not norm_start or not norm_end:
                                st.error("Start and End times must be valid 24-hour HH:MM values (e.g. 09:00, 14:30).")
                            elif norm_start >= norm_end:
                                st.error("End time must be strictly after start time.")
                            else:
                                async def _book_slot(fid=fac.id):
                                    async with _facility_lock:
                                        async with async_session_maker() as db:
                                            f_row = (
                                                await db.execute(
                                                    select(Facility).where(
                                                        and_(Facility.id == fid, Facility.institution_id == tenant_id, Facility.is_available == True)
                                                    )
                                                )
                                            ).scalar_one_or_none()
                                            if not f_row:
                                                return False, "Facility is unavailable or outside your institution."
                                            existing = (
                                                await db.execute(
                                                    select(FacilityBooking).where(
                                                        and_(
                                                            FacilityBooking.facility_id == fid,
                                                            FacilityBooking.institution_id == tenant_id,
                                                            FacilityBooking.date == d_str,
                                                            FacilityBooking.status.in_(["confirmed", "pending"]),
                                                        )
                                                    )
                                                )
                                            ).scalars().all()
                                            for ex in existing:
                                                if norm_start < ex.end_time and norm_end > ex.start_time:
                                                    return False, f"Time slot conflicts with an existing booking ({ex.start_time}-{ex.end_time})."
                                            db.add(
                                                FacilityBooking(
                                                    facility_id=fid,
                                                    institution_id=tenant_id,
                                                    user_id=user["id"],
                                                    date=d_str,
                                                    start_time=norm_start,
                                                    end_time=norm_end,
                                                    purpose=b_purpose.strip(),
                                                    status="confirmed",
                                                )
                                            )
                                            await create_notification(
                                                db,
                                                institution_id=tenant_id,
                                                user_id=user["id"],
                                                title=f"Booking Confirmed: {f_row.name}",
                                                message=f"Reserved {f_row.name} on {d_str} ({norm_start}-{norm_end}).",
                                                notif_type="booking",
                                                link="/facilities",
                                            )
                                            await db.commit()
                                            return True, f"Booked {f_row.name} on {d_str} ({norm_start}-{norm_end})!"

                                ok, msg = run_async(_book_slot())
                                if ok:
                                    st.success(msg)
                                    st.rerun()
                                else:
                                    st.error(msg)

    with t_my:
        async def _load_my_bookings():
            async with async_session_maker() as db:
                return (
                    await db.execute(
                        select(FacilityBooking, Facility.name)
                        .join(Facility, FacilityBooking.facility_id == Facility.id)
                        .where(FacilityBooking.institution_id == tenant_id, FacilityBooking.user_id == user["id"])
                        .order_by(desc(FacilityBooking.created_at))
                    )
                ).all()

        my_bks = run_async(_load_my_bookings())
        if not my_bks:
            st.info("You have not booked any facilities yet.")
        for bk, fname in my_bks:
            tone = "emerald" if bk.status == "confirmed" else ("rose" if bk.status == "cancelled" else "amber")
            render_html(
                f"""
                <div class="cc-card">
                    <div style="display:flex;justify-content:space-between;align-items:center;">
                        <strong>{esc(fname)}</strong>
                        {badge_html(bk.status.upper(), tone)}
                    </div>
                    <div class="cc-muted" style="margin-top:0.35rem;">📅 {esc(bk.date)} • ⏰ {esc(bk.start_time)} - {esc(bk.end_time)} • {esc(bk.purpose)}</div>
                </div>
                """
            )
            if bk.status in ("confirmed", "pending"):
                if st.button("❌ Cancel Booking", key=f"can_bk_{bk.id}"):
                    async def _cancel_bk(bid=bk.id):
                        async with async_session_maker() as db:
                            obj = (
                                await db.execute(
                                    select(FacilityBooking).where(
                                        and_(
                                            FacilityBooking.id == bid,
                                            FacilityBooking.institution_id == tenant_id,
                                            FacilityBooking.user_id == user["id"],
                                        )
                                    )
                                )
                            ).scalar_one_or_none()
                            if obj and obj.status in ("confirmed", "pending"):
                                obj.status = "cancelled"
                                await db.commit()
                    run_async(_cancel_bk())
                    st.rerun()


# =====================================================================
# MODULE 8: CAMPUS HELPDESK
# =====================================================================
def render_helpdesk_page(user: dict) -> None:
    tenant_id = user.get("institution_id", 1)
    is_admin = bool(user.get("is_admin") or user.get("role") in ("institution_admin", "super_admin"))

    st.markdown("## 🎫 Campus Helpdesk & Support")
    st.caption("Submit IT, hostel, academic, or campus infrastructure tickets and collaborate on resolution threads.")

    with st.expander("➕ Submit New Helpdesk Ticket", expanded=False):
        with st.form("create_ticket_form", clear_on_submit=True):
            hc1, hc2 = st.columns(2)
            with hc1:
                t_cat = st.selectbox("Category", ["it", "hostel", "academics", "infra", "admin", "other"])
            with hc2:
                t_pri = st.selectbox("Priority", ["medium", "low", "high", "urgent"])
            t_title = st.text_input("Subject *")
            t_desc = st.text_area("Describe your issue *")
            if st.form_submit_button("Submit Support Ticket", type="primary"):
                if not t_title.strip() or not t_desc.strip():
                    st.error("Title and description are required.")
                else:
                    tkt_num = f"TKT-{uuid.uuid4().hex[:6].upper()}"

                    async def _create_ticket():
                        async with async_session_maker() as db:
                            tkt = HelpdeskTicket(
                                institution_id=tenant_id,
                                ticket_number=tkt_num,
                                user_id=user["id"],
                                category=t_cat,
                                priority=t_pri,
                                title=t_title.strip(),
                                description=t_desc.strip(),
                                status="open",
                            )
                            db.add(tkt)
                            await db.flush()
                            await create_notification(
                                db,
                                institution_id=tenant_id,
                                user_id=user["id"],
                                title=f"Ticket Submitted: {tkt_num}",
                                message=f"Your helpdesk ticket '{t_title.strip()}' is open.",
                                notif_type="ticket",
                                link="/helpdesk",
                            )
                            await db.commit()
                    run_async(_create_ticket())
                    st.success(f"Support ticket {tkt_num} created!")
                    st.rerun()

    st_filter = st.selectbox("Filter Status", ["All", "open", "in_progress", "resolved", "closed"])

    async def _load_tickets():
        async with async_session_maker() as db:
            q = select(HelpdeskTicket).where(HelpdeskTicket.institution_id == tenant_id)
            if not is_admin:
                q = q.where(HelpdeskTicket.user_id == user["id"])
            if st_filter != "All":
                q = q.where(HelpdeskTicket.status == st_filter)
            tkts = (await db.execute(q.order_by(desc(HelpdeskTicket.created_at)))).scalars().all()
            tids = [t.id for t in tkts]
            msgs_map: dict[int, list] = {}
            if tids:
                m_rows = (
                    await db.execute(
                        select(TicketMessage, User.full_name)
                        .join(User, TicketMessage.sender_id == User.id)
                        .where(TicketMessage.ticket_id.in_(tids))
                        .order_by(TicketMessage.created_at.asc())
                    )
                ).all()
                for m, sname in m_rows:
                    msgs_map.setdefault(m.ticket_id, []).append((m, sname))
            return tkts, msgs_map

    tickets, msgs_map = run_async(_load_tickets())
    if not tickets:
        st.info("No helpdesk tickets found.")
        return

    for t in tickets:
        st_tone = {"open": "amber", "in_progress": "cyan", "resolved": "emerald", "closed": "violet"}.get(t.status, "violet")
        pri_tone = {"urgent": "rose", "high": "amber", "medium": "cyan", "low": "violet"}.get(t.priority, "violet")
        render_html(
            f"""
            <div class="cc-card">
                <div style="display:flex;justify-content:space-between;flex-wrap:wrap;gap:8px;">
                    <div style="display:flex;gap:6px;">
                        {badge_html(t.ticket_number, "violet")}
                        {badge_html(t.status.replace('_', ' ').upper(), st_tone)}
                        {badge_html(t.priority.upper(), pri_tone)}
                    </div>
                    <span class="cc-muted">Category: {esc(t.category.upper())}</span>
                </div>
                <h4 style="margin:0.6rem 0 0.25rem 0;">{esc(t.title)}</h4>
                <p class="cc-muted" style="margin:0;">{esc(t.description)}</p>
            </div>
            """
        )

        t_msgs = msgs_map.get(t.id, [])
        with st.expander(f"💬 Ticket Thread ({len(t_msgs)} messages) & Status Actions", expanded=False):
            for m_obj, s_name in t_msgs:
                st.markdown(f"**{esc(s_name)}** `{m_obj.created_at.strftime('%Y-%m-%d %H:%M')}`: {esc(m_obj.message)}")
            if t.status == "closed":
                st.caption("Ticket is closed.")
            else:
                with st.form(f"reply_tkt_{t.id}", clear_on_submit=True):
                    reply_txt = st.text_input("Add a reply", key=f"tkt_rep_in_{t.id}")
                    sent = st.form_submit_button("Send Reply", type="primary")
                    if sent:
                        if not reply_txt.strip():
                            st.warning("Reply message cannot be empty.")
                        else:
                            async def _send_reply(tid=t.id, txt=reply_txt.strip()):
                                async with async_session_maker() as db:
                                    t_row = (
                                        await db.execute(
                                            select(HelpdeskTicket).where(
                                                and_(HelpdeskTicket.id == tid, HelpdeskTicket.institution_id == tenant_id)
                                            )
                                        )
                                    ).scalar_one_or_none()
                                    if t_row and t_row.status != "closed" and (t_row.user_id == user["id"] or is_admin):
                                        db.add(TicketMessage(ticket_id=tid, sender_id=user["id"], message=txt))
                                        t_row.updated_at = datetime.now(timezone.utc)
                                        await db.commit()
                            run_async(_send_reply())
                            st.rerun()

            if is_admin:
                new_st = st.selectbox(
                    "Admin Status Update",
                    ["open", "in_progress", "resolved", "closed"],
                    index=["open", "in_progress", "resolved", "closed"].index(t.status),
                    key=f"adm_st_{t.id}",
                )
                if st.button("Update Status", key=f"btn_adm_st_{t.id}"):
                    async def _upd_st(tid=t.id, ns=new_st):
                        if not is_admin:
                            return
                        async with async_session_maker() as db:
                            row = (
                                await db.execute(
                                    select(HelpdeskTicket).where(and_(HelpdeskTicket.id == tid, HelpdeskTicket.institution_id == tenant_id))
                                )
                            ).scalar_one_or_none()
                            if row:
                                row.status = ns
                                if ns in ("resolved", "closed"):
                                    row.resolved_at = datetime.now(timezone.utc)
                                await create_notification(
                                    db,
                                    institution_id=tenant_id,
                                    user_id=row.user_id,
                                    title=f"Ticket {row.ticket_number} {ns.title()}",
                                    message=f"Ticket '{row.title}' updated to {ns}.",
                                    notif_type="ticket",
                                    link="/helpdesk",
                                )
                                await db.commit()
                    run_async(_upd_st())
                    st.rerun()
            elif t.user_id == user["id"] and t.status in ("open", "in_progress"):
                if st.button("✅ Mark Issue Resolved / Close", key=f"close_tkt_{t.id}"):
                    async def _close_own(tid=t.id):
                        async with async_session_maker() as db:
                            row = (
                                await db.execute(
                                    select(HelpdeskTicket).where(
                                        and_(
                                            HelpdeskTicket.id == tid,
                                            HelpdeskTicket.institution_id == tenant_id,
                                            HelpdeskTicket.user_id == user["id"],
                                        )
                                    )
                                )
                            ).scalar_one_or_none()
                            if row:
                                row.status = "closed"
                                row.resolved_at = datetime.now(timezone.utc)
                                await db.commit()
                    run_async(_close_own())
                    st.rerun()


# =====================================================================
# MODULE 9: LOST & FOUND
# =====================================================================
def render_lost_found_page(user: dict) -> None:
    tenant_id = user.get("institution_id", 1)

    st.markdown("## 🔎 Lost & Found Exchange")
    st.caption("Report misplaced or discovered campus belongings with privacy-masked contacts and verified claims.")

    with st.expander("➕ Report Lost or Found Item", expanded=False):
        with st.form("report_lf_form", clear_on_submit=True):
            lc1, lc2, lc3 = st.columns(3)
            with lc1:
                lf_type = st.selectbox("Report Type", ["lost", "found"])
            with lc2:
                lf_cat = st.selectbox("Item Category", ["electronics", "keys_cards", "stationery", "clothing", "other"])
            with lc3:
                lf_date = st.date_input("Date Observed", max_value=datetime.now().date())
            lf_title = st.text_input("Item Title *", placeholder="e.g. Black Dell USB-C Charger")
            lf_loc = st.text_input("Location *", placeholder="e.g. Central Library Reading Room")
            lf_desc = st.text_area("Identifying Details *")
            if st.form_submit_button("Publish Report", type="primary"):
                if not lf_title.strip() or not lf_loc.strip() or not lf_desc.strip():
                    st.error("All fields are required.")
                else:
                    async def _create_lf():
                        async with async_session_maker() as db:
                            db.add(
                                LostFoundItem(
                                    institution_id=tenant_id,
                                    reporter_id=user["id"],
                                    type=lf_type,
                                    category=lf_cat,
                                    title=lf_title.strip(),
                                    description=lf_desc.strip(),
                                    location=lf_loc.strip(),
                                    date_reported=str(lf_date),
                                    status="open",
                                    contact_masked=_mask_email(user["email"]),
                                )
                            )
                            await db.commit()
                    run_async(_create_lf())
                    st.success("Item listed in campus Lost & Found!")
                    st.rerun()

    c1, c2, c3 = st.columns([2, 1, 1])
    with c1:
        q = st.text_input("🔍 Search items", placeholder="Wallet, AirPods, ID Card...")
    with c2:
        t_sel = st.selectbox("Listing Type", ["All", "lost", "found"])
    with c3:
        s_sel = st.selectbox("Status", ["All", "open", "claimed", "resolved"])

    async def _load_lf():
        async with async_session_maker() as db:
            query = select(LostFoundItem).where(LostFoundItem.institution_id == tenant_id)
            if t_sel != "All":
                query = query.where(LostFoundItem.type == t_sel)
            if s_sel != "All":
                query = query.where(LostFoundItem.status == s_sel)
            if q.strip():
                query = query.where(
                    or_(
                        LostFoundItem.title.ilike(f"%{q.strip()}%"),
                        LostFoundItem.description.ilike(f"%{q.strip()}%"),
                        LostFoundItem.location.ilike(f"%{q.strip()}%"),
                    )
                )
            items = (await db.execute(query.order_by(desc(LostFoundItem.created_at)))).scalars().all()
            iids = [i.id for i in items]
            claims_map: dict[int, list] = {}
            if iids:
                c_rows = (
                    await db.execute(
                        select(LostFoundClaim, User.full_name)
                        .join(User, LostFoundClaim.claimant_id == User.id)
                        .where(LostFoundClaim.item_id.in_(iids))
                    )
                ).all()
                for cl, cname in c_rows:
                    claims_map.setdefault(cl.item_id, []).append((cl, cname))
            return items, claims_map

    items, claims_map = run_async(_load_lf())
    if not items:
        st.info("No lost or found listings match your search.")
        return

    for it in items:
        t_tone = "rose" if it.type == "lost" else "emerald"
        s_tone = {"open": "cyan", "claimed": "amber", "resolved": "emerald"}.get(it.status, "violet")
        render_html(
            f"""
            <div class="cc-card">
                <div style="display:flex;justify-content:space-between;flex-wrap:wrap;gap:8px;">
                    <div style="display:flex;gap:6px;">
                        {badge_html(it.type.upper(), t_tone)}
                        {badge_html(it.category.replace('_', ' ').title(), "violet")}
                        {badge_html(it.status.upper(), s_tone)}
                    </div>
                    <span class="cc-muted">📅 {esc(it.date_reported)} • 📍 {esc(it.location)}</span>
                </div>
                <h4 style="margin:0.6rem 0 0.25rem 0;">{esc(it.title)}</h4>
                <p class="cc-muted" style="margin:0;">{esc(it.description)}</p>
                <div class="cc-muted" style="margin-top:0.45rem;">Privacy Contact: <code>{esc(it.contact_masked or '***')}</code></div>
            </div>
            """
        )

        it_claims = claims_map.get(it.id, [])
        already_claimed_by_me = any(cl_obj.claimant_id == user["id"] for cl_obj, _ in it_claims)
        if it.status != "resolved":
            with st.expander(f"🤝 Ownership Claims ({len(it_claims)}) & Resolution", expanded=False):
                for cl_obj, cl_name in it_claims:
                    st.markdown(f"- **{esc(cl_name)}** (`{cl_obj.status.upper()}`): {esc(cl_obj.verification_details)}")
                if it.reporter_id != user["id"]:
                    if already_claimed_by_me:
                        st.info("You already submitted an ownership claim for this listing.")
                    else:
                        with st.form(f"claim_form_{it.id}", clear_on_submit=True):
                            ver_txt = st.text_area("Verification proof (color, serial, contents, sticker, etc.)", key=f"cl_txt_{it.id}")
                            if st.form_submit_button("Submit Ownership Claim", type="primary"):
                                if not ver_txt.strip():
                                    st.error("Verification details are required.")
                                else:
                                    async def _submit_claim(item_id=it.id, details=ver_txt.strip()):
                                        async with async_session_maker() as db:
                                            row = (
                                                await db.execute(
                                                    select(LostFoundItem).where(
                                                        and_(LostFoundItem.id == item_id, LostFoundItem.institution_id == tenant_id)
                                                    )
                                                )
                                            ).scalar_one_or_none()
                                            if not row or row.status == "resolved":
                                                return False, "Listing is unavailable or already resolved."
                                            if row.reporter_id == user["id"]:
                                                return False, "You cannot claim your own listing."
                                            dup = (
                                                await db.execute(
                                                    select(LostFoundClaim).where(
                                                        and_(LostFoundClaim.item_id == item_id, LostFoundClaim.claimant_id == user["id"])
                                                    )
                                                )
                                            ).scalar_one_or_none()
                                            if dup:
                                                return False, "You already submitted a claim for this item."
                                            db.add(LostFoundClaim(item_id=row.id, claimant_id=user["id"], verification_details=details))
                                            if row.status == "open":
                                                row.status = "claimed"
                                            await create_notification(
                                                db,
                                                institution_id=tenant_id,
                                                user_id=row.reporter_id,
                                                title=f"Claim Received: {row.title}",
                                                message=f"{user['full_name']} submitted an ownership claim.",
                                                link="/lost-found",
                                            )
                                            await db.commit()
                                            return True, "Ownership claim submitted and reporter notified!"
                                    ok, msg = run_async(_submit_claim())
                                    if ok:
                                        st.success(msg)
                                        st.rerun()
                                    else:
                                        st.error(msg)
                if it.reporter_id == user["id"] or user.get("is_admin"):
                    if st.button("✅ Mark Item Resolved / Returned", key=f"res_lf_{it.id}"):
                        async def _res_lf(iid=it.id):
                            async with async_session_maker() as db:
                                row = (
                                    await db.execute(
                                        select(LostFoundItem).where(and_(LostFoundItem.id == iid, LostFoundItem.institution_id == tenant_id))
                                    )
                                ).scalar_one_or_none()
                                if row and (row.reporter_id == user["id"] or user.get("is_admin")):
                                    row.status = "resolved"
                                    await db.commit()
                        run_async(_res_lf())
                        st.rerun()


# =====================================================================
# MODULE 11: ACADEMIC PLANNER
# =====================================================================
def render_planner_page(user: dict) -> None:
    tenant_id = user.get("institution_id", 1)

    st.markdown("## 🗓️ Academic Planner & Schedule")
    st.caption("Organize classes, exam dates, assignment deadlines, track completion status, and view your calendar.")

    with st.expander("➕ Add Class, Exam, or Deadline", expanded=False):
        with st.form("add_planner_form", clear_on_submit=True):
            pc1, pc2, pc3 = st.columns(3)
            with pc1:
                p_title = st.text_input("Title *", placeholder="e.g. Distributed Systems Quiz 2")
                p_type = st.selectbox("Type", ["assignment", "exam", "class", "holiday"])
            with pc2:
                p_date = st.date_input("Date", value=datetime.now().date())
                p_day = p_date.strftime("%A")
            with pc3:
                p_start = st.text_input("Start (24h HH:MM)", value="09:00")
                p_end = st.text_input("End (24h HH:MM)", value="10:30")
            p_loc = st.text_input("Location / Room", placeholder="e.g. Lecture Hall C")
            p_notes = st.text_area("Notes / Syllabus")
            if st.form_submit_button("Add to Planner", type="primary"):
                ns = normalize_hhmm(p_start)
                ne = normalize_hhmm(p_end)
                if not p_title.strip():
                    st.error("Title is required.")
                elif not ns or not ne:
                    st.error("Start and End times must be in valid 24-hour HH:MM format (e.g. 09:00).")
                elif ns >= ne:
                    st.error("End time must be after start time.")
                else:
                    async def _add_sched():
                        async with async_session_maker() as db:
                            db.add(
                                AcademicSchedule(
                                    institution_id=tenant_id,
                                    user_id=user["id"],
                                    title=p_title.strip(),
                                    type=p_type,
                                    day_of_week=p_day,
                                    date=str(p_date),
                                    start_time=ns,
                                    end_time=ne,
                                    location=p_loc.strip() or None,
                                    notes=p_notes.strip() or None,
                                    is_completed=False,
                                )
                            )
                            await db.commit()
                    run_async(_add_sched())
                    st.success("Planner item added!")
                    st.rerun()

    async def _load_planner():
        async with async_session_maker() as db:
            return (
                await db.execute(
                    select(AcademicSchedule)
                    .where(AcademicSchedule.institution_id == tenant_id, AcademicSchedule.user_id == user["id"])
                    .order_by(AcademicSchedule.date.asc(), AcademicSchedule.start_time.asc())
                )
            ).scalars().all()

    items = run_async(_load_planner())
    completed = sum(1 for it in items if getattr(it, "is_completed", False))
    pending = len(items) - completed

    t_list, t_cal = st.tabs(["✅ Tasks & Deadlines", "📅 Calendar & Weekly Agenda"])
    with t_list:
        if not items:
            st.info("Your Academic Planner is empty. Add your classes or upcoming deadlines above!")
        else:
            mc1, mc2 = st.columns([2.2, 1])
            with mc1:
                for it in items:
                    done = bool(getattr(it, "is_completed", False))
                    tone = "emerald" if done else {"exam": "rose", "assignment": "amber", "class": "cyan"}.get(it.type, "violet")
                    notes_part = f" • {esc(it.notes)}" if it.notes else ""
                    strike = "text-decoration:line-through;opacity:0.7;" if done else ""
                    render_html(
                        f"""
                        <div class="cc-card">
                            <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:6px;">
                                <div style="display:flex;gap:6px;">
                                    {badge_html(it.type.upper(), tone)}
                                    {badge_html("Completed" if done else "Pending", "emerald" if done else "amber")}
                                </div>
                                <span class="cc-muted">📅 {esc(it.date or it.day_of_week or '')} • ⏰ {esc(it.start_time)}-{esc(it.end_time)}</span>
                            </div>
                            <h4 style="margin:0.55rem 0 0.2rem 0;{strike}">{esc(it.title)}</h4>
                            <div class="cc-muted">📍 {esc(it.location or 'Campus / Online')}{notes_part}</div>
                        </div>
                        """
                    )
                    b1, b2 = st.columns(2)
                    with b1:
                        lbl = "↩️ Mark Pending" if done else "✅ Mark Completed"
                        if st.button(lbl, key=f"tog_pl_{it.id}", use_container_width=True):
                            async def _tog_pl(pid=it.id):
                                async with async_session_maker() as db:
                                    row = (
                                        await db.execute(
                                            select(AcademicSchedule).where(
                                                and_(
                                                    AcademicSchedule.id == pid,
                                                    AcademicSchedule.institution_id == tenant_id,
                                                    AcademicSchedule.user_id == user["id"],
                                                )
                                            )
                                        )
                                    ).scalar_one_or_none()
                                    if row:
                                        row.is_completed = not bool(row.is_completed)
                                        await db.commit()
                            run_async(_tog_pl())
                            st.rerun()
                    with b2:
                        if st.button("🗑️ Delete", key=f"del_pl_{it.id}", use_container_width=True):
                            async def _del_pl(pid=it.id):
                                async with async_session_maker() as db:
                                    row = (
                                        await db.execute(
                                            select(AcademicSchedule).where(
                                                and_(
                                                    AcademicSchedule.id == pid,
                                                    AcademicSchedule.institution_id == tenant_id,
                                                    AcademicSchedule.user_id == user["id"],
                                                )
                                            )
                                        )
                                    ).scalar_one_or_none()
                                    if row:
                                        await db.delete(row)
                                        await db.commit()
                            run_async(_del_pl())
                            st.rerun()
            with mc2:
                df_pie = pd.DataFrame([{"Status": "Completed", "Count": completed}, {"Status": "Pending", "Count": pending}])
                fig = px.pie(df_pie, names="Status", values="Count", hole=0.55, color_discrete_sequence=[PALETTE["emerald"], PALETTE["violet"]])
                fig.update_layout(title="Task Completion", height=280)
                st.plotly_chart(style_plotly_dark(fig), use_container_width=True)

    with t_cal:
        days_order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
        by_day: dict[str, list] = {}
        for it in items:
            key = it.day_of_week or (datetime.strptime(it.date, "%Y-%m-%d").strftime("%A") if it.date else "Scheduled")
            by_day.setdefault(key, []).append(it)
        ordered_keys = [d for d in days_order if d in by_day] + [k for k in by_day if k not in days_order]
        if not ordered_keys:
            st.info("No scheduled calendar blocks yet.")
        else:
            cal_cols = st.columns(min(4, max(1, len(ordered_keys))))
            for idx, day_name in enumerate(ordered_keys):
                with cal_cols[idx % len(cal_cols)]:
                    blocks = "".join(
                        f"<div style='padding:8px;border-radius:8px;background:#090D16;border:1px solid #263247;margin-top:8px;'>"
                        f"<div style='font-weight:700;font-size:0.86rem;'>{'✅ ' if getattr(it, 'is_completed', False) else ''}{esc(it.title)}</div>"
                        f"<div class='cc-muted'>{esc(it.start_time)}-{esc(it.end_time)} • {esc(it.date or '')}</div></div>"
                        for it in sorted(by_day[day_name], key=lambda x: (x.date or "", x.start_time))
                    )
                    render_html(f"<div class='cc-card'><strong>{esc(day_name)}</strong>{blocks}</div>")


# =====================================================================
# MODULE 12: STUDENT MARKETPLACE
# =====================================================================
def render_marketplace_page(user: dict) -> None:
    tenant_id = user.get("institution_id", 1)

    st.markdown("## 🛍️ Campus Student Marketplace (₹0 Platform Fee)")
    st.caption("Peer-to-peer textbooks, calculators, and hostel essentials strictly within your institution.")

    with st.expander("➕ List Item for Sale", expanded=False):
        with st.form("create_mkt_form", clear_on_submit=True):
            mc1, mc2 = st.columns(2)
            with mc1:
                m_title = st.text_input("Item Title *", placeholder="e.g. CLRS Algorithms 4th Edition")
                m_cat = st.selectbox("Category", ["textbook", "calculator", "hostel_gear", "stationery", "other"])
            with mc2:
                m_price = st.number_input("Price (₹)", min_value=0, max_value=100000, value=350)
                m_cond = st.selectbox("Condition", ["like_new", "good", "new", "fair"])
            m_desc = st.text_area("Item Details *")
            if st.form_submit_button("Publish Listing", type="primary"):
                if not m_title.strip() or not m_desc.strip():
                    st.error("Title and description are required.")
                elif m_price < 0:
                    st.error("Price cannot be negative.")
                else:
                    async def _create_mkt():
                        async with async_session_maker() as db:
                            db.add(
                                MarketplaceListing(
                                    institution_id=tenant_id,
                                    seller_id=user["id"],
                                    title=m_title.strip(),
                                    description=m_desc.strip(),
                                    category=m_cat,
                                    price=int(m_price),
                                    condition=m_cond,
                                    status="available",
                                )
                            )
                            await db.commit()
                    run_async(_create_mkt())
                    st.success("Listing published!")
                    st.rerun()

    fc1, fc2, fc3 = st.columns([2, 1, 1])
    with fc1:
        q = st.text_input("🔍 Search marketplace", placeholder="Algorithms, Calculator, Stand...")
    with fc2:
        cat_sel = st.selectbox("Category", ["All", "textbook", "calculator", "hostel_gear", "stationery", "other"])
    with fc3:
        st_sel = st.selectbox("Availability", ["All", "available", "reserved", "sold"])

    async def _load_mkt():
        async with async_session_maker() as db:
            query = (
                select(MarketplaceListing, User.full_name)
                .join(User, MarketplaceListing.seller_id == User.id)
                .where(MarketplaceListing.institution_id == tenant_id)
            )
            if cat_sel != "All":
                query = query.where(MarketplaceListing.category == cat_sel)
            if st_sel != "All":
                query = query.where(MarketplaceListing.status == st_sel)
            if q.strip():
                query = query.where(
                    or_(
                        MarketplaceListing.title.ilike(f"%{q.strip()}%"),
                        MarketplaceListing.description.ilike(f"%{q.strip()}%"),
                    )
                )
            return (await db.execute(query.order_by(desc(MarketplaceListing.created_at)))).all()

    listings = run_async(_load_mkt())
    if not listings:
        st.info("No marketplace listings match your filter.")
        return

    cols = st.columns(2)
    for idx, (item, seller_name) in enumerate(listings):
        s_tone = {"available": "emerald", "reserved": "amber", "sold": "rose"}.get(item.status, "violet")
        with cols[idx % 2]:
            render_html(
                f"""
                <div class="cc-card">
                    <div style="display:flex;justify-content:space-between;align-items:center;">
                        <div style="display:flex;gap:6px;">
                            {badge_html(item.category.replace('_', ' ').title(), "violet")}
                            {badge_html(item.status.upper(), s_tone)}
                        </div>
                        <span style="font-size:1.25rem;font-weight:800;color:#22D3EE;">&#8377;{item.price}</span>
                    </div>
                    <h4 style="margin:0.6rem 0 0.25rem 0;">{esc(item.title)}</h4>
                    <p class="cc-muted" style="margin:0;">{esc(item.description)}</p>
                    <div class="cc-muted" style="margin-top:0.5rem;">Condition: <b>{esc(item.condition.replace('_', ' ').title())}</b> • Seller: <b>{esc(seller_name)}</b></div>
                </div>
                """
            )
            if item.seller_id == user["id"] or user.get("is_admin"):
                sc1, sc2 = st.columns([2, 1])
                with sc1:
                    next_st = st.selectbox(
                        "Status",
                        ["available", "reserved", "sold"],
                        index=["available", "reserved", "sold"].index(item.status),
                        key=f"mkt_st_{item.id}",
                    )
                    if st.button("Update Status", key=f"mkt_upd_{item.id}", use_container_width=True):
                        async def _upd_mkt(mid=item.id, ns=next_st):
                            async with async_session_maker() as db:
                                obj = (
                                    await db.execute(
                                        select(MarketplaceListing).where(
                                            and_(MarketplaceListing.id == mid, MarketplaceListing.institution_id == tenant_id)
                                        )
                                    )
                                ).scalar_one_or_none()
                                if obj and (obj.seller_id == user["id"] or user.get("is_admin")):
                                    obj.status = ns
                                    await db.commit()
                        run_async(_upd_mkt())
                        st.rerun()
                with sc2:
                    st.write("")
                    st.write("")
                    if st.button("🗑️ Delete", key=f"mkt_del_{item.id}", use_container_width=True):
                        async def _del_mkt(mid=item.id):
                            async with async_session_maker() as db:
                                obj = (
                                    await db.execute(
                                        select(MarketplaceListing).where(
                                            and_(MarketplaceListing.id == mid, MarketplaceListing.institution_id == tenant_id)
                                        )
                                    )
                                ).scalar_one_or_none()
                                if obj and (obj.seller_id == user["id"] or user.get("is_admin")):
                                    await db.delete(obj)
                                    await db.commit()
                        run_async(_del_mkt())
                        st.rerun()
            elif item.status == "available":
                if st.button("✉️ Contact Seller (Send Inquiry)", key=f"mkt_msg_{item.id}", type="primary", use_container_width=True):
                    async def _notify_seller(mid=item.id):
                        async with async_session_maker() as db:
                            it_obj = (
                                await db.execute(
                                    select(MarketplaceListing).where(
                                        and_(MarketplaceListing.id == mid, MarketplaceListing.institution_id == tenant_id)
                                    )
                                )
                            ).scalar_one_or_none()
                            if not it_obj or it_obj.status != "available" or it_obj.seller_id == user["id"]:
                                return False, "Listing is no longer available."
                            title_txt = f"Buyer Inquiry: {it_obj.title}"
                            dup = (
                                await db.execute(
                                    select(Notification).where(
                                        and_(
                                            Notification.institution_id == tenant_id,
                                            Notification.user_id == it_obj.seller_id,
                                            Notification.title == title_txt,
                                            Notification.message.contains(user["email"]),
                                        )
                                    )
                                )
                            ).scalar_one_or_none()
                            if dup:
                                return True, "Your inquiry has already been delivered to the seller."
                            await create_notification(
                                db,
                                institution_id=tenant_id,
                                user_id=it_obj.seller_id,
                                title=title_txt,
                                message=f"{user['full_name']} ({user['email']}) is interested in buying '{it_obj.title}' (₹{it_obj.price}).",
                                link="/marketplace",
                            )
                            await db.commit()
                            return True, f"Inquiry sent to {seller_name} via Notification Center!"
                    ok, msg = run_async(_notify_seller())
                    if ok:
                        st.success(msg)
                    else:
                        st.error(msg)


# =====================================================================
# MODULE 13: CAMPUS POLLS
# =====================================================================
def render_polls_page(user: dict) -> None:
    tenant_id = user.get("institution_id", 1)
    today_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    st.markdown("## 🗳️ Campus Polls & Live Voting")
    st.caption("Vote in institutional polls with database-enforced single-vote integrity and live dark-theme analytics.")

    with st.expander("➕ Create New Campus Poll", expanded=False):
        with st.form("create_poll_form", clear_on_submit=True):
            pl_title = st.text_input("Poll Title *", placeholder="e.g. Tech Summit Keynote Track Preference")
            pl_q = st.text_input("Question *", placeholder="Which deep-dive track should get an extra workshop slot?")
            pl_opts = st.text_area(
                "Options (one per line, 2 to 6 options) *",
                value="Generative AI Agents\nCloud Native Kubernetes\nUI/UX Design Systems",
            )
            pc1, pc2 = st.columns(2)
            with pc1:
                pl_exp = st.date_input("Closes After (Optional)", min_value=datetime.now().date())
            with pc2:
                st.write("")
                pl_anon = st.checkbox("Anonymous voting", value=True)
            if st.form_submit_button("Launch Poll", type="primary"):
                opts = [o.strip() for o in pl_opts.splitlines() if o.strip()]
                if not pl_title.strip() or not pl_q.strip() or len(opts) < 2:
                    st.error("Title, question, and at least 2 options are required.")
                else:
                    async def _create_poll():
                        async with async_session_maker() as db:
                            poll = CampusPoll(
                                institution_id=tenant_id,
                                creator_id=user["id"],
                                title=pl_title.strip(),
                                question=pl_q.strip(),
                                is_anonymous=pl_anon,
                                expires_at=str(pl_exp),
                            )
                            db.add(poll)
                            await db.flush()
                            for opt_txt in opts[:6]:
                                db.add(PollOption(poll_id=poll.id, text=opt_txt, vote_count=0))
                            await db.commit()
                    run_async(_create_poll())
                    st.success("Campus poll launched!")
                    st.rerun()

    async def _load_polls():
        async with async_session_maker() as db:
            polls = (
                await db.execute(select(CampusPoll).where(CampusPoll.institution_id == tenant_id).order_by(desc(CampusPoll.created_at)))
            ).scalars().all()
            pids = [p.id for p in polls]
            opts_map: dict[int, list] = {}
            my_votes: dict[int, int] = {}
            if pids:
                o_rows = (await db.execute(select(PollOption).where(PollOption.poll_id.in_(pids)).order_by(PollOption.id))).scalars().all()
                for o in o_rows:
                    opts_map.setdefault(o.poll_id, []).append(o)
                v_rows = (
                    await db.execute(select(PollVote).where(PollVote.poll_id.in_(pids), PollVote.user_id == user["id"]))
                ).scalars().all()
                for v in v_rows:
                    my_votes[v.poll_id] = v.option_id
            return polls, opts_map, my_votes

    polls, opts_map, my_votes = run_async(_load_polls())
    if not polls:
        st.info("No campus polls active yet.")
        return

    for poll in polls:
        options = opts_map.get(poll.id, [])
        voted_opt = my_votes.get(poll.id)
        total_votes = sum(o.vote_count for o in options)
        is_closed = bool(poll.expires_at and poll.expires_at < today_str)
        state_badge = badge_html("Closed", "rose") if is_closed else (badge_html("Voted ✓", "emerald") if voted_opt else badge_html("Open to Vote", "violet"))

        render_html(
            f"""
            <div class="cc-card">
                <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:6px;">
                    <div style="display:flex;gap:6px;">
                        {badge_html("Anonymous" if poll.is_anonymous else "Public", "cyan")}
                        {state_badge}
                    </div>
                    <span class="cc-muted">🗳️ {total_votes} vote(s) {f'• Closes {esc(poll.expires_at)}' if poll.expires_at else ''}</span>
                </div>
                <h3 style="margin:0.6rem 0 0.2rem 0;">{esc(poll.title)}</h3>
                <p class="cc-muted" style="margin:0;">{esc(poll.question)}</p>
            </div>
            """
        )

        vc1, vc2 = st.columns([1.2, 1.5])
        with vc1:
            if is_closed:
                st.warning("This poll has closed and is no longer accepting votes.")
            elif voted_opt:
                st.success("Your vote has been recorded (1-vote-per-user enforced).")
            else:
                for opt in options:
                    if st.button(f"Vote: {opt.text}", key=f"vote_{poll.id}_{opt.id}", use_container_width=True):
                        async def _cast_vote(pid=poll.id, oid=opt.id):
                            async with async_session_maker() as db:
                                poll_row = (
                                    await db.execute(select(CampusPoll).where(and_(CampusPoll.id == pid, CampusPoll.institution_id == tenant_id)))
                                ).scalar_one_or_none()
                                if not poll_row:
                                    return False, "Poll not found."
                                if poll_row.expires_at and poll_row.expires_at < today_str:
                                    return False, "This poll has closed."
                                ex = (
                                    await db.execute(select(PollVote).where(and_(PollVote.poll_id == pid, PollVote.user_id == user["id"])))
                                ).scalar_one_or_none()
                                if ex:
                                    return False, "You have already voted in this poll."
                                opt_row = (
                                    await db.execute(select(PollOption).where(and_(PollOption.id == oid, PollOption.poll_id == pid)))
                                ).scalar_one_or_none()
                                if not opt_row:
                                    return False, "Invalid option for this poll."
                                db.add(PollVote(poll_id=pid, user_id=user["id"], option_id=oid))
                                opt_row.vote_count += 1
                                try:
                                    await db.commit()
                                except IntegrityError:
                                    await db.rollback()
                                    return False, "You have already voted in this poll."
                                return True, "Vote submitted!"
                        ok, msg = run_async(_cast_vote())
                        if ok:
                            st.success(msg)
                            st.rerun()
                        else:
                            st.error(msg)
            if poll.creator_id == user["id"] or user.get("is_admin"):
                if st.button("🗑️ Delete Poll", key=f"del_poll_{poll.id}"):
                    async def _del_poll(pid=poll.id):
                        async with async_session_maker() as db:
                            row = (
                                await db.execute(select(CampusPoll).where(and_(CampusPoll.id == pid, CampusPoll.institution_id == tenant_id)))
                            ).scalar_one_or_none()
                            if row and (row.creator_id == user["id"] or user.get("is_admin")):
                                await db.delete(row)
                                await db.commit()
                    run_async(_del_poll())
                    st.rerun()
        with vc2:
            if options:
                df_poll = pd.DataFrame([{"Option": o.text, "Votes": o.vote_count} for o in options])
                fig = px.bar(
                    df_poll,
                    x="Votes",
                    y="Option",
                    orientation="h",
                    color="Option",
                    color_discrete_sequence=[PALETTE["violet"], PALETTE["cyan"], PALETTE["emerald"], PALETTE["amber"]],
                    text="Votes",
                )
                fig.update_layout(showlegend=False, height=220)
                st.plotly_chart(style_plotly_dark(fig), use_container_width=True)
