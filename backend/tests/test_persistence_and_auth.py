import uuid
import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker

from app.models.event import Event


@pytest.mark.asyncio
async def test_persistence_and_auth_boundaries(seeded_async_client):
    """Verify seeded persistence, disk durability across engine restart, and role/tenant authorization boundaries."""
    client, db_path = seeded_async_client

    # 1. Verify Seed Persistence
    res = await client.get("/api/institutions")
    assert res.status_code == 200
    institutions = res.json()
    assert len(institutions) >= 2, f"Expected at least 2 institutions, got {len(institutions)}"

    ev_res = await client.get("/api/events")
    assert ev_res.status_code == 200
    events = ev_res.json()["events"]
    assert len(events) >= 5, f"Expected at least 5 persistent events, got {len(events)}"

    # 2. Authorization Boundaries
    alex_token = (
        await client.post("/api/auth/login", json={"email": "student@campusconnect.com", "password": "Student@123"})
    ).json()["access_token"]
    metro_token = (
        await client.post("/api/auth/login", json={"email": "admin@metro.edu", "password": "MetroAdmin@123"})
    ).json()["access_token"]
    apex_token = (
        await client.post("/api/auth/login", json={"email": "admin@campusconnect.com", "password": "Admin@123"})
    ).json()["access_token"]

    # Student cannot access admin analytics
    res = await client.get("/api/analytics/dashboard", headers={"Authorization": f"Bearer {alex_token}"})
    assert res.status_code == 403, f"Expected 403 for student accessing analytics, got {res.status_code}"

    # Student cannot create institution
    res = await client.post(
        "/api/institutions",
        headers={"Authorization": f"Bearer {alex_token}"},
        json={"name": "Hacked University", "slug": "hacked-u", "plan": "enterprise"},
    )
    assert res.status_code == 403, f"Expected 403 for student creating institution, got {res.status_code}"

    # Metro admin cannot access Apex private helpdesk tickets
    t_res = await client.post(
        "/api/helpdesk/tickets",
        headers={"Authorization": f"Bearer {alex_token}", "X-Tenant-ID": "1"},
        json={
            "category": "general",
            "priority": "low",
            "title": "Apex Private Inquiry",
            "description": "Confidential matter",
        },
    )
    assert t_res.status_code == 201
    apex_ticket_id = t_res.json()["id"]

    res = await client.get(
        f"/api/helpdesk/tickets/{apex_ticket_id}",
        headers={"Authorization": f"Bearer {metro_token}", "X-Tenant-ID": "2"},
    )
    assert res.status_code == 404, f"Expected 404 for cross-tenant ticket, got {res.status_code}"

    # Deactivated user cannot log in
    temp_email = f"temp_{uuid.uuid4().hex[:6]}@apex.edu"
    reg_res = await client.post(
        "/api/auth/register",
        json={"email": temp_email, "full_name": "Temp User", "password": "Password@123", "institution_id": 1},
    )
    assert reg_res.status_code == 201
    temp_user_login = (
        await client.post("/api/auth/login", json={"email": temp_email, "password": "Password@123"})
    ).json()
    temp_id = temp_user_login["user"]["id"]

    toggle_res = await client.put(
        f"/api/admin/users/{temp_id}/toggle-active",
        headers={"Authorization": f"Bearer {apex_token}"},
    )
    assert toggle_res.status_code == 200

    login_attempt = await client.post("/api/auth/login", json={"email": temp_email, "password": "Password@123"})
    assert login_attempt.status_code == 403, f"Expected 403 for deactivated user, got {login_attempt.status_code}"

    # 3. Verify durability across fresh SQLAlchemy engine reconnection on disk DB
    unique_title = f"Durability Check Event {uuid.uuid4().hex[:6]}"
    ev_create = await client.post(
        "/api/events",
        headers={"Authorization": f"Bearer {apex_token}", "X-Tenant-ID": "1"},
        json={
            "title": unique_title,
            "description": "Verifying durable SQLite write",
            "date": "2026-12-22",
            "time": "10:00",
            "end_time": "12:00",
            "location": "Auditorium",
            "category": "Technology",
            "capacity": 20,
        },
    )
    assert ev_create.status_code == 201

    fresh_engine = create_async_engine(
        f"sqlite+aiosqlite:///{db_path}",
        connect_args={"check_same_thread": False},
    )
    fresh_session_maker = async_sessionmaker(fresh_engine, class_=AsyncSession, expire_on_commit=False)
    try:
        async with fresh_session_maker() as db:
            persisted = (await db.execute(select(Event).where(Event.title == unique_title))).scalar_one_or_none()
            assert persisted is not None
            assert persisted.institution_id == 1
    finally:
        await fresh_engine.dispose()


if __name__ == "__main__":
    import sys

    sys.exit(pytest.main([__file__, "-v"]))
