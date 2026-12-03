import os
import sys

ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

import streamlit as st
from sqlalchemy import func, select

st.set_page_config(
    page_title="CampusConnect 3.0 — Campus Operating System",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded",
)

from streamlit_ui.db_core import (  # noqa: E402
    Notification,
    async_session_maker,
    get_logo_path,
    initialize_database,
    run_async,
)
from streamlit_ui.pages_campus_ops import (  # noqa: E402
    render_facilities_page,
    render_helpdesk_page,
    render_lost_found_page,
    render_marketplace_page,
    render_planner_page,
    render_polls_page,
)
from streamlit_ui.pages_community import (  # noqa: E402
    render_clubs_page,
    render_feed_page,
    render_network_page,
    render_resources_page,
)
from streamlit_ui.pages_core import (  # noqa: E402
    render_dashboard_page,
    render_events_page,
    render_passes_page,
)
from streamlit_ui.pages_platform import (  # noqa: E402
    render_admin_page,
    render_assistant_page,
    render_auth_page,
    render_notifications_page,
    render_search_page,
)
from streamlit_ui.theme import badge_html, esc, image_to_data_uri, inject_dark_theme  # noqa: E402

inject_dark_theme()
initialize_database()

# Session initialization
if "authenticated" not in st.session_state:
    st.session_state.authenticated = False
if "user" not in st.session_state:
    st.session_state.user = None
if "role" not in st.session_state:
    st.session_state.role = None
if "nav_module" not in st.session_state:
    st.session_state.nav_module = "📊 Dashboard"
if "selected_event_id" not in st.session_state:
    st.session_state.selected_event_id = None


def _get_unread_notif_count(user_id: int, tenant_id: int) -> int:
    async def _cnt():
        async with async_session_maker() as db:
            return (
                await db.execute(
                    select(func.count(Notification.id)).where(
                        Notification.user_id == user_id,
                        Notification.institution_id == tenant_id,
                        Notification.is_read == False,
                    )
                )
            ).scalar() or 0
    return run_async(_cnt())


BASE_NAV_ITEMS = [
    "📊 Dashboard",
    "🎪 Campus Events",
    "🎟️ My QR Passes",
    "📰 Campus Feed",
    "🏆 Student Clubs",
    "📚 Academic Resources",
    "🏢 Facilities & Labs",
    "🎫 Campus Helpdesk",
    "🔎 Lost & Found",
    "🌐 Student Network",
    "🗓️ Academic Planner",
    "🛍️ Marketplace",
    "🗳️ Campus Polls",
    "🔔 Notifications",
    "🔍 Universal Search",
    "🤖 Campus Assistant",
    "🛡️ Administration",
]


# Custom Branded Dark Sidebar
with st.sidebar:
    logo_uri = image_to_data_uri(get_logo_path())
    logo_img = f'<img src="{logo_uri}" style="width:38px;height:38px;border-radius:10px;border:1px solid #8B5CF6;"/>' if logo_uri else "⚡"
    st.markdown(
        f"""
        <div style="display:flex;align-items:center;gap:12px;padding:0.25rem 0 0.75rem 0;">
            {logo_img}
            <div>
                <div style="font-weight:800;font-size:1.08rem;color:#F8FAFC;line-height:1.1;">CampusConnect 3.0</div>
                <div style="font-size:0.75rem;color:#94A3B8;">Multi-Tenant Campus OS</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.markdown("---")

    if st.session_state.authenticated and st.session_state.user:
        user = st.session_state.user
        tenant_id = user.get("institution_id", 1)
        unread = _get_unread_notif_count(user["id"], tenant_id)
        role_display = "Institution Admin" if user.get("is_admin") else "Student"

        st.markdown(
            f"""
            <div class="cc-card" style="padding:0.9rem;margin-bottom:0.8rem;">
                <div style="display:flex;justify-content:space-between;align-items:center;">
                    {badge_html(user.get("institution_name", "Campus"), "cyan")}
                    {badge_html(f"🔔 {unread}", "amber" if unread > 0 else "emerald")}
                </div>
                <div style="font-weight:700;font-size:0.98rem;margin-top:0.55rem;color:#F8FAFC;">{esc(user['full_name'])}</div>
                <div class="cc-muted" style="font-size:0.78rem;">{esc(user['email'])}</div>
                <div style="margin-top:0.4rem;">{badge_html(role_display, "violet")}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # Role-aware navigation indicator (Administration visibly marked locked for students)
        nav_options = list(BASE_NAV_ITEMS)
        if st.session_state.nav_module not in nav_options:
            st.session_state.nav_module = "📊 Dashboard"

        chosen = st.radio(
            "Workspace Navigation",
            nav_options,
            index=nav_options.index(st.session_state.nav_module),
            label_visibility="collapsed",
        )
        if chosen != st.session_state.nav_module:
            st.session_state.nav_module = chosen
            if chosen != "🎪 Campus Events":
                st.session_state.selected_event_id = None
            st.rerun()

        st.markdown("---")
        if st.button("🚪 Sign Out", use_container_width=True):
            st.session_state.authenticated = False
            st.session_state.user = None
            st.session_state.role = None
            st.session_state.nav_module = "📊 Dashboard"
            st.session_state.selected_event_id = None
            st.rerun()
    else:
        st.info("Sign in using the **Apex Institute** or **Metro State** demo student portals to access all 15 modules.")

    st.markdown("---")
    st.caption(
        "SQLite Demo Storage: Data persists across active sessions and resets when the free Streamlit Cloud container restarts. "
        "Zero paid APIs • ₹0 Hosting."
    )


# Page Router
if not st.session_state.authenticated or not st.session_state.user:
    render_auth_page()
else:
    user = st.session_state.user
    active_page = st.session_state.nav_module

    if active_page == "📊 Dashboard":
        render_dashboard_page(user)
    elif active_page == "🎪 Campus Events":
        render_events_page(user)
    elif active_page == "🎟️ My QR Passes":
        render_passes_page(user)
    elif active_page == "📰 Campus Feed":
        render_feed_page(user)
    elif active_page == "🏆 Student Clubs":
        render_clubs_page(user)
    elif active_page == "📚 Academic Resources":
        render_resources_page(user)
    elif active_page == "🏢 Facilities & Labs":
        render_facilities_page(user)
    elif active_page == "🎫 Campus Helpdesk":
        render_helpdesk_page(user)
    elif active_page == "🔎 Lost & Found":
        render_lost_found_page(user)
    elif active_page == "🌐 Student Network":
        render_network_page(user)
    elif active_page == "🗓️ Academic Planner":
        render_planner_page(user)
    elif active_page == "🛍️ Marketplace":
        render_marketplace_page(user)
    elif active_page == "🗳️ Campus Polls":
        render_polls_page(user)
    elif active_page == "🔔 Notifications":
        render_notifications_page(user)
    elif active_page == "🔍 Universal Search":
        render_search_page(user)
    elif active_page == "🤖 Campus Assistant":
        render_assistant_page(user)
    elif active_page == "🛡️ Administration":
        render_admin_page(user)
