import os
import re
import uuid
import streamlit as st
from sqlalchemy import and_, desc, func, or_, select
from sqlalchemy.exc import IntegrityError

from streamlit_ui.db_core import (
    AcademicResource,
    Announcement,
    AnnouncementComment,
    AnnouncementReaction,
    AnnouncementRead,
    Club,
    ClubMember,
    ClubPost,
    Event,
    StudentProfile,
    StudyGroup,
    StudyGroupMember,
    TEMP_UPLOAD_DIR,
    User,
    async_session_maker,
    create_notification,
    navigate_to,
    run_async,
)
from streamlit_ui.theme import badge_html, esc, render_html

ALLOWED_UPLOAD_EXTS = {".pdf", ".txt", ".md", ".csv", ".doc", ".docx", ".ppt", ".pptx", ".zip"}
REACTION_LABELS = {
    "like": "👍 Like",
    "celebrate": "🎉 Celebrate",
    "insightful": "💡 Insightful",
    "support": "💜 Support",
}


# =====================================================================
# MODULE 4: CAMPUS FEED
# =====================================================================
def render_feed_page(user: dict) -> None:
    tenant_id = user.get("institution_id", 1)
    can_post_official = bool(user.get("is_admin") or user.get("role") in ("faculty", "institution_admin", "super_admin"))

    st.markdown("## 📰 Campus Feed & Announcements")
    st.caption("Institution-scoped announcements, read tracking, reactions, and threaded peer comments.")

    f1, f2 = st.columns(2)
    with f1:
        cat_filter = st.selectbox("Category", ["All", "academic", "event", "facility", "general", "emergency"])
    with f2:
        pri_filter = st.selectbox("Priority", ["All", "urgent", "high", "medium", "low"])

    with st.expander("➕ Post Official Announcement (Faculty / Admin Only)", expanded=False):
        if not can_post_official:
            st.info(
                "Role-protected permission: Official Campus Feed notices can only be published by Faculty or Institution Admins. "
                "As a student, you can comment, react, mark announcements read, or publish updates inside **Student Clubs**."
            )
        else:
            with st.form("feed_create_form", clear_on_submit=True):
                a_title = st.text_input("Headline *")
                fc1, fc2 = st.columns(2)
                with fc1:
                    a_cat = st.selectbox("Feed Category", ["general", "academic", "event", "facility", "emergency"])
                with fc2:
                    a_pri = st.selectbox("Priority Level", ["medium", "high", "urgent", "low"])
                a_content = st.text_area("Announcement Content *")
                a_pin = st.checkbox("Pin to top of feed")
                if st.form_submit_button("📢 Publish Official Notice", type="primary"):
                    if not a_title.strip() or not a_content.strip():
                        st.error("Title and content are required.")
                    elif not can_post_official:
                        st.error("Unauthorized.")
                    else:
                        async def _create_ann():
                            async with async_session_maker() as db:
                                db.add(
                                    Announcement(
                                        institution_id=tenant_id,
                                        author_id=user["id"],
                                        title=a_title.strip(),
                                        content=a_content.strip(),
                                        category=a_cat,
                                        priority=a_pri,
                                        is_pinned=a_pin,
                                    )
                                )
                                await db.commit()
                        run_async(_create_ann())
                        st.success("Official announcement published!")
                        st.rerun()

    async def _load_feed():
        async with async_session_maker() as db:
            q = (
                select(Announcement, User.full_name)
                .join(User, Announcement.author_id == User.id)
                .where(Announcement.institution_id == tenant_id)
            )
            if cat_filter != "All":
                q = q.where(Announcement.category == cat_filter)
            if pri_filter != "All":
                q = q.where(Announcement.priority == pri_filter)
            q = q.order_by(desc(Announcement.is_pinned), desc(Announcement.published_at))
            rows = (await db.execute(q)).all()
            read_ids = set(
                (await db.execute(select(AnnouncementRead.announcement_id).where(AnnouncementRead.user_id == user["id"]))).scalars().all()
            )
            ann_ids = [a.id for a, _ in rows]
            comments_map: dict[int, list] = {}
            reactions_map: dict[int, dict[str, int]] = {}
            my_reactions: dict[int, str] = {}
            if ann_ids:
                c_rows = (
                    await db.execute(
                        select(AnnouncementComment, User.full_name)
                        .join(User, AnnouncementComment.author_id == User.id)
                        .where(
                            AnnouncementComment.announcement_id.in_(ann_ids),
                            AnnouncementComment.institution_id == tenant_id,
                        )
                        .order_by(AnnouncementComment.created_at.asc())
                    )
                ).all()
                for c, uname in c_rows:
                    comments_map.setdefault(c.announcement_id, []).append((c, uname))

                r_rows = (
                    await db.execute(
                        select(AnnouncementReaction).where(
                            AnnouncementReaction.announcement_id.in_(ann_ids),
                            AnnouncementReaction.institution_id == tenant_id,
                        )
                    )
                ).scalars().all()
                for r in r_rows:
                    reactions_map.setdefault(r.announcement_id, {})
                    reactions_map[r.announcement_id][r.reaction] = reactions_map[r.announcement_id].get(r.reaction, 0) + 1
                    if r.user_id == user["id"]:
                        my_reactions[r.announcement_id] = r.reaction
            return rows, read_ids, comments_map, reactions_map, my_reactions

    rows, read_ids, comments_map, reactions_map, my_reactions = run_async(_load_feed())
    if not rows:
        st.info("No announcements match your filters.")
        return

    for ann, author_name in rows:
        is_read = ann.id in read_ids
        pri_tone = {"urgent": "rose", "high": "amber", "medium": "cyan", "low": "violet"}.get(ann.priority, "violet")
        pin_badge = badge_html("📌 Pinned", "amber") if ann.is_pinned else ""
        read_badge = badge_html("✓ Read", "emerald") if is_read else badge_html("Unread", "violet")

        render_html(
            f"""
            <div class="cc-card">
                <div style="display:flex;justify-content:space-between;flex-wrap:wrap;gap:8px;align-items:center;">
                    <div style="display:flex;gap:6px;flex-wrap:wrap;">
                        {badge_html(ann.category.upper(), "violet")}
                        {badge_html(ann.priority.upper(), pri_tone)}
                        {pin_badge}
                        {read_badge}
                    </div>
                    <span class="cc-muted">By {esc(author_name)} • {ann.published_at.strftime('%Y-%m-%d %H:%M')}</span>
                </div>
                <h3 style="margin:0.7rem 0 0.35rem 0;">{esc(ann.title)}</h3>
                <p style="color:#E2E8F0;line-height:1.6;margin:0;">{esc(ann.content)}</p>
            </div>
            """
        )

        counts = reactions_map.get(ann.id, {})
        my_react = my_reactions.get(ann.id)
        r_cols = st.columns([1, 1, 1, 1, 1.3])
        for i, (rk, rlbl) in enumerate(REACTION_LABELS.items()):
            cnt = counts.get(rk, 0)
            active_mark = " ✓" if my_react == rk else ""
            with r_cols[i]:
                if st.button(f"{rlbl} ({cnt}){active_mark}", key=f"react_{ann.id}_{rk}", use_container_width=True):
                    async def _toggle_react(aid=ann.id, rtype=rk):
                        async with async_session_maker() as db:
                            target = (
                                await db.execute(select(Announcement).where(and_(Announcement.id == aid, Announcement.institution_id == tenant_id)))
                            ).scalar_one_or_none()
                            if not target:
                                return
                            ex = (
                                await db.execute(
                                    select(AnnouncementReaction).where(
                                        and_(AnnouncementReaction.announcement_id == aid, AnnouncementReaction.user_id == user["id"])
                                    )
                                )
                            ).scalar_one_or_none()
                            if ex:
                                if ex.reaction == rtype:
                                    await db.delete(ex)
                                else:
                                    ex.reaction = rtype
                            else:
                                db.add(AnnouncementReaction(institution_id=tenant_id, announcement_id=aid, user_id=user["id"], reaction=rtype))
                            await db.commit()
                    run_async(_toggle_react())
                    st.rerun()
        with r_cols[4]:
            if not is_read:
                if st.button("✓ Mark Read", key=f"read_ann_{ann.id}", use_container_width=True):
                    async def _mark_read(aid=ann.id):
                        async with async_session_maker() as db:
                            target = (
                                await db.execute(select(Announcement).where(and_(Announcement.id == aid, Announcement.institution_id == tenant_id)))
                            ).scalar_one_or_none()
                            if not target:
                                return
                            ex = (
                                await db.execute(
                                    select(AnnouncementRead).where(
                                        and_(AnnouncementRead.announcement_id == aid, AnnouncementRead.user_id == user["id"])
                                    )
                                )
                            ).scalar_one_or_none()
                            if not ex:
                                db.add(AnnouncementRead(announcement_id=aid, user_id=user["id"]))
                                await db.commit()
                    run_async(_mark_read())
                    st.rerun()
            elif can_post_official or ann.author_id == user["id"]:
                if st.button("🗑️ Delete", key=f"del_ann_{ann.id}", use_container_width=True):
                    async def _del_ann(aid=ann.id):
                        async with async_session_maker() as db:
                            obj = (
                                await db.execute(select(Announcement).where(and_(Announcement.id == aid, Announcement.institution_id == tenant_id)))
                            ).scalar_one_or_none()
                            if obj and (can_post_official or obj.author_id == user["id"]):
                                await db.delete(obj)
                                await db.commit()
                    run_async(_del_ann())
                    st.rerun()

        ann_comments = comments_map.get(ann.id, [])
        with st.expander(f"💬 Discussion ({len(ann_comments)} comment{'s' if len(ann_comments) != 1 else ''})", expanded=False):
            for c_obj, c_author in ann_comments:
                cc1, cc2 = st.columns([5, 1])
                with cc1:
                    st.markdown(f"**{esc(c_author)}** `{c_obj.created_at.strftime('%Y-%m-%d %H:%M')}`: {esc(c_obj.content)}")
                with cc2:
                    if c_obj.author_id == user["id"] or can_post_official:
                        if st.button("✕", key=f"del_c_{c_obj.id}"):
                            async def _del_c(cid=c_obj.id):
                                async with async_session_maker() as db:
                                    c_row = (
                                        await db.execute(
                                            select(AnnouncementComment).where(
                                                and_(AnnouncementComment.id == cid, AnnouncementComment.institution_id == tenant_id)
                                            )
                                        )
                                    ).scalar_one_or_none()
                                    if c_row and (c_row.author_id == user["id"] or can_post_official):
                                        await db.delete(c_row)
                                        await db.commit()
                            run_async(_del_c())
                            st.rerun()
            with st.form(f"comment_form_{ann.id}", clear_on_submit=True):
                new_comment = st.text_input("Write a comment...", key=f"c_in_{ann.id}")
                if st.form_submit_button("Post Comment"):
                    if not new_comment.strip():
                        st.warning("Please enter a comment.")
                    else:
                        async def _add_comment(aid=ann.id, txt=new_comment.strip()):
                            async with async_session_maker() as db:
                                target = (
                                    await db.execute(
                                        select(Announcement).where(and_(Announcement.id == aid, Announcement.institution_id == tenant_id))
                                    )
                                ).scalar_one_or_none()
                                if target:
                                    db.add(
                                        AnnouncementComment(
                                            institution_id=tenant_id,
                                            announcement_id=aid,
                                            author_id=user["id"],
                                            content=txt,
                                        )
                                    )
                                    await db.commit()
                        run_async(_add_comment())
                        st.rerun()


# =====================================================================
# MODULE 5: STUDENT CLUBS
# =====================================================================
def render_clubs_page(user: dict) -> None:
    tenant_id = user.get("institution_id", 1)

    st.markdown("## 🏆 Student Clubs & Societies")
    st.caption("Discover campus communities, join/request memberships, read club updates, and manage club rosters.")

    sc1, sc2 = st.columns([2, 1])
    with sc1:
        q = st.text_input("🔍 Search clubs", placeholder="Robotics, Debate, Design...")
    with sc2:
        cat_sel = st.selectbox("Category", ["All", "Technical", "Arts & Culture", "Sports", "Academic", "General"])

    with st.expander("➕ Launch a New Student Club", expanded=False):
        with st.form("create_club_form", clear_on_submit=True):
            c_name = st.text_input("Club Name *")
            c_cat = st.selectbox("Club Category", ["Technical", "Arts & Culture", "Sports", "Academic", "General"])
            c_desc = st.text_area("Club Mission & Description *")
            if st.form_submit_button("Create Club", type="primary"):
                if not c_name.strip() or not c_desc.strip():
                    st.error("Club name and description are required.")
                else:
                    slug = re.sub(r"[^a-z0-9]+", "-", c_name.strip().lower()).strip("-")[:60] + f"-{uuid.uuid4().hex[:4]}"

                    async def _create_club():
                        async with async_session_maker() as db:
                            cl = Club(
                                institution_id=tenant_id,
                                name=c_name.strip(),
                                slug=slug,
                                description=c_desc.strip(),
                                category=c_cat,
                                lead_user_id=user["id"],
                                is_active=True,
                            )
                            db.add(cl)
                            await db.flush()
                            db.add(ClubMember(club_id=cl.id, user_id=user["id"], role="admin", status="approved"))
                            await db.commit()
                    run_async(_create_club())
                    st.success(f"Club '{c_name.strip()}' launched! You are the club admin.")
                    st.rerun()

    async def _load_clubs():
        async with async_session_maker() as db:
            query = select(Club).where(Club.institution_id == tenant_id, Club.is_active == True)
            if cat_sel != "All":
                query = query.where(Club.category == cat_sel)
            if q.strip():
                query = query.where(or_(Club.name.ilike(f"%{q.strip()}%"), Club.description.ilike(f"%{q.strip()}%")))
            clubs = (await db.execute(query.order_by(Club.name.asc()))).scalars().all()
            club_ids = [c.id for c in clubs]
            counts = {}
            my_memberships = {}
            posts_map: dict[int, list] = {}
            members_map: dict[int, list] = {}
            if club_ids:
                m_rows = (
                    await db.execute(
                        select(ClubMember, User.full_name, User.email)
                        .join(User, ClubMember.user_id == User.id)
                        .where(ClubMember.club_id.in_(club_ids))
                    )
                ).all()
                for m, uname, uemail in m_rows:
                    members_map.setdefault(m.club_id, []).append((m, uname, uemail))
                    if m.status == "approved":
                        counts[m.club_id] = counts.get(m.club_id, 0) + 1
                    if m.user_id == user["id"]:
                        my_memberships[m.club_id] = m
                p_rows = (
                    await db.execute(
                        select(ClubPost, User.full_name)
                        .join(User, ClubPost.author_id == User.id)
                        .where(ClubPost.club_id.in_(club_ids))
                        .order_by(desc(ClubPost.created_at))
                    )
                ).all()
                for p, author_name in p_rows:
                    posts_map.setdefault(p.club_id, []).append((p, author_name))
            evs = (await db.execute(select(Event).where(Event.institution_id == tenant_id, Event.is_active == True))).scalars().all()
            return clubs, counts, my_memberships, posts_map, members_map, evs

    clubs, counts, my_memberships, posts_map, members_map, inst_events = run_async(_load_clubs())
    if not clubs:
        st.info("No clubs match your filter.")
        return

    for club in clubs:
        my_mem = my_memberships.get(club.id)
        is_club_admin = bool(
            user.get("is_admin")
            or club.lead_user_id == user["id"]
            or (my_mem and my_mem.status == "approved" and my_mem.role in ("admin", "moderator"))
        )
        m_count = counts.get(club.id, 0)
        status_pill = (
            badge_html(f"Member ({my_mem.role.title()})", "emerald")
            if my_mem and my_mem.status == "approved"
            else (badge_html("Pending Approval", "amber") if my_mem else badge_html("Open to Join", "cyan"))
        )

        render_html(
            f"""
            <div class="cc-card">
                <div style="display:flex;justify-content:space-between;flex-wrap:wrap;gap:8px;align-items:center;">
                    <div style="display:flex;gap:8px;">{badge_html(club.category, "violet")} {status_pill}</div>
                    <span class="cc-muted">👥 {m_count} active member(s)</span>
                </div>
                <h3 style="margin:0.65rem 0 0.3rem 0;">{esc(club.name)}</h3>
                <p class="cc-muted" style="margin:0;">{esc(club.description or '')}</p>
            </div>
            """
        )

        b_join, _ = st.columns([1.4, 3])
        with b_join:
            btn_text = "🚪 Leave Club" if my_mem else "🤝 Join Club"
            if st.button(btn_text, key=f"club_join_{club.id}", type="secondary" if my_mem else "primary", use_container_width=True):
                async def _toggle_join(cid=club.id):
                    async with async_session_maker() as db:
                        c_row = (
                            await db.execute(select(Club).where(and_(Club.id == cid, Club.institution_id == tenant_id, Club.is_active == True)))
                        ).scalar_one_or_none()
                        if not c_row:
                            return
                        ex = (
                            await db.execute(select(ClubMember).where(and_(ClubMember.club_id == cid, ClubMember.user_id == user["id"])))
                        ).scalar_one_or_none()
                        if ex:
                            await db.delete(ex)
                            await db.commit()
                        else:
                            db.add(ClubMember(club_id=cid, user_id=user["id"], role="member", status="approved"))
                            if c_row.lead_user_id and c_row.lead_user_id != user["id"]:
                                await create_notification(
                                    db,
                                    institution_id=tenant_id,
                                    user_id=c_row.lead_user_id,
                                    title=f"New Club Member: {c_row.name}",
                                    message=f"{user['full_name']} joined {c_row.name}.",
                                    link="/clubs",
                                )
                            try:
                                await db.commit()
                            except IntegrityError:
                                await db.rollback()
                run_async(_toggle_join())
                st.rerun()

        c_posts = posts_map.get(club.id, [])
        club_members = members_map.get(club.id, [])
        matching_events = [
            ev
            for ev in inst_events
            if club.category.lower()[:4] in ev.category.lower() or any(w in ev.title.lower() for w in club.name.lower().split()[:2])
        ]

        with st.expander(f"📋 Club Profile, Announcements ({len(c_posts)}), & Events", expanded=False):
            t_feed, t_evs, t_admin = st.tabs(["💬 Club Announcements & Feed", "🎪 Related Events", "⚙️ Club Roster & Admin"])
            with t_feed:
                if my_mem or is_club_admin:
                    with st.form(f"club_post_form_{club.id}", clear_on_submit=True):
                        p_txt = st.text_area("Post club update or discussion", key=f"cp_txt_{club.id}")
                        if st.form_submit_button("Post Update"):
                            if not p_txt.strip():
                                st.warning("Please enter post content.")
                            else:
                                async def _post_club(cid=club.id, txt=p_txt.strip()):
                                    async with async_session_maker() as db:
                                        c_row = (
                                            await db.execute(select(Club).where(and_(Club.id == cid, Club.institution_id == tenant_id)))
                                        ).scalar_one_or_none()
                                        if not c_row:
                                            return
                                        mem_row = (
                                            await db.execute(
                                                select(ClubMember).where(and_(ClubMember.club_id == cid, ClubMember.user_id == user["id"]))
                                            )
                                        ).scalar_one_or_none()
                                        if mem_row or user.get("is_admin") or c_row.lead_user_id == user["id"]:
                                            db.add(ClubPost(club_id=cid, author_id=user["id"], content=txt))
                                            await db.commit()
                                run_async(_post_club())
                                st.rerun()
                else:
                    st.caption("Join this club to post announcements and discussions.")

                if not c_posts:
                    st.info("No announcements posted in this club yet.")
                for p_obj, p_author in c_posts:
                    st.markdown(f"**{esc(p_author)}** `{p_obj.created_at.strftime('%Y-%m-%d %H:%M')}`\n\n{esc(p_obj.content)}")
                    if p_obj.author_id == user["id"] or is_club_admin:
                        if st.button("🗑️ Remove Post", key=f"del_cp_{p_obj.id}"):
                            async def _del_cp(pid=p_obj.id, cid=club.id):
                                async with async_session_maker() as db:
                                    c_row = (
                                        await db.execute(select(Club).where(and_(Club.id == cid, Club.institution_id == tenant_id)))
                                    ).scalar_one_or_none()
                                    if not c_row:
                                        return
                                    obj = (
                                        await db.execute(select(ClubPost).where(and_(ClubPost.id == pid, ClubPost.club_id == cid)))
                                    ).scalar_one_or_none()
                                    if obj and (obj.author_id == user["id"] or is_club_admin):
                                        await db.delete(obj)
                                        await db.commit()
                            run_async(_del_cp())
                            st.rerun()
                    st.markdown("---")

            with t_evs:
                if not matching_events:
                    st.caption("No upcoming events linked directly to this club category.")
                for mev in matching_events:
                    st.markdown(f"**{esc(mev.title)}** — `{mev.date}` @ `{mev.location}`")
                    if st.button("Open Event", key=f"club_ev_{club.id}_{mev.id}"):
                        navigate_to("🎪 Campus Events", selected_event_id=mev.id)

            with t_admin:
                for mem, m_name, _ in club_members:
                    mc1, mc2, mc3 = st.columns([3, 1.5, 1.5])
                    with mc1:
                        st.markdown(f"**{esc(m_name)}** (`{mem.role}` • `{mem.status}`)")
                    with mc2:
                        if is_club_admin and mem.user_id != user["id"]:
                            next_role = "moderator" if mem.role == "member" else "member"
                            if st.button(f"Set {next_role.title()}", key=f"c_role_{mem.id}"):
                                async def _chg_role(mid=mem.id, cid=club.id, nr=next_role):
                                    async with async_session_maker() as db:
                                        c_row = (
                                            await db.execute(select(Club).where(and_(Club.id == cid, Club.institution_id == tenant_id)))
                                        ).scalar_one_or_none()
                                        if not c_row:
                                            return
                                        acting = (
                                            await db.execute(
                                                select(ClubMember).where(and_(ClubMember.club_id == cid, ClubMember.user_id == user["id"]))
                                            )
                                        ).scalar_one_or_none()
                                        if not (user.get("is_admin") or c_row.lead_user_id == user["id"] or (acting and acting.role in ("admin", "moderator"))):
                                            return
                                        obj = (
                                            await db.execute(select(ClubMember).where(and_(ClubMember.id == mid, ClubMember.club_id == cid)))
                                        ).scalar_one_or_none()
                                        if obj:
                                            obj.role = nr
                                            obj.status = "approved"
                                            await db.commit()
                                run_async(_chg_role())
                                st.rerun()
                    with mc3:
                        if is_club_admin and mem.user_id != user["id"]:
                            if st.button("Remove", key=f"c_rem_{mem.id}"):
                                async def _rem_mem(mid=mem.id, cid=club.id):
                                    async with async_session_maker() as db:
                                        c_row = (
                                            await db.execute(select(Club).where(and_(Club.id == cid, Club.institution_id == tenant_id)))
                                        ).scalar_one_or_none()
                                        if not c_row:
                                            return
                                        acting = (
                                            await db.execute(
                                                select(ClubMember).where(and_(ClubMember.club_id == cid, ClubMember.user_id == user["id"]))
                                            )
                                        ).scalar_one_or_none()
                                        if not (user.get("is_admin") or c_row.lead_user_id == user["id"] or (acting and acting.role in ("admin", "moderator"))):
                                            return
                                        obj = (
                                            await db.execute(select(ClubMember).where(and_(ClubMember.id == mid, ClubMember.club_id == cid)))
                                        ).scalar_one_or_none()
                                        if obj:
                                            await db.delete(obj)
                                            await db.commit()
                                run_async(_rem_mem())
                                st.rerun()


# =====================================================================
# MODULE 6: ACADEMIC RESOURCES HUB
# =====================================================================
def render_resources_page(user: dict) -> None:
    tenant_id = user.get("institution_id", 1)

    st.markdown("## 📚 Academic Resources Hub")
    st.caption("Upload and download notes, previous year question papers (PYQs), and syllabi.")
    st.warning(
        "**Temporary Storage Notice:** Resource metadata & download counters persist in SQLite during the active session, "
        "but uploaded binary attachments reside in temporary container storage (`/tmp`) and reset when the free Streamlit Cloud app restarts."
    )

    with st.expander("📤 Upload New Study Resource", expanded=False):
        with st.form("resource_upload_form", clear_on_submit=True):
            rc1, rc2 = st.columns(2)
            with rc1:
                r_title = st.text_input("Title *", placeholder="e.g. Distributed Systems Lecture Notes")
                r_dept = st.text_input("Department *", value=user.get("department") or "Computer Science")
                r_type = st.selectbox("Resource Type", ["notes", "pyq", "syllabus", "reference"])
            with rc2:
                r_subject = st.text_input("Subject *", placeholder="e.g. Cloud & Distributed Computing")
                r_sem = st.text_input("Semester *", value="Semester 5")
                uploaded = st.file_uploader(
                    "Attachment (Max 15MB: PDF, TXT, MD, CSV, DOCX, PPTX, ZIP)",
                    type=[e.lstrip(".") for e in ALLOWED_UPLOAD_EXTS],
                )
            r_desc = st.text_area("Description / Study Summary")

            if st.form_submit_button("Upload Resource", type="primary"):
                if not r_title.strip() or not r_dept.strip() or not r_subject.strip() or uploaded is None:
                    st.error("Title, department, subject, and an attached file are required.")
                else:
                    raw = uploaded.getvalue()
                    ext = os.path.splitext(uploaded.name)[1].lower()
                    if ext not in ALLOWED_UPLOAD_EXTS:
                        st.error(f"Unsupported file type `{ext}`.")
                    elif len(raw) == 0:
                        st.error("Cannot upload an empty file.")
                    elif len(raw) > 15 * 1024 * 1024:
                        st.error("File exceeds the 15MB limit.")
                    else:
                        safe_name = f"{uuid.uuid4().hex}{ext}"
                        disk_path = os.path.join(TEMP_UPLOAD_DIR, safe_name)
                        try:
                            os.makedirs(TEMP_UPLOAD_DIR, exist_ok=True)
                            with open(disk_path, "wb") as f:
                                f.write(raw)
                        except OSError as exc:
                            st.error(f"Temporary upload storage is unavailable: {exc}")
                            disk_path = None

                        if disk_path:
                            size_kb = max(1, len(raw) // 1024)

                            async def _save_res():
                                async with async_session_maker() as db:
                                    db.add(
                                        AcademicResource(
                                            institution_id=tenant_id,
                                            uploader_id=user["id"],
                                            title=r_title.strip(),
                                            description=r_desc.strip(),
                                            department=r_dept.strip(),
                                            semester=r_sem.strip() or "All",
                                            subject=r_subject.strip(),
                                            resource_type=r_type,
                                            file_url=disk_path,
                                            file_name=uploaded.name,
                                            file_size_kb=size_kb,
                                        )
                                    )
                                    await db.commit()
                            run_async(_save_res())
                            st.success(f"Resource '{r_title.strip()}' uploaded ({size_kb} KB)!")
                            st.rerun()

    f1, f2, f3 = st.columns([2, 1, 1])
    with f1:
        q = st.text_input("🔍 Search resources", placeholder="Algorithms, DBMS, PYQ...")
    with f2:
        type_sel = st.selectbox("Type", ["All", "notes", "pyq", "syllabus", "reference"])
    with f3:
        dept_sel = st.text_input("Department Filter", placeholder="e.g. Computer Science")

    async def _load_resources():
        async with async_session_maker() as db:
            query = (
                select(AcademicResource, User.full_name)
                .join(User, AcademicResource.uploader_id == User.id)
                .where(AcademicResource.institution_id == tenant_id)
            )
            if type_sel != "All":
                query = query.where(AcademicResource.resource_type == type_sel)
            if dept_sel.strip():
                query = query.where(AcademicResource.department.ilike(f"%{dept_sel.strip()}%"))
            if q.strip():
                query = query.where(
                    or_(
                        AcademicResource.title.ilike(f"%{q.strip()}%"),
                        AcademicResource.subject.ilike(f"%{q.strip()}%"),
                        AcademicResource.description.ilike(f"%{q.strip()}%"),
                    )
                )
            return (await db.execute(query.order_by(desc(AcademicResource.download_count)))).all()

    resources = run_async(_load_resources())
    if not resources:
        st.info("No academic resources found matching your search.")
        return

    for res_obj, uploader_name in resources:
        render_html(
            f"""
            <div class="cc-card">
                <div style="display:flex;justify-content:space-between;flex-wrap:wrap;gap:8px;">
                    <div style="display:flex;gap:6px;">
                        {badge_html(res_obj.resource_type.upper(), "violet")}
                        {badge_html(res_obj.department, "cyan")}
                        {badge_html(res_obj.semester, "emerald")}
                    </div>
                    <span class="cc-muted">⬇️ {res_obj.download_count} downloads • {res_obj.file_size_kb} KB</span>
                </div>
                <h4 style="margin:0.6rem 0 0.25rem 0;">{esc(res_obj.title)}</h4>
                <div class="cc-muted">Subject: <b>{esc(res_obj.subject)}</b> • Uploaded by {esc(uploader_name)} • File: <code>{esc(res_obj.file_name)}</code></div>
                <p class="cc-muted" style="margin:0.4rem 0 0 0;">{esc(res_obj.description or '')}</p>
            </div>
            """
        )

        file_bytes = None
        dl_name = res_obj.file_name
        dl_mime = "application/octet-stream"
        if res_obj.file_url and res_obj.file_url.startswith(TEMP_UPLOAD_DIR) and os.path.exists(res_obj.file_url):
            try:
                with open(res_obj.file_url, "rb") as fh:
                    file_bytes = fh.read()
            except OSError:
                file_bytes = None

        if file_bytes is None:
            dl_name = os.path.splitext(res_obj.file_name)[0] + "_summary.txt"
            dl_mime = "text/plain"
            file_bytes = (
                f"CampusConnect Academic Resource Record\n"
                f"Title: {res_obj.title}\nSubject: {res_obj.subject}\n"
                f"Department: {res_obj.department} ({res_obj.semester})\n"
                f"Original File Name: {res_obj.file_name}\n\n"
                f"Summary:\n{res_obj.description or 'Sample seeded catalog entry (binary attachment unavailable in ephemeral demo storage).'}\n"
            ).encode("utf-8")

        dc1, dc2 = st.columns([2, 1])
        with dc1:
            clicked_dl = st.download_button(
                f"📥 Download ({dl_name})",
                data=file_bytes,
                file_name=dl_name,
                mime=dl_mime,
                key=f"dl_res_{res_obj.id}",
                use_container_width=True,
            )
            if clicked_dl:
                async def _inc_dl(rid=res_obj.id):
                    async with async_session_maker() as db:
                        obj = (
                            await db.execute(
                                select(AcademicResource).where(and_(AcademicResource.id == rid, AcademicResource.institution_id == tenant_id))
                            )
                        ).scalar_one_or_none()
                        if obj:
                            obj.download_count += 1
                            await db.commit()
                run_async(_inc_dl())
        with dc2:
            if res_obj.uploader_id == user["id"] or user.get("is_admin"):
                if st.button("🗑️ Delete Resource", key=f"del_res_{res_obj.id}", use_container_width=True):
                    async def _del_res(rid=res_obj.id):
                        async with async_session_maker() as db:
                            obj = (
                                await db.execute(
                                    select(AcademicResource).where(
                                        and_(AcademicResource.id == rid, AcademicResource.institution_id == tenant_id)
                                    )
                                )
                            ).scalar_one_or_none()
                            if obj and (obj.uploader_id == user["id"] or user.get("is_admin")):
                                if obj.file_url and obj.file_url.startswith(TEMP_UPLOAD_DIR) and os.path.exists(obj.file_url):
                                    try:
                                        os.remove(obj.file_url)
                                    except OSError:
                                        pass
                                await db.delete(obj)
                                await db.commit()
                    run_async(_del_res())
                    st.rerun()


# =====================================================================
# MODULE 10: STUDENT NETWORK & STUDY GROUPS
# =====================================================================
def render_network_page(user: dict) -> None:
    tenant_id = user.get("institution_id", 1)

    st.markdown("## 🌐 Student Network & Study Groups")
    st.caption("Connect with peers & campus mentors, customize your student profile, and form collaborative study groups.")

    t_dir, t_groups, t_profile = st.tabs(["🧑‍🎓 Peer Directory", "📖 Study Groups", "🪪 My Network Profile"])

    with t_dir:
        async def _load_dir():
            async with async_session_maker() as db:
                return (
                    await db.execute(
                        select(User, StudentProfile)
                        .outerjoin(StudentProfile, User.id == StudentProfile.user_id)
                        .where(User.institution_id == tenant_id, User.is_active == True)
                        .order_by(User.full_name.asc())
                    )
                ).all()

        peers = run_async(_load_dir())
        departments = ["All"] + sorted({u.department for u, _ in peers if u.department})

        c1, c2, c3 = st.columns([2, 1.3, 1])
        with c1:
            search_peer = st.text_input("🔍 Search peers by skill, name, or interest", placeholder="Python, React, AI...")
        with c2:
            dept_filter = st.selectbox("Department", departments)
        with c3:
            st.write("")
            mentors_only = st.checkbox("Mentors only")

        filtered_peers = []
        for u_obj, prof in peers:
            if prof and not prof.is_directory_visible:
                continue
            if dept_filter != "All" and (u_obj.department or "") != dept_filter:
                continue
            if mentors_only and not (prof and prof.is_mentor):
                continue
            if search_peer.strip():
                sq = search_peer.strip().lower()
                hay = f"{u_obj.full_name} {u_obj.department or ''} {prof.skills if prof else ''} {prof.interests if prof else ''}".lower()
                if sq not in hay:
                    continue
            filtered_peers.append((u_obj, prof))

        if not filtered_peers:
            st.info("No peers found matching your directory filters.")
        else:
            pcols = st.columns(2)
            for idx, (u_obj, prof) in enumerate(filtered_peers):
                with pcols[idx % 2]:
                    mentor_badge = badge_html("⭐ Campus Mentor", "emerald") if (prof and prof.is_mentor) else ""
                    skills_txt = prof.skills if (prof and prof.skills) else "General Academics"
                    bio_txt = prof.bio if (prof and prof.bio) else f"{u_obj.role.replace('_', ' ').title()} in {u_obj.department or 'Campus'}"
                    links_html = ""
                    if prof and (prof.github_url or prof.linkedin_url):
                        gh = f'<a href="{esc(prof.github_url)}" target="_blank" style="color:#22D3EE;text-decoration:none;margin-right:10px;">GitHub ↗</a>' if prof.github_url else ""
                        li = f'<a href="{esc(prof.linkedin_url)}" target="_blank" style="color:#A78BFA;text-decoration:none;">LinkedIn ↗</a>' if prof.linkedin_url else ""
                        links_html = f'<div style="margin-top:0.45rem;font-size:0.82rem;">{gh}{li}</div>'
                    render_html(
                        f"""
                        <div class="cc-card">
                            <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:6px;">
                                {badge_html(u_obj.department or "Campus", "violet")}
                                {mentor_badge}
                            </div>
                            <h4 style="margin:0.65rem 0 0.25rem 0;">{esc(u_obj.full_name)}</h4>
                            <p class="cc-muted" style="margin:0;">{esc(bio_txt)}</p>
                            <div style="margin-top:0.55rem;">{badge_html(skills_txt, "cyan")}</div>
                            {links_html}
                        </div>
                        """
                    )

    with t_groups:
        with st.expander("➕ Create Collaborative Study Group", expanded=False):
            with st.form("create_sg_form", clear_on_submit=True):
                sg1, sg2 = st.columns(2)
                with sg1:
                    sg_name = st.text_input("Group Name *")
                    sg_subj = st.text_input("Subject *")
                with sg2:
                    sg_dept = st.text_input("Department *", value=user.get("department") or "Computer Science")
                    sg_cap = st.number_input("Max Members", min_value=2, max_value=30, value=6)
                sg_desc = st.text_area("Study Goals / Focus")
                if st.form_submit_button("Launch Study Group", type="primary"):
                    if not sg_name.strip() or not sg_subj.strip():
                        st.error("Group name and subject are required.")
                    else:
                        async def _create_sg():
                            async with async_session_maker() as db:
                                grp = StudyGroup(
                                    institution_id=tenant_id,
                                    created_by=user["id"],
                                    name=sg_name.strip(),
                                    subject=sg_subj.strip(),
                                    department=sg_dept.strip() or "General",
                                    description=sg_desc.strip(),
                                    max_members=int(sg_cap),
                                )
                                db.add(grp)
                                await db.flush()
                                db.add(StudyGroupMember(group_id=grp.id, user_id=user["id"]))
                                await db.commit()
                        run_async(_create_sg())
                        st.success("Study group created!")
                        st.rerun()

        async def _load_groups():
            async with async_session_maker() as db:
                groups = (
                    await db.execute(select(StudyGroup).where(StudyGroup.institution_id == tenant_id).order_by(desc(StudyGroup.created_at)))
                ).scalars().all()
                gids = [g.id for g in groups]
                counts = {}
                my_gids = set()
                if gids:
                    rows = (await db.execute(select(StudyGroupMember).where(StudyGroupMember.group_id.in_(gids)))).scalars().all()
                    for m in rows:
                        counts[m.group_id] = counts.get(m.group_id, 0) + 1
                        if m.user_id == user["id"]:
                            my_gids.add(m.group_id)
                return groups, counts, my_gids

        groups, g_counts, my_gids = run_async(_load_groups())
        if not groups:
            st.info("No study groups active yet.")
        for g in groups:
            cnt = g_counts.get(g.id, 0)
            is_member = g.id in my_gids
            joined_badge = badge_html("Joined", "emerald") if is_member else ""
            render_html(
                f"""
                <div class="cc-card">
                    <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:6px;">
                        <div style="display:flex;gap:6px;flex-wrap:wrap;">
                            {badge_html(g.subject, "violet")}
                            {badge_html(g.department, "cyan")}
                            {joined_badge}
                        </div>
                        <span class="cc-muted">👥 {cnt} / {g.max_members} members</span>
                    </div>
                    <h4 style="margin:0.65rem 0 0.25rem 0;">{esc(g.name)}</h4>
                    <p class="cc-muted" style="margin:0;">{esc(g.description or '')}</p>
                </div>
                """
            )
            gc1, gc2 = st.columns([1.4, 1.4])
            with gc1:
                if is_member:
                    if st.button("🚪 Leave Group", key=f"sg_leave_{g.id}", use_container_width=True):
                        async def _leave_sg(gid=g.id):
                            async with async_session_maker() as db:
                                grp = (
                                    await db.execute(select(StudyGroup).where(and_(StudyGroup.id == gid, StudyGroup.institution_id == tenant_id)))
                                ).scalar_one_or_none()
                                if not grp:
                                    return
                                obj = (
                                    await db.execute(select(StudyGroupMember).where(and_(StudyGroupMember.group_id == gid, StudyGroupMember.user_id == user["id"])))
                                ).scalar_one_or_none()
                                if obj:
                                    await db.delete(obj)
                                    await db.commit()
                        run_async(_leave_sg())
                        st.rerun()
                elif cnt < g.max_members:
                    if st.button("🤝 Join Study Group", key=f"sg_join_{g.id}", type="primary", use_container_width=True):
                        async def _join_sg(gid=g.id):
                            async with async_session_maker() as db:
                                grp = (
                                    await db.execute(select(StudyGroup).where(and_(StudyGroup.id == gid, StudyGroup.institution_id == tenant_id)))
                                ).scalar_one_or_none()
                                if not grp:
                                    return False, "Study group not found."
                                cur_cnt = (await db.execute(select(func.count(StudyGroupMember.id)).where(StudyGroupMember.group_id == gid))).scalar() or 0
                                if cur_cnt >= grp.max_members:
                                    return False, "Group reached maximum capacity."
                                db.add(StudyGroupMember(group_id=gid, user_id=user["id"]))
                                try:
                                    await db.commit()
                                except IntegrityError:
                                    await db.rollback()
                                    return False, "Already a member of this group."
                                return True, "Joined study group!"
                        ok, msg = run_async(_join_sg())
                        if ok:
                            st.success(msg)
                            st.rerun()
                        else:
                            st.error(msg)
                else:
                    st.button("🔒 Group Full", key=f"sg_full_{g.id}", disabled=True, use_container_width=True)
            with gc2:
                if g.created_by == user["id"] or user.get("is_admin"):
                    if st.button("🗑️ Delete Group", key=f"sg_del_{g.id}", use_container_width=True):
                        async def _del_sg(gid=g.id):
                            async with async_session_maker() as db:
                                grp = (
                                    await db.execute(select(StudyGroup).where(and_(StudyGroup.id == gid, StudyGroup.institution_id == tenant_id)))
                                ).scalar_one_or_none()
                                if grp and (grp.created_by == user["id"] or user.get("is_admin")):
                                    await db.delete(grp)
                                    await db.commit()
                        run_async(_del_sg())
                        st.rerun()

    with t_profile:
        async def _get_my_prof():
            async with async_session_maker() as db:
                return (await db.execute(select(StudentProfile).where(StudentProfile.user_id == user["id"]))).scalar_one_or_none()

        my_prof = run_async(_get_my_prof())
        with st.form("edit_network_profile"):
            p_bio = st.text_area("Bio", value=my_prof.bio if my_prof and my_prof.bio else "")
            p_skills = st.text_input("Skills (comma separated)", value=my_prof.skills if my_prof and my_prof.skills else "")
            p_interests = st.text_input("Academic Interests", value=my_prof.interests if my_prof and my_prof.interests else "")
            pc1, pc2 = st.columns(2)
            with pc1:
                p_gh = st.text_input("GitHub URL (Optional)", value=my_prof.github_url if my_prof and my_prof.github_url else "")
            with pc2:
                p_li = st.text_input("LinkedIn URL (Optional)", value=my_prof.linkedin_url if my_prof and my_prof.linkedin_url else "")
            p_mentor = st.checkbox("Available as Peer Mentor", value=bool(my_prof.is_mentor) if my_prof else False)
            p_visible = st.checkbox("Visible in Peer Directory", value=bool(my_prof.is_directory_visible) if my_prof else True)
            if st.form_submit_button("💾 Save Network Profile", type="primary"):
                gh_val = p_gh.strip()
                li_val = p_li.strip()
                if gh_val and not gh_val.startswith(("https://", "http://")):
                    st.error("GitHub URL must start with https:// or http://")
                elif li_val and not li_val.startswith(("https://", "http://")):
                    st.error("LinkedIn URL must start with https:// or http://")
                else:
                    async def _save_prof():
                        async with async_session_maker() as db:
                            prof = (await db.execute(select(StudentProfile).where(StudentProfile.user_id == user["id"]))).scalar_one_or_none()
                            if not prof:
                                prof = StudentProfile(user_id=user["id"])
                                db.add(prof)
                            prof.bio = p_bio.strip()
                            prof.skills = p_skills.strip()
                            prof.interests = p_interests.strip()
                            prof.github_url = gh_val or None
                            prof.linkedin_url = li_val or None
                            prof.is_mentor = p_mentor
                            prof.is_directory_visible = p_visible
                            await db.commit()
                    run_async(_save_prof())
                    st.success("Network profile updated!")
                    st.rerun()
