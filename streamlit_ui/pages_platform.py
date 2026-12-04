import pandas as pd
import plotly.express as px
import streamlit as st
from sqlalchemy import and_, desc, or_, select

from streamlit_ui.db_core import (
    AcademicResource,
    Announcement,
    Club,
    Event,
    Facility,
    Institution,
    LostFoundItem,
    MarketplaceListing,
    Notification,
    StudyGroup,
    User,
    analytics_service,
    async_session_maker,
    attendance_service,
    event_service,
    export_attendees_csv,
    export_registrations_csv,
    get_password_hash,
    login_session,
    navigate_to,
    normalize_hhmm,
    registration_service,
    resolve_event_image,
    run_async,
    run_campus_assistant_query,
    verify_password,
)
from streamlit_ui.theme import (
    badge_html,
    esc,
    image_to_data_uri,
    render_html,
    render_kpi_card,
    style_plotly_dark,
)


def _link_to_module(link: str | None) -> str:
    if not link:
        return "📊 Dashboard"
    if "/events" in link:
        return "🎪 Campus Events"
    if "/clubs" in link:
        return "🏆 Student Clubs"
    if "/facilities" in link:
        return "🏢 Facilities & Labs"
    if "/helpdesk" in link:
        return "🎫 Campus Helpdesk"
    if "/lost-found" in link:
        return "🔎 Lost & Found"
    if "/marketplace" in link:
        return "🛍️ Marketplace"
    if "/feed" in link:
        return "📰 Campus Feed"
    return "📊 Dashboard"


# =====================================================================
# MODULE 14: NOTIFICATION CENTER
# =====================================================================
def render_notifications_page(user: dict) -> None:
    tenant_id = user.get("institution_id", 1)

    st.markdown("## 🔔 Notification Center")
    st.caption("Real-time alerts from event waitlists, facility reservations, helpdesk replies, marketplace inquiries, and clubs.")

    async def _load_notifs():
        async with async_session_maker() as db:
            return (
                await db.execute(
                    select(Notification)
                    .where(Notification.institution_id == tenant_id, Notification.user_id == user["id"])
                    .order_by(desc(Notification.created_at))
                )
            ).scalars().all()

    notifs = run_async(_load_notifs())
    unread_cnt = sum(1 for n in notifs if not n.is_read)

    c1, c2, c3 = st.columns([1, 1, 1.5])
    with c1:
        render_kpi_card("Unread Alerts", unread_cnt)
    with c2:
        render_kpi_card("Total Alerts", len(notifs))
    with c3:
        st.write("")
        filter_mode = st.radio("Show", ["All", "Unread Only"], horizontal=True)
        if unread_cnt > 0:
            if st.button("✓ Mark All as Read", type="primary", use_container_width=True):
                async def _mark_all():
                    async with async_session_maker() as db:
                        rows = (
                            await db.execute(
                                select(Notification).where(
                                    Notification.institution_id == tenant_id,
                                    Notification.user_id == user["id"],
                                    Notification.is_read == False,
                                )
                            )
                        ).scalars().all()
                        for r in rows:
                            r.is_read = True
                        await db.commit()
                run_async(_mark_all())
                st.rerun()

    shown = [n for n in notifs if not n.is_read] if filter_mode == "Unread Only" else notifs
    if not shown:
        st.info("No notifications to display.")
        return

    for n in shown:
        tone = "emerald" if n.is_read else "violet"
        render_html(
            f"""
            <div class="cc-card">
                <div style="display:flex;justify-content:space-between;align-items:center;">
                    <div style="display:flex;gap:6px;">
                        {badge_html(n.type.upper(), "cyan")}
                        {badge_html("Read" if n.is_read else "Unread", tone)}
                    </div>
                    <span class="cc-muted">{n.created_at.strftime('%Y-%m-%d %H:%M')}</span>
                </div>
                <h4 style="margin:0.55rem 0 0.25rem 0;">{esc(n.title)}</h4>
                <p class="cc-muted" style="margin:0;">{esc(n.message)}</p>
            </div>
            """
        )
        b1, b2 = st.columns(2)
        with b1:
            target_mod = _link_to_module(n.link)
            if st.button(f"Open {target_mod}", key=f"notif_go_{n.id}", use_container_width=True):
                navigate_to(target_mod)
        with b2:
            if not n.is_read:
                if st.button("✓ Mark Read", key=f"notif_rd_{n.id}", use_container_width=True):
                    async def _mark_one(nid=n.id):
                        async with async_session_maker() as db:
                            row = (
                                await db.execute(
                                    select(Notification).where(
                                        and_(
                                            Notification.id == nid,
                                            Notification.institution_id == tenant_id,
                                            Notification.user_id == user["id"],
                                        )
                                    )
                                )
                            ).scalar_one_or_none()
                            if row:
                                row.is_read = True
                                await db.commit()
                    run_async(_mark_one())
                    st.rerun()


# =====================================================================
# MODULE 15: UNIVERSAL SEARCH
# =====================================================================
def render_search_page(user: dict) -> None:
    tenant_id = user.get("institution_id", 1)

    st.markdown("## 🔍 Universal Campus Search")
    st.caption("Cross-module tenant-isolated search across Events, Feed, Clubs, Resources, Facilities, Lost & Found, Study Groups, and Marketplace.")

    q = st.text_input("Search across your entire campus workspace...", placeholder="e.g. AI, Robotics, Algorithms, Auditorium, Calculator, Wi-Fi...")
    if len(q.strip()) < 2:
        st.info("Enter at least 2 characters above to search across all campus modules.")
        return

    term = q.strip()
    like_term = f"%{term}%"

    async def _search_all():
        async with async_session_maker() as db:
            evs = (
                await db.execute(
                    select(Event).where(
                        Event.is_active == True,
                        (Event.institution_id == tenant_id) | (Event.institution_id.is_(None)),
                        or_(Event.title.ilike(like_term), Event.description.ilike(like_term), Event.location.ilike(like_term)),
                    )
                )
            ).scalars().all()
            anns = (
                await db.execute(
                    select(Announcement).where(
                        Announcement.institution_id == tenant_id,
                        or_(Announcement.title.ilike(like_term), Announcement.content.ilike(like_term)),
                    )
                )
            ).scalars().all()
            clubs = (
                await db.execute(
                    select(Club).where(
                        Club.institution_id == tenant_id,
                        or_(Club.name.ilike(like_term), Club.description.ilike(like_term)),
                    )
                )
            ).scalars().all()
            resources = (
                await db.execute(
                    select(AcademicResource).where(
                        AcademicResource.institution_id == tenant_id,
                        or_(AcademicResource.title.ilike(like_term), AcademicResource.subject.ilike(like_term)),
                    )
                )
            ).scalars().all()
            facs = (
                await db.execute(
                    select(Facility).where(
                        Facility.institution_id == tenant_id,
                        or_(Facility.name.ilike(like_term), Facility.location.ilike(like_term)),
                    )
                )
            ).scalars().all()
            lf_items = (
                await db.execute(
                    select(LostFoundItem).where(
                        LostFoundItem.institution_id == tenant_id,
                        or_(LostFoundItem.title.ilike(like_term), LostFoundItem.description.ilike(like_term)),
                    )
                )
            ).scalars().all()
            groups = (
                await db.execute(
                    select(StudyGroup).where(
                        StudyGroup.institution_id == tenant_id,
                        or_(StudyGroup.name.ilike(like_term), StudyGroup.subject.ilike(like_term)),
                    )
                )
            ).scalars().all()
            mkt = (
                await db.execute(
                    select(MarketplaceListing).where(
                        MarketplaceListing.institution_id == tenant_id,
                        or_(MarketplaceListing.title.ilike(like_term), MarketplaceListing.description.ilike(like_term)),
                    )
                )
            ).scalars().all()
            return evs, anns, clubs, resources, facs, lf_items, groups, mkt

    evs, anns, clubs, resources, facs, lf_items, groups, mkt = run_async(_search_all())
    total_hits = sum(len(x) for x in (evs, anns, clubs, resources, facs, lf_items, groups, mkt))
    st.markdown(f"Found **{total_hits}** record(s) matching `{esc(term)}` in your institution.")

    if total_hits == 0:
        st.warning("No matching records found in your campus workspace.")
        return

    sections = [
        ("🎪 Campus Events", evs, "🎪 Campus Events", lambda x: f"{x.title} ({x.date} @ {x.location})", True),
        ("📰 Campus Feed", anns, "📰 Campus Feed", lambda x: f"{x.title} [{x.priority.upper()}]", False),
        ("🏆 Student Clubs", clubs, "🏆 Student Clubs", lambda x: f"{x.name} ({x.category})", False),
        ("📚 Academic Resources", resources, "📚 Academic Resources", lambda x: f"{x.title} ({x.subject})", False),
        ("🏢 Facilities & Labs", facs, "🏢 Facilities & Labs", lambda x: f"{x.name} ({x.location})", False),
        ("🔎 Lost & Found", lf_items, "🔎 Lost & Found", lambda x: f"[{x.type.upper()}] {x.title}", False),
        ("🌐 Study Groups", groups, "🌐 Student Network", lambda x: f"{x.name} ({x.subject})", False),
        ("🛍️ Marketplace", mkt, "🛍️ Marketplace", lambda x: f"{x.title} — ₹{x.price}", False),
    ]

    for heading, records, target_mod, fmt_fn, is_ev in sections:
        if not records:
            continue
        st.markdown(f"#### {heading} ({len(records)})")
        for rec in records:
            sc1, sc2 = st.columns([4, 1])
            with sc1:
                st.markdown(f"- **{esc(fmt_fn(rec))}**")
            with sc2:
                if st.button("Open →", key=f"srch_{heading}_{rec.id}", use_container_width=True):
                    navigate_to(target_mod, selected_event_id=rec.id if is_ev else None)


# =====================================================================
# MODULE 16: CAMPUS ASSISTANT (DETERMINISTIC DB-GROUNDED)
# =====================================================================
def render_assistant_page(user: dict) -> None:
    tenant_id = user.get("institution_id", 1)

    st.markdown("## 🤖 Campus Assistant")
    st.caption(
        "Context-aware assistant powered directly by live SQLAlchemy queries against your institution's database "
        "(deterministic campus engine — zero external paid LLM APIs)."
    )

    if "assistant_history" not in st.session_state:
        st.session_state.assistant_history = [
            {
                "role": "assistant",
                "content": f"Hi **{user['full_name']}**! Ask me about upcoming campus events, your QR passes, planner schedule, clubs, study notes, or facility bookings.",
            }
        ]

    quick_prompts = [
        "What events are coming up?",
        "Show my registered passes & tickets",
        "Check my schedule & deadlines",
        "Which student clubs can I join?",
        "Find study notes & resources",
        "How do I book a lab or seminar hall?",
    ]
    q_cols = st.columns(3)
    selected_prompt = None
    for idx, qp in enumerate(quick_prompts):
        with q_cols[idx % 3]:
            if st.button(qp, key=f"ai_chip_{idx}", use_container_width=True):
                selected_prompt = qp

    for msg in st.session_state.assistant_history:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    typed_prompt = st.chat_input("Ask about campus events, clubs, schedules, facilities, or notices...")
    prompt = selected_prompt or typed_prompt
    if prompt:
        st.session_state.assistant_history.append({"role": "user", "content": prompt})

        async def _ask_assistant():
            async with async_session_maker() as db:
                return await run_campus_assistant_query(db, tenant_id=tenant_id, user_id=user["id"], query=prompt)

        reply_text, _ = run_async(_ask_assistant())
        st.session_state.assistant_history.append({"role": "assistant", "content": reply_text})
        st.rerun()


# =====================================================================
# MODULE 17: ADMINISTRATION & INSTITUTION MANAGEMENT (ROLE-PROTECTED)
# =====================================================================
def render_admin_page(user: dict) -> None:
    tenant_id = user.get("institution_id", 1)
    is_inst_admin = bool(user.get("is_admin") or user.get("role") in ("institution_admin", "super_admin"))

    st.markdown("## 🛡️ Administration & Institution Management")

    if not is_inst_admin:
        st.error("403 Forbidden — Institution Administrator privileges required.")
        render_html(
            f"""
            <div class="cc-card">
                <div style="display:flex;gap:8px;margin-bottom:0.75rem;">
                    {badge_html("Access Denied (403)", "rose")}
                    {badge_html("RBAC Enforced", "cyan")}
                </div>
                <h3 style="margin:0;">Role-Protected Administration Console</h3>
                <p class="cc-muted" style="margin-top:0.45rem;line-height:1.6;">
                    Public demo sessions run strictly with <b>Student</b> permissions to prevent unauthorized event deletion,
                    user deactivation, CSV exports, or cross-tenant tampering. No Super Admin or Administrator credentials are exposed publicly.
                </p>
                <div class="cc-muted">Your current role: <code>{esc(user.get("role", "student"))}</code> • Institution ID: <code>{tenant_id}</code></div>
            </div>
            """
        )
        return

    t_ana, t_evs, t_usr, t_ops, t_qr = st.tabs(
        ["📊 Analytics", "📅 Event CRUD & CSV", "👥 Users", "🏢 Facilities & Clubs", "🔍 Gate QR Scanner"]
    )

    with t_ana:
        async def _load_adm_ana():
            async with async_session_maker() as db:
                stats = await analytics_service.get_dashboard_stats(db, institution_id=tenant_id)
                cats = await analytics_service.get_category_stats(db, institution_id=tenant_id)
                return stats, cats

        stats, cats = run_async(_load_adm_ana())
        a1, a2, a3, a4 = st.columns(4)
        with a1:
            render_kpi_card("Events", stats["total_events"])
        with a2:
            render_kpi_card("Users", stats["total_users"])
        with a3:
            render_kpi_card("Registrations", stats["total_registrations"])
        with a4:
            render_kpi_card("Turnout %", f"{stats['attendance_rate']}%")
        if cats:
            fig = px.pie(pd.DataFrame(cats), names="category", values="event_count", hole=0.45)
            st.plotly_chart(style_plotly_dark(fig), use_container_width=True)

    with t_evs:
        with st.form("adm_new_event", clear_on_submit=True):
            ev_t = st.text_input("Title *")
            ev_d = st.text_input("Date (YYYY-MM-DD)", value="2026-12-20")
            ev_tm = st.text_input("Time (24h HH:MM)", value="10:00")
            ev_loc = st.text_input("Venue *")
            ev_cat = st.selectbox("Category", ["Technology", "Cultural", "Workshop", "Sports", "Seminar"])
            ev_cap = st.number_input("Capacity", min_value=1, max_value=5000, value=50)
            ev_desc = st.text_area("Description")
            if st.form_submit_button("Publish Event", type="primary"):
                norm_tm = normalize_hhmm(ev_tm)
                if not ev_t.strip() or not ev_loc.strip():
                    st.error("Title and Venue are required.")
                elif not norm_tm:
                    st.error("Event time must be valid 24h HH:MM format.")
                else:
                    async def _mk_ev():
                        async with async_session_maker() as db:
                            await event_service.create_event(
                                db,
                                title=ev_t.strip(),
                                description=ev_desc.strip(),
                                date=ev_d.strip(),
                                time=norm_tm,
                                end_time=None,
                                location=ev_loc.strip(),
                                category=ev_cat,
                                capacity=int(ev_cap),
                                image_url=None,
                                created_by=user["id"],
                                institution_id=tenant_id,
                            )
                    run_async(_mk_ev())
                    st.success("Event published!")
                    st.rerun()

        confirm_archive = st.checkbox("Confirm destructive event archival / user status actions", key="adm_confirm_destructive")

        async def _adm_evs():
            async with async_session_maker() as db:
                return await event_service.get_events(db, page_size=100, institution_id=tenant_id)

        adm_evs, _ = run_async(_adm_evs())
        for ev in adm_evs:
            c1, c2, c3 = st.columns([3, 1.5, 1])
            with c1:
                st.markdown(f"**{esc(ev.title)}** ({ev.date} • {ev.registered_count}/{ev.capacity})")
            with c2:
                async def _get_csv(eid=ev.id):
                    async with async_session_maker() as db:
                        ev_row = (
                            await db.execute(select(Event).where(and_(Event.id == eid, Event.institution_id == tenant_id)))
                        ).scalar_one_or_none()
                        if not ev_row:
                            return ""
                        parts = await registration_service.get_event_participants(db, eid)
                        return export_registrations_csv(parts)
                reg_csv = run_async(_get_csv())
                st.download_button("CSV Export", data=reg_csv, file_name=f"event_{ev.id}.csv", key=f"adm_csv_{ev.id}")
            with c3:
                if st.button("Archive", key=f"adm_del_{ev.id}", disabled=not confirm_archive):
                    async def _del_ev(eid=ev.id):
                        async with async_session_maker() as db:
                            ev_row = (
                                await db.execute(select(Event).where(and_(Event.id == eid, Event.institution_id == tenant_id)))
                            ).scalar_one_or_none()
                            if ev_row and is_inst_admin:
                                await event_service.delete_event(db, eid)
                    run_async(_del_ev())
                    st.rerun()

    with t_usr:
        confirm_user_mod = st.checkbox("Confirm user activation / deactivation changes", key="adm_confirm_user_mod")

        async def _load_users():
            async with async_session_maker() as db:
                return (await db.execute(select(User).where(User.institution_id == tenant_id))).scalars().all()
        for u_obj in run_async(_load_users()):
            uc1, uc2 = st.columns([4, 1])
            with uc1:
                st.markdown(f"**{esc(u_obj.full_name)}** (`{u_obj.email}`) • Role: `{u_obj.role}` • Active: `{u_obj.is_active}`")
            with uc2:
                if u_obj.id != user["id"] and st.button("Toggle Active", key=f"adm_tog_{u_obj.id}", disabled=not confirm_user_mod):
                    async def _tog_u(uid=u_obj.id):
                        async with async_session_maker() as db:
                            row = (
                                await db.execute(select(User).where(and_(User.id == uid, User.institution_id == tenant_id)))
                            ).scalar_one_or_none()
                            if row and is_inst_admin and row.role != "super_admin":
                                row.is_active = not row.is_active
                                await db.commit()
                    run_async(_tog_u())
                    st.rerun()

    with t_ops:
        async def _load_ops():
            async with async_session_maker() as db:
                facs = (await db.execute(select(Facility).where(Facility.institution_id == tenant_id))).scalars().all()
                clubs = (await db.execute(select(Club).where(Club.institution_id == tenant_id))).scalars().all()
                return facs, clubs
        facs, clubs = run_async(_load_ops())
        st.markdown("**Facilities**")
        for f in facs:
            fc1, fc2 = st.columns([4, 1])
            with fc1:
                st.markdown(f"- {esc(f.name)} (`{f.type}`) — Available: `{f.is_available}`")
            with fc2:
                if st.button("Toggle", key=f"adm_fac_{f.id}"):
                    async def _tog_f(fid=f.id):
                        async with async_session_maker() as db:
                            row = (
                                await db.execute(select(Facility).where(and_(Facility.id == fid, Facility.institution_id == tenant_id)))
                            ).scalar_one_or_none()
                            if row and is_inst_admin:
                                row.is_available = not row.is_available
                                await db.commit()
                    run_async(_tog_f())
                    st.rerun()
        st.markdown("**Clubs**")
        for cl in clubs:
            st.markdown(f"- {esc(cl.name)} (`{cl.category}`) — Active: `{cl.is_active}`")

    with t_qr:
        qr_code_in = st.text_input("Enter Attendee QR Pass Token")
        if st.button("Verify & Mark Attended", type="primary") and qr_code_in.strip():
            async def _scan_qr():
                async with async_session_maker() as db:
                    try:
                        return True, await attendance_service.mark_attended(db, qr_code=qr_code_in.strip(), admin_tenant_id=tenant_id)
                    except ValueError as exc:
                        return False, str(exc)
            ok, res = run_async(_scan_qr())
            if ok:
                st.success(f"Check-in verified for {res['student']['name']} — {res['event']['title']}")
            else:
                st.error(res)


# =====================================================================
# AUTHENTICATION & SHOWCASE LANDING (SAFE STUDENT DEMO ONLY)
# =====================================================================
def render_auth_page() -> None:
    render_html(
        f"""
        <div class="cc-hero">
            <div style="display:flex;flex-wrap:wrap;gap:8px;margin-bottom:0.85rem;">
                {badge_html("CampusConnect 3.0", "violet")}
                {badge_html("All 15 Modules Unified", "cyan")}
                {badge_html("₹0 Free Public Demo", "emerald")}
            </div>
            <h1 style="margin:0;font-size:2.15rem;">CampusConnect 3.0 — Multi-Tenant Campus OS</h1>
            <p class="cc-muted" style="margin:0.55rem 0 0 0;font-size:1rem;max-width:860px;line-height:1.55;">
                Unified university operating system featuring Interactive Event Discovery & QR Passes, Campus Feed, Student Clubs,
                Academic Resources, Facility Booking, Helpdesk, Lost & Found, Peer Study Groups, Academic Planner,
                Marketplace, Polls, Real-Time Notifications, Universal Search, and Context-Aware Campus Assistant.
            </p>
        </div>
        """
    )

    st.markdown("### ⚡ Instant Student Demo Access (Safe Multi-Tenant Preview)")
    d1, d2 = st.columns(2)
    with d1:
        if st.button("🎓 Enter as Apex Institute Student (Alex Johnson)", type="primary", use_container_width=True):
            async def _login_apex():
                async with async_session_maker() as db:
                    u = (await db.execute(select(User).where(User.email == "student@campusconnect.com"))).scalar_one_or_none()
                    inst = (await db.execute(select(Institution).where(Institution.id == 1))).scalar_one_or_none()
                    return u, inst
            u_obj, inst_obj = run_async(_login_apex())
            if u_obj:
                login_session(
                    {
                        "id": u_obj.id,
                        "institution_id": u_obj.institution_id or 1,
                        "institution_name": inst_obj.name if inst_obj else "Apex Institute",
                        "email": u_obj.email,
                        "full_name": u_obj.full_name,
                        "role": "student",
                        "is_admin": False,
                        "department": u_obj.department,
                    }
                )
                st.rerun()

    with d2:
        if st.button("🏛️ Enter as Metro State Student (Jordan Lee)", use_container_width=True):
            async def _login_metro():
                async with async_session_maker() as db:
                    u = (await db.execute(select(User).where(User.email == "student@metro.edu"))).scalar_one_or_none()
                    inst = (await db.execute(select(Institution).where(Institution.id == 2))).scalar_one_or_none()
                    return u, inst
            u_obj, inst_obj = run_async(_login_metro())
            if u_obj:
                login_session(
                    {
                        "id": u_obj.id,
                        "institution_id": u_obj.institution_id or 2,
                        "institution_name": inst_obj.name if inst_obj else "Metro State University",
                        "email": u_obj.email,
                        "full_name": u_obj.full_name,
                        "role": "student",
                        "is_admin": False,
                        "department": u_obj.department,
                    }
                )
                st.rerun()

    st.caption(
        "Public Student Demo Logins: `student@campusconnect.com` / `Student@123` (Apex Institute) • "
        "`student@metro.edu` / `MetroStudent@123` (Metro State) — Student permissions only; zero Super Admin or Admin credentials exposed."
    )

    tab_in, tab_up = st.tabs(["🔐 Sign In with Email", "📝 Create Student Account"])
    with tab_in:
        with st.form("auth_signin_form"):
            em = st.text_input("Institution Email", placeholder="student@campusconnect.com")
            pw = st.text_input("Password", type="password")
            if st.form_submit_button("Sign In", use_container_width=True):
                if not em.strip() or not pw:
                    st.error("Email and password are required.")
                else:
                    async def _verify_user():
                        async with async_session_maker() as db:
                            u = (await db.execute(select(User).where(User.email == em.strip()))).scalar_one_or_none()
                            if u and u.is_active and verify_password(pw, u.hashed_password):
                                inst = (
                                    await db.execute(select(Institution).where(Institution.id == (u.institution_id or 1)))
                                ).scalar_one_or_none()
                                return {
                                    "id": u.id,
                                    "institution_id": u.institution_id or 1,
                                    "institution_name": inst.name if inst else "Apex Institute",
                                    "email": u.email,
                                    "full_name": u.full_name,
                                    "role": u.role,
                                    "is_admin": u.is_admin,
                                    "department": u.department,
                                }
                            return None
                    matched = run_async(_verify_user())
                    if matched:
                        login_session(matched)
                        st.rerun()
                    else:
                        st.error("Invalid credentials or inactive account.")

    with tab_up:
        with st.form("auth_signup_form"):
            rn = st.text_input("Full Name *")
            re_ = st.text_input("Campus Email *")
            rd = st.text_input("Department", value="Computer Science")
            rp = st.text_input("Password *", type="password")
            if st.form_submit_button("Create Student Account", type="primary", use_container_width=True):
                if not rn.strip() or not re_.strip() or not rp:
                    st.error("Please fill all required fields.")
                else:
                    async def _signup():
                        async with async_session_maker() as db:
                            ex = (await db.execute(select(User).where(User.email == re_.strip()))).scalar_one_or_none()
                            if ex:
                                return False, "Email already registered."
                            nu = User(
                                institution_id=1,
                                email=re_.strip(),
                                full_name=rn.strip(),
                                hashed_password=get_password_hash(rp),
                                department=rd.strip() or "General",
                                role="student",
                                is_admin=False,
                                is_active=True,
                            )
                            db.add(nu)
                            await db.commit()
                            await db.refresh(nu)
                            return True, {
                                "id": nu.id,
                                "institution_id": 1,
                                "institution_name": "Apex Institute",
                                "email": nu.email,
                                "full_name": nu.full_name,
                                "role": "student",
                                "is_admin": False,
                                "department": nu.department,
                            }
                    ok, res = run_async(_signup())
                    if ok:
                        login_session(res)
                        st.rerun()
                    else:
                        st.error(res)

    st.markdown("---")
    st.markdown("### ✨ Visual Event Showcase Preview")

    async def _preview_evs():
        async with async_session_maker() as db:
            evs, _ = await event_service.get_events(db, page_size=4, institution_id=1)
            return evs

    previews = run_async(_preview_evs())
    if previews:
        pcols = st.columns(4)
        for idx, ev in enumerate(previews):
            uri = image_to_data_uri(resolve_event_image(ev.title, ev.category))
            with pcols[idx % 4]:
                render_html(
                    f"""
                    <div class="cc-event-card">
                        <div class="cc-event-img-wrap">
                            <img src="{uri}" alt="{esc(ev.title)}"/>
                            <div class="cc-event-overlay">
                                <div>{badge_html(ev.category, "violet")}</div>
                                <div style="font-size:0.86rem;font-weight:700;color:#F8FAFC;">{esc(ev.title)}</div>
                            </div>
                        </div>
                    </div>
                    """
                )
