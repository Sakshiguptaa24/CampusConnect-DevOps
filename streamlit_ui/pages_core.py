import io
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from sqlalchemy import desc, func, select

from streamlit_ui.db_core import (
    AcademicSchedule,
    Club,
    Event,
    FacilityBooking,
    HelpdeskTicket,
    Institution,
    Notification,
    User,
    async_session_maker,
    event_service,
    make_qr_image,
    navigate_to,
    registration_service,
    resolve_event_image,
    run_async,
)
from streamlit_ui.theme import (
    PALETTE,
    badge_html,
    esc,
    image_to_data_uri,
    render_kpi_card,
    render_responsive_image,
    style_plotly_dark,
)


def _status_badge(reg: dict | None, is_full: bool, seats_left: int) -> str:
    if reg:
        st_val = reg["status"]
        if st_val == "confirmed":
            return badge_html("Registered • Confirmed", "emerald")
        if st_val == "waitlisted":
            return badge_html(f"Waitlisted #{reg.get('waitlist_position', 1)}", "amber")
        if st_val == "attended":
            return badge_html("Attended", "cyan")
    if is_full:
        return badge_html("Waitlist Open", "amber")
    return badge_html(f"{seats_left} Seats Left", "emerald")


def render_dashboard_page(user: dict) -> None:
    tenant_id = user.get("institution_id", 1)

    async def _load_dashboard():
        async with async_session_maker() as db:
            inst = (await db.execute(select(Institution).where(Institution.id == tenant_id))).scalar_one_or_none()
            events, _ = await event_service.get_events(db, page_size=50, institution_id=tenant_id)
            regs = await registration_service.get_user_registrations(db, user_id=user["id"])
            unread_notifs = (
                await db.execute(
                    select(Notification)
                    .where(
                        Notification.institution_id == tenant_id,
                        Notification.user_id == user["id"],
                        Notification.is_read == False,
                    )
                    .order_by(desc(Notification.created_at))
                    .limit(6)
                )
            ).scalars().all()
            clubs_cnt = (
                await db.execute(select(func.count(Club.id)).where(Club.institution_id == tenant_id, Club.is_active == True))
            ).scalar() or 0
            bookings = (
                await db.execute(
                    select(FacilityBooking)
                    .where(FacilityBooking.institution_id == tenant_id, FacilityBooking.user_id == user["id"])
                    .order_by(desc(FacilityBooking.created_at))
                    .limit(4)
                )
            ).scalars().all()
            tickets = (
                await db.execute(
                    select(HelpdeskTicket)
                    .where(HelpdeskTicket.institution_id == tenant_id, HelpdeskTicket.user_id == user["id"])
                    .order_by(desc(HelpdeskTicket.created_at))
                    .limit(4)
                )
            ).scalars().all()
            tasks_cnt = (
                await db.execute(
                    select(func.count(AcademicSchedule.id)).where(
                        AcademicSchedule.institution_id == tenant_id,
                        AcademicSchedule.user_id == user["id"],
                    )
                )
            ).scalar() or 0
            return inst, events, regs, unread_notifs, clubs_cnt, bookings, tickets, tasks_cnt

    with st.spinner("Loading campus telemetry..."):
        inst, events, regs, unread_notifs, clubs_cnt, bookings, tickets, tasks_cnt = run_async(_load_dashboard())

    inst_name = inst.name if inst else user.get("institution_name", "CampusConnect")
    active_regs = [r for r in regs if r["status"] != "cancelled"]

    # Hero Welcome Banner
    st.markdown(
        f"""
        <div class="cc-hero">
            <div style="display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin-bottom:0.75rem;">
                {badge_html(inst_name, "violet")}
                {badge_html("CampusConnect 3.0 Workspace", "cyan")}
                {badge_html("Student Sandbox", "emerald")}
            </div>
            <h1 style="margin:0;font-size:1.85rem;">Welcome back, {esc(user['full_name'])}</h1>
            <p class="cc-muted" style="margin:0.45rem 0 0 0;font-size:0.96rem;">
                Real-time campus telemetry across events, passes, clubs, planner schedules, facilities, and notifications.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Top KPIs
    k1, k2, k3, k4 = st.columns(4)
    with k1:
        render_kpi_card("Upcoming Events", len(events), f"Active in {inst_name}")
    with k2:
        render_kpi_card("My Active Passes", len(active_regs), f"{sum(1 for r in active_regs if r['status']=='waitlisted')} waitlisted")
    with k3:
        render_kpi_card("Unread Notifications", len(unread_notifs), "Real-time campus alerts")
    with k4:
        render_kpi_card("Clubs & Planner", f"{clubs_cnt} / {tasks_cnt}", "Campus clubs / planner items")

    st.markdown("<div style='height:0.65rem;'></div>", unsafe_allow_html=True)

    # Quick Actions
    st.markdown("### ⚡ Quick Actions")
    qa1, qa2, qa3, qa4 = st.columns(4)
    with qa1:
        if st.button("🎪 Browse Campus Events", use_container_width=True, type="primary"):
            navigate_to("🎪 Campus Events")
    with qa2:
        if st.button("📰 Open Campus Feed", use_container_width=True):
            navigate_to("📰 Campus Feed")
    with qa3:
        if st.button("🏢 Book Lab or Hall", use_container_width=True):
            navigate_to("🏢 Facilities & Labs")
    with qa4:
        if st.button("🤖 Ask Campus Assistant", use_container_width=True):
            navigate_to("🤖 Campus Assistant")

    st.markdown("---")

    # Charts Row
    ch1, ch2 = st.columns(2)
    with ch1:
        st.markdown("#### 📊 Events by Category")
        if events:
            cat_counts = {}
            for ev in events:
                cat_counts[ev.category] = cat_counts.get(ev.category, 0) + 1
            df_cat = pd.DataFrame([{"Category": k, "Events": v} for k, v in cat_counts.items()])
            fig = px.bar(
                df_cat,
                x="Category",
                y="Events",
                color="Category",
                color_discrete_sequence=[PALETTE["violet"], PALETTE["cyan"], PALETTE["emerald"], PALETTE["amber"]],
                text="Events",
            )
            fig.update_layout(showlegend=False, height=290)
            st.plotly_chart(style_plotly_dark(fig), use_container_width=True)
        else:
            st.info("No active events found to plot category metrics.")

    with ch2:
        st.markdown("#### 🎟️ Event Seat Utilization")
        if events:
            df_util = pd.DataFrame(
                [
                    {
                        "Event": ev.title[:22] + ("..." if len(ev.title) > 22 else ""),
                        "Registered": ev.registered_count,
                        "Remaining": max(0, ev.capacity - ev.registered_count),
                    }
                    for ev in events[:6]
                ]
            )
            fig2 = go.Figure(
                data=[
                    go.Bar(name="Registered", x=df_util["Event"], y=df_util["Registered"], marker_color=PALETTE["violet"]),
                    go.Bar(name="Available", x=df_util["Event"], y=df_util["Remaining"], marker_color="#1E293B"),
                ]
            )
            fig2.update_layout(barmode="stack", height=290)
            st.plotly_chart(style_plotly_dark(fig2), use_container_width=True)
        else:
            st.info("No seat capacity data available yet.")

    st.markdown("---")

    # Featured Upcoming Events Strip + Timeline / Notifications
    left_col, right_col = st.columns([3, 2])
    with left_col:
        st.markdown("### 🔥 Featured Upcoming Events")
        if not events:
            st.info("No upcoming events scheduled for this campus yet.")
        else:
            preview_cols = st.columns(2)
            for idx, ev in enumerate(events[:4]):
                img_uri = image_to_data_uri(resolve_event_image(ev.title, ev.category))
                rem = max(0, ev.capacity - ev.registered_count)
                with preview_cols[idx % 2]:
                    st.markdown(
                        f"""
                        <div class="cc-event-card">
                            <div class="cc-event-img-wrap">
                                <img src="{img_uri}" alt="{esc(ev.title)}"/>
                                <div class="cc-event-overlay">
                                    <div>{badge_html(ev.category, "violet")}</div>
                                    <div style="font-size:0.78rem;color:#E2E8F0;font-weight:600;">
                                        📅 {esc(ev.date)} • ⏰ {esc(ev.time)}
                                    </div>
                                </div>
                            </div>
                            <div class="cc-event-body">
                                <div style="font-weight:700;font-size:0.98rem;color:#F8FAFC;">{esc(ev.title)}</div>
                                <div class="cc-muted" style="margin-top:0.25rem;">📍 {esc(ev.location)} • {rem} seats left</div>
                            </div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
                    if st.button("Open Event Details", key=f"dash_ev_{ev.id}", use_container_width=True):
                        navigate_to("🎪 Campus Events", selected_event_id=ev.id)

    with right_col:
        st.markdown("### 🔔 Recent Alerts & Activity Timeline")
        if unread_notifs:
            for n in unread_notifs[:3]:
                st.markdown(
                    f"""
                    <div class="cc-card" style="padding:0.9rem;">
                        <div style="display:flex;justify-content:space-between;align-items:center;">
                            <strong style="font-size:0.9rem;color:#F8FAFC;">{esc(n.title)}</strong>
                            {badge_html(n.type.upper(), "cyan")}
                        </div>
                        <div class="cc-muted" style="margin-top:0.35rem;">{esc(n.message)}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
        else:
            st.info("You're caught up — no unread notifications.")

        timeline_items = []
        for r in active_regs[:3]:
            timeline_items.append(f"🎟️ **{r['event_title']}** — `{r['status'].upper()}` ({r['event_date']})")
        for b in bookings[:2]:
            timeline_items.append(f"🏢 **Facility Booking #{b.id}** — `{b.status.upper()}` ({b.date} {b.start_time})")
        for t in tickets[:2]:
            timeline_items.append(f"🎫 **{t.ticket_number}** ({t.title}) — `{t.status.upper()}`")

        st.markdown("#### 🕒 Recent Activity")
        if timeline_items:
            for item in timeline_items:
                st.markdown(f"- {item}")
        else:
            st.caption("No recent activity recorded yet. Explore events or facilities to get started.")


def render_events_page(user: dict) -> None:
    tenant_id = user.get("institution_id", 1)

    async def _fetch_events_state():
        async with async_session_maker() as db:
            events, _ = await event_service.get_events(db, page_size=100, institution_id=tenant_id)
            regs = await registration_service.get_user_registrations(db, user_id=user["id"])
            reg_map = {r["event_id"]: r for r in regs if r["status"] != "cancelled"}
            creators = {}
            creator_ids = {ev.created_by for ev in events if ev.created_by}
            if creator_ids:
                u_rows = (await db.execute(select(User.id, User.full_name).where(User.id.in_(creator_ids)))).all()
                creators = {uid: uname for uid, uname in u_rows}
            return events, reg_map, creators

    events, reg_map, creators = run_async(_fetch_events_state())

    selected_id = st.session_state.get("selected_event_id")
    if selected_id is not None:
        target_ev = next((e for e in events if e.id == selected_id), None)
        if target_ev:
            _render_event_detail_view(user, target_ev, reg_map.get(target_ev.id), creators.get(target_ev.created_by, "Campus Organizer"))
            return
        st.session_state.selected_event_id = None

    st.markdown("## 🎪 Campus Events & Interactive Gallery")
    st.caption("Explore visual event covers, switch between Featured Spotlight and Gallery Grid, reserve seats, or view QR passes.")

    # Featured Carousel Spotlight
    if events:
        if "spotlight_idx" not in st.session_state:
            st.session_state.spotlight_idx = 0
        idx = st.session_state.spotlight_idx % len(events)
        feat = events[idx]
        feat_uri = image_to_data_uri(resolve_event_image(feat.title, feat.category))
        feat_reg = reg_map.get(feat.id)
        feat_left = max(0, feat.capacity - feat.registered_count)
        feat_full = feat.registered_count >= feat.capacity
        feat_org = creators.get(feat.created_by, "Campus Organizer")

        st.markdown("### ✨ Featured Spotlight")
        sp_img, sp_info = st.columns([3, 2])
        with sp_img:
            st.markdown(
                f"""
                <div class="cc-event-card" style="margin-bottom:0;">
                    <div class="cc-event-img-wrap">
                        <img src="{feat_uri}" alt="{esc(feat.title)}"/>
                        <div class="cc-event-overlay">
                            <div style="display:flex;gap:8px;">
                                {badge_html("Featured", "violet")}
                                {badge_html(feat.category, "cyan")}
                            </div>
                            <div style="font-size:1.15rem;font-weight:800;color:#F8FAFC;">{esc(feat.title)}</div>
                        </div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        with sp_info:
            pct = min(100, int((feat.registered_count / max(1, feat.capacity)) * 100))
            st.markdown(
                f"""
                <div class="cc-card" style="height:100%;">
                    {_status_badge(feat_reg, feat_full, feat_left)}
                    <h3 style="margin:0.75rem 0 0.35rem 0;">{esc(feat.title)}</h3>
                    <p class="cc-muted" style="line-height:1.5;">{esc(feat.description or '')}</p>
                    <div class="cc-muted" style="margin-top:0.65rem;">
                        📅 <b>{esc(feat.date)}</b> &nbsp;•&nbsp; ⏰ <b>{esc(feat.time)}</b><br/>
                        📍 <b>{esc(feat.location)}</b><br/>
                        👤 Organizer: <b>{esc(feat_org)}</b>
                    </div>
                    <div class="cc-progress-track"><div class="cc-progress-fill" style="width:{pct}%;"></div></div>
                    <div class="cc-muted">{feat.registered_count} / {feat.capacity} seats filled</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            c_prev, c_det, c_next = st.columns([1, 2, 1])
            with c_prev:
                if st.button("◀ Prev", key="sp_prev", use_container_width=True):
                    st.session_state.spotlight_idx = (idx - 1) % len(events)
                    st.rerun()
            with c_det:
                if st.button("🔍 View Details & Artwork", key="sp_open", type="primary", use_container_width=True):
                    st.session_state.selected_event_id = feat.id
                    st.rerun()
            with c_next:
                if st.button("Next ▶", key="sp_next", use_container_width=True):
                    st.session_state.spotlight_idx = (idx + 1) % len(events)
                    st.rerun()

    st.markdown("---")

    # Search, Category, Sort, Layout Controls
    fc1, fc2, fc3, fc4 = st.columns([2.2, 1.2, 1.3, 1.1])
    with fc1:
        q = st.text_input("🔍 Search events", placeholder="AI, Hackathon, Design, Cultural, Auditorium...")
    with fc2:
        cats = ["All"] + sorted({ev.category for ev in events})
        cat_sel = st.selectbox("Category", cats)
    with fc3:
        sort_by = st.selectbox("Sort By", ["Date (Soonest)", "Seats Remaining", "Most Registered", "Title (A-Z)"])
    with fc4:
        view_mode = st.radio("Layout", ["Cards", "Gallery"], horizontal=True)

    filtered = list(events)
    if q.strip():
        ql = q.strip().lower()
        filtered = [
            e
            for e in filtered
            if ql in e.title.lower() or ql in (e.description or "").lower() or ql in e.location.lower()
        ]
    if cat_sel != "All":
        filtered = [e for e in filtered if e.category == cat_sel]

    if sort_by == "Seats Remaining":
        filtered.sort(key=lambda e: max(0, e.capacity - e.registered_count), reverse=True)
    elif sort_by == "Most Registered":
        filtered.sort(key=lambda e: e.registered_count, reverse=True)
    elif sort_by == "Title (A-Z)":
        filtered.sort(key=lambda e: e.title.lower())
    else:
        filtered.sort(key=lambda e: (e.date, e.time))

    if not filtered:
        st.info("No matching events found for your filter criteria.")
        return

    cols_count = 3 if view_mode == "Gallery" else 2
    cols = st.columns(cols_count)
    for idx, ev in enumerate(filtered):
        img_uri = image_to_data_uri(resolve_event_image(ev.title, ev.category))
        reg = reg_map.get(ev.id)
        seats_left = max(0, ev.capacity - ev.registered_count)
        is_full = ev.registered_count >= ev.capacity
        org_name = creators.get(ev.created_by, "Campus Organizer")
        pct = min(100, int((ev.registered_count / max(1, ev.capacity)) * 100))

        with cols[idx % cols_count]:
            desc_snippet = "" if view_mode == "Gallery" else f"<p class='cc-muted' style='margin:0.45rem 0;'>{esc((ev.description or '')[:115])}...</p>"
            st.markdown(
                f"""
                <div class="cc-event-card">
                    <div class="cc-event-img-wrap">
                        <img src="{img_uri}" alt="{esc(ev.title)}"/>
                        <div class="cc-event-overlay">
                            <div style="display:flex;justify-content:space-between;align-items:center;">
                                {badge_html(ev.category, "violet")}
                                {_status_badge(reg, is_full, seats_left)}
                            </div>
                            <div style="font-size:0.8rem;color:#E2E8F0;font-weight:600;">
                                📅 {esc(ev.date)} • ⏰ {esc(ev.time)}
                            </div>
                        </div>
                    </div>
                    <div class="cc-event-body">
                        <h4 style="margin:0;color:#F8FAFC;font-size:1.06rem;">{esc(ev.title)}</h4>
                        {desc_snippet}
                        <div class="cc-muted" style="margin-top:0.35rem;">
                            📍 {esc(ev.location)}<br/>
                            👤 Organizer: {esc(org_name)}
                        </div>
                        <div class="cc-progress-track"><div class="cc-progress-fill" style="width:{pct}%;"></div></div>
                        <div class="cc-muted">{seats_left} of {ev.capacity} seats remaining</div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            b1, b2 = st.columns(2)
            with b1:
                if st.button("🔍 View Details", key=f"ev_det_{ev.id}", use_container_width=True):
                    st.session_state.selected_event_id = ev.id
                    st.rerun()
            with b2:
                if reg and reg["status"] in ("confirmed", "waitlisted"):
                    if st.button("❌ Cancel", key=f"ev_can_{ev.id}", use_container_width=True):
                        async def _cancel_ev(eid=ev.id):
                            async with async_session_maker() as db:
                                return await registration_service.cancel_registration(db, user_id=user["id"], event_id=eid)
                        run_async(_cancel_ev())
                        st.success("Registration cancelled and waitlist updated.")
                        st.rerun()
                elif reg and reg["status"] == "attended":
                    st.button("🎉 Attended", key=f"ev_att_{ev.id}", disabled=True, use_container_width=True)
                else:
                    lbl = "⏳ Waitlist" if is_full else "🎟️ Register"
                    if st.button(lbl, key=f"ev_reg_{ev.id}", type="primary", use_container_width=True):
                        async def _reg_ev(eid=ev.id):
                            async with async_session_maker() as db:
                                try:
                                    r = await registration_service.register_for_event(db, user_id=user["id"], event_id=eid)
                                    return True, r.status, r.waitlist_position
                                except ValueError as exc:
                                    return False, str(exc), None
                        ok, st_res, pos = run_async(_reg_ev())
                        if ok:
                            st.success(f"Registration {st_res}!" if st_res == "confirmed" else f"Added to Waitlist #{pos}")
                            st.rerun()
                        else:
                            st.error(st_res)


def _render_event_detail_view(user: dict, ev: Event, reg: dict | None, organizer_name: str) -> None:
    if st.button("← Back to All Events"):
        st.session_state.selected_event_id = None
        st.rerun()

    primary_path = resolve_event_image(ev.title, ev.category)
    hero_uri = image_to_data_uri(primary_path)
    seats_left = max(0, ev.capacity - ev.registered_count)
    is_full = ev.registered_count >= ev.capacity
    pct = min(100, int((ev.registered_count / max(1, ev.capacity)) * 100))

    st.markdown(
        f"""
        <div class="cc-event-card">
            <div class="cc-event-img-wrap" style="max-height:380px;">
                <img src="{hero_uri}" alt="{esc(ev.title)}"/>
                <div class="cc-event-overlay">
                    <div style="display:flex;gap:8px;flex-wrap:wrap;">
                        {badge_html(ev.category, "violet")}
                        {_status_badge(reg, is_full, seats_left)}
                    </div>
                    <div>
                        <h1 style="margin:0;color:#F8FAFC;font-size:2rem;">{esc(ev.title)}</h1>
                        <div style="color:#CBD5E1;margin-top:0.3rem;">
                            📅 {esc(ev.date)} &nbsp;•&nbsp; ⏰ {esc(ev.time)} {f'- {esc(ev.end_time)}' if ev.end_time else ''} &nbsp;•&nbsp; 📍 {esc(ev.location)}
                        </div>
                    </div>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    col_main, col_side = st.columns([2, 1])
    with col_main:
        st.markdown("### 📖 Event Overview")
        st.markdown(
            f"""
            <div class="cc-card">
                <p style="font-size:1rem;line-height:1.65;color:#E2E8F0;margin:0;">{esc(ev.description or 'Campus event showcase.')}</p>
                <div style="margin-top:1rem;display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:10px;">
                    <div><span class="cc-muted">Organizer</span><br/><b>{esc(organizer_name)}</b></div>
                    <div><span class="cc-muted">Venue</span><br/><b>{esc(ev.location)}</b></div>
                    <div><span class="cc-muted">Schedule</span><br/><b>{esc(ev.date)} {esc(ev.time)}</b></div>
                    <div><span class="cc-muted">Capacity</span><br/><b>{ev.registered_count} / {ev.capacity} filled</b></div>
                </div>
                <div class="cc-progress-track" style="margin-top:1rem;"><div class="cc-progress-fill" style="width:{pct}%;"></div></div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # Interactive Preview Gallery Strip
        st.markdown("#### 🖼️ Event & Campus Visual Gallery")
        gallery_titles = [ev.title, "Campus Hackathon 24H", "Design Systems & Modern UI/UX Masterclass"]
        g_cols = st.columns(3)
        for g_idx, g_title in enumerate(gallery_titles):
            g_path = resolve_event_image(g_title, ev.category if g_idx == 0 else "")
            with g_cols[g_idx]:
                render_responsive_image(g_path, caption="Event Artwork" if g_idx == 0 else f"Campus Highlight #{g_idx+1}")

    with col_side:
        st.markdown("### 🎟️ Registration & Pass")
        if reg and reg["status"] in ("confirmed", "attended"):
            st.success(f"Pass Status: **{reg['status'].upper()}**")
            qr_img = make_qr_image(reg["qr_code"])
            render_responsive_image(qr_img, caption=f"Gate QR • {reg['qr_code'][:12]}...")
            buf = io.BytesIO()
            qr_img.save(buf, format="PNG")
            st.download_button(
                "📥 Download QR Pass (PNG)",
                data=buf.getvalue(),
                file_name=f"campusconnect_pass_{ev.id}.png",
                mime="image/png",
                use_container_width=True,
            )
            if reg["status"] == "confirmed":
                if st.button("❌ Cancel Registration", key=f"det_can_{ev.id}", use_container_width=True):
                    async def _cancel_det():
                        async with async_session_maker() as db:
                            return await registration_service.cancel_registration(db, user_id=user["id"], event_id=ev.id)
                    run_async(_cancel_det())
                    st.success("Cancelled registration & promoted waitlist.")
                    st.rerun()
        elif reg and reg["status"] == "waitlisted":
            st.warning(f"⏳ Waitlisted at Position **#{reg.get('waitlist_position', 1)}**")
            if st.button("❌ Leave Waitlist", key=f"det_leave_{ev.id}", use_container_width=True):
                async def _cancel_wl():
                    async with async_session_maker() as db:
                        return await registration_service.cancel_registration(db, user_id=user["id"], event_id=ev.id)
                run_async(_cancel_wl())
                st.rerun()
        else:
            btn_lbl = "⏳ Join Priority Waitlist" if is_full else "🎟️ Reserve Seat Now"
            if st.button(btn_lbl, key=f"det_reg_{ev.id}", type="primary", use_container_width=True):
                async def _reg_det():
                    async with async_session_maker() as db:
                        try:
                            r = await registration_service.register_for_event(db, user_id=user["id"], event_id=ev.id)
                            return True, r.status, r.waitlist_position
                        except ValueError as exc:
                            return False, str(exc), None
                ok, st_res, pos = run_async(_reg_det())
                if ok:
                    st.success(f"Confirmed! QR Pass activated." if st_res == "confirmed" else f"Waitlisted at #{pos}!")
                    st.rerun()
                else:
                    st.error(st_res)


def render_passes_page(user: dict) -> None:
    st.markdown("## 🎟️ My Registrations & Digital QR Passes")
    st.caption("Download QR gate passes, inspect waitlist positions, or cancel seats to promote peers.")

    async def _load_passes():
        async with async_session_maker() as db:
            return await registration_service.get_user_registrations(db, user_id=user["id"])

    passes = run_async(_load_passes())
    if not passes:
        st.info("No event registrations found. Head to **Campus Events** to reserve your first pass!")
        return

    for reg in passes:
        tone = {"confirmed": "emerald", "waitlisted": "amber", "attended": "cyan", "cancelled": "rose"}.get(reg["status"], "violet")
        wl_txt = f" (Position #{reg['waitlist_position']})" if reg.get("waitlist_position") else ""
        with st.container():
            c_left, c_right = st.columns([2.3, 1])
            with c_left:
                st.markdown(
                    f"""
                    <div class="cc-ticket">
                        {badge_html(reg['status'].upper() + wl_txt, tone)}
                        <h3 style="margin:0.65rem 0 0.25rem 0;">{esc(reg['event_title'])}</h3>
                        <div class="cc-muted">📅 {esc(reg['event_date'])} • ⏰ {esc(reg['event_time'])} • 📍 {esc(reg['event_location'])}</div>
                        <div class="cc-muted" style="margin-top:0.55rem;">Pass Token: <code>{esc(reg['qr_code'])}</code></div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                b1, b2 = st.columns(2)
                with b1:
                    if st.button("🔍 View Event Details", key=f"pass_ev_{reg['id']}", use_container_width=True):
                        navigate_to("🎪 Campus Events", selected_event_id=reg["event_id"])
                with b2:
                    if reg["status"] in ("confirmed", "waitlisted"):
                        if st.button("❌ Cancel Pass", key=f"pass_can_{reg['id']}", use_container_width=True):
                            async def _cancel_pass(eid=reg["event_id"]):
                                async with async_session_maker() as db:
                                    return await registration_service.cancel_registration(db, user_id=user["id"], event_id=eid)
                            run_async(_cancel_pass())
                            st.success("Pass cancelled and waitlist updated.")
                            st.rerun()
            with c_right:
                if reg["status"] in ("confirmed", "attended"):
                    qr_img = make_qr_image(reg["qr_code"])
                    st.image(qr_img, width=175, caption="Gate QR Pass")
                    buf = io.BytesIO()
                    qr_img.save(buf, format="PNG")
                    st.download_button(
                        "📥 Download PNG",
                        data=buf.getvalue(),
                        file_name=f"pass_{reg['event_id']}_{reg['id']}.png",
                        mime="image/png",
                        key=f"dl_pass_{reg['id']}",
                        use_container_width=True,
                    )
                elif reg["status"] == "waitlisted":
                    st.info(f"Waitlist #{reg.get('waitlist_position', 1)} active")
                else:
                    st.caption("Cancelled pass")
