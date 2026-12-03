from datetime import datetime, timezone, timedelta
import random
import uuid
import pytest


@pytest.mark.asyncio
async def test_platform_flow(seeded_async_client):
    """Multi-tenant regression test suite across all core roles, isolation, collisions, polls, search, and AI."""
    client, _ = seeded_async_client

    # 1. Test Health & System
    res = await client.get("/health")
    assert res.status_code == 200, f"Health check failed: {res.text}"

    # 2. Authenticate Users Across Roles & Tenants
    async def login(email, password):
        r = await client.post("/api/auth/login", json={"email": email, "password": password})
        assert r.status_code == 200, f"Failed login for {email}: {r.text}"
        data = r.json()
        return data["access_token"], data["user"]

    super_token, super_user = await login("superadmin@campusconnect.com", "SuperAdmin@123")
    assert super_user["role"] == "super_admin"

    apex_admin_token, apex_admin = await login("admin@campusconnect.com", "Admin@123")
    assert apex_admin["role"] == "institution_admin"
    assert apex_admin["institution_id"] == 1

    _, metro_admin = await login("admin@metro.edu", "MetroAdmin@123")
    assert metro_admin["role"] == "institution_admin"
    assert metro_admin["institution_id"] == 2

    alex_token, alex_user = await login("student@campusconnect.com", "Student@123")
    assert alex_user["role"] == "student"
    assert alex_user["institution_id"] == 1

    metro_student_token, metro_student = await login("student@metro.edu", "MetroStudent@123")
    assert metro_student["role"] == "student"
    assert metro_student["institution_id"] == 2

    # 3. Test Strict Tenant Isolation
    r = await client.get("/api/feed", headers={"Authorization": f"Bearer {alex_token}", "X-Tenant-ID": "1"})
    assert r.status_code == 200
    apex_feed = r.json()
    assert len(apex_feed) > 0
    assert all(item["institution_id"] == 1 for item in apex_feed)

    r = await client.get("/api/feed", headers={"Authorization": f"Bearer {metro_student_token}", "X-Tenant-ID": "2"})
    assert r.status_code == 200
    metro_feed = r.json()
    assert len(metro_feed) > 0
    assert all(item["institution_id"] == 2 for item in metro_feed)

    # Cross-tenant violation: Metro student attempts to access Apex tenant
    r = await client.get("/api/feed", headers={"Authorization": f"Bearer {metro_student_token}", "X-Tenant-ID": "1"})
    assert r.status_code == 403, f"Expected 403 Forbidden on cross-tenant tamper, got {r.status_code}"

    # Super Admin cross-tenant visibility
    r1 = await client.get("/api/feed", headers={"Authorization": f"Bearer {super_token}", "X-Tenant-ID": "1"})
    assert r1.status_code == 200
    r2 = await client.get("/api/feed", headers={"Authorization": f"Bearer {super_token}", "X-Tenant-ID": "2"})
    assert r2.status_code == 200

    # 4. Test Super Admin Endpoints
    r = await client.get("/api/super-admin/overview", headers={"Authorization": f"Bearer {super_token}"})
    assert r.status_code == 200
    overview = r.json()
    assert overview["total_institutions"] >= 2
    assert overview["total_users"] >= 8

    # 5. Test Facility Booking Conflict & Collision Detection
    collision_date = (datetime.now(timezone.utc) + timedelta(days=random.randint(150, 350))).strftime("%Y-%m-%d")
    base_booking = {
        "facility_id": 2,
        "date": collision_date,
        "start_time": "14:00",
        "end_time": "16:00",
        "purpose": "Initial reserved workshop",
    }
    r = await client.post(
        "/api/facilities/2/book",
        json=base_booking,
        headers={"Authorization": f"Bearer {alex_token}", "X-Tenant-ID": "1"},
    )
    assert r.status_code == 201, f"Failed to seed base booking: {r.text}"
    seeded_booking_id = r.json()["id"]

    # Try booking overlapping slot 14:30 - 15:30 -> Expect 400
    bad_booking = {
        "facility_id": 2,
        "date": collision_date,
        "start_time": "14:30",
        "end_time": "15:30",
        "purpose": "Conflicting workshop slot",
    }
    r = await client.post(
        "/api/facilities/2/book",
        json=bad_booking,
        headers={"Authorization": f"Bearer {alex_token}", "X-Tenant-ID": "1"},
    )
    assert r.status_code == 400, f"Expected 400 on collision, got {r.status_code}"

    # Clean up base booking
    await client.delete(
        f"/api/facilities/bookings/{seeded_booking_id}",
        headers={"Authorization": f"Bearer {alex_token}", "X-Tenant-ID": "1"},
    )

    # Book a unique slot on a unique future date, then cancel it
    future_date = (datetime.now(timezone.utc) + timedelta(days=25)).strftime("%Y-%m-%d")
    valid_booking = {
        "facility_id": 2,
        "date": future_date,
        "start_time": "10:00",
        "end_time": "11:30",
        "purpose": "Robotics hardware calibration",
    }
    r = await client.post(
        "/api/facilities/2/book",
        json=valid_booking,
        headers={"Authorization": f"Bearer {alex_token}", "X-Tenant-ID": "1"},
    )
    assert r.status_code == 201, f"Booking request error: {r.text}"
    booking_id = r.json()["id"]
    del_res = await client.delete(
        f"/api/facilities/bookings/{booking_id}",
        headers={"Authorization": f"Bearer {alex_token}", "X-Tenant-ID": "1"},
    )
    assert del_res.status_code in [200, 204]

    # 6. Test Poll Voting Integrity (1 vote per user)
    poll_create_payload = {
        "title": f"Test Poll {uuid.uuid4().hex[:6]}",
        "question": "Should library hours be extended during finals?",
        "options": ["Yes, keep it open 24/7", "No, current hours are fine"],
        "is_anonymous": False,
    }
    p_res = await client.post(
        "/api/polls",
        json=poll_create_payload,
        headers={"Authorization": f"Bearer {apex_admin_token}", "X-Tenant-ID": "1"},
    )
    assert p_res.status_code == 201
    test_poll = p_res.json()
    opt_id = test_poll["options"][0]["id"]

    vote1 = await client.post(
        f"/api/polls/{test_poll['id']}/vote",
        json={"option_id": opt_id},
        headers={"Authorization": f"Bearer {alex_token}", "X-Tenant-ID": "1"},
    )
    assert vote1.status_code == 200

    vote2 = await client.post(
        f"/api/polls/{test_poll['id']}/vote",
        json={"option_id": opt_id},
        headers={"Authorization": f"Bearer {alex_token}", "X-Tenant-ID": "1"},
    )
    assert vote2.status_code == 400
    assert "already voted" in vote2.text.lower()

    # 7. Test Universal Cross-Module Search
    search_res = await client.get(
        "/api/search?q=AI",
        headers={"Authorization": f"Bearer {alex_token}", "X-Tenant-ID": "1"},
    )
    assert search_res.status_code == 200, f"Search failed: {search_res.text}"
    assert search_res.json()["total_matches"] > 0

    # 8. Test Campus AI Intelligence Assistant
    ai_res = await client.post(
        "/api/intelligence/query",
        json={"query": "What events are scheduled for our campus?"},
        headers={"Authorization": f"Bearer {alex_token}", "X-Tenant-ID": "1"},
    )
    assert ai_res.status_code == 200
    ai_data = ai_res.json()
    assert "response" in ai_data
    assert "AI & Cloud Tech Summit" in ai_data["response"]

    # 9. Test Academic Planner, Marketplace, Helpdesk, Lost & Found, Network, Notifications
    plan_res = await client.get(
        "/api/planner/schedule",
        headers={"Authorization": f"Bearer {alex_token}", "X-Tenant-ID": "1"},
    )
    assert plan_res.status_code == 200

    mkt_res = await client.get(
        "/api/marketplace",
        headers={"Authorization": f"Bearer {alex_token}", "X-Tenant-ID": "1"},
    )
    assert mkt_res.status_code == 200

    help_res = await client.get(
        "/api/helpdesk/tickets",
        headers={"Authorization": f"Bearer {alex_token}", "X-Tenant-ID": "1"},
    )
    assert help_res.status_code == 200

    lf_res = await client.get(
        "/api/lost-found",
        headers={"Authorization": f"Bearer {alex_token}", "X-Tenant-ID": "1"},
    )
    assert lf_res.status_code == 200

    net_res = await client.get(
        "/api/network/directory",
        headers={"Authorization": f"Bearer {alex_token}", "X-Tenant-ID": "1"},
    )
    assert net_res.status_code == 200

    sg_res = await client.get(
        "/api/network/study-groups",
        headers={"Authorization": f"Bearer {alex_token}", "X-Tenant-ID": "1"},
    )
    assert sg_res.status_code == 200

    notif_res = await client.get(
        "/api/notifications",
        headers={"Authorization": f"Bearer {alex_token}", "X-Tenant-ID": "1"},
    )
    assert notif_res.status_code == 200


if __name__ == "__main__":
    import sys

    sys.exit(pytest.main([__file__, "-v"]))
