import asyncio
import io
import uuid
import pytest


@pytest.mark.asyncio
async def test_comprehensive_security_audit(seeded_async_client):
    """Run all 16 multi-tenant security, IDOR, concurrency, file-pipeline, and notification audit checks."""
    client, _ = seeded_async_client

    async def login(email, password):
        r = await client.post("/api/auth/login", json={"email": email, "password": password})
        assert r.status_code == 200, f"Login failed for {email}: {r.text}"
        data = r.json()
        return data["access_token"], data["user"]

    super_token, _ = await login("superadmin@campusconnect.com", "SuperAdmin@123")
    apex_admin_token, _ = await login("admin@campusconnect.com", "Admin@123")
    metro_admin_token, _ = await login("admin@metro.edu", "MetroAdmin@123")
    alex_token, alex_user = await login("student@campusconnect.com", "Student@123")
    metro_student_token, _ = await login("student@metro.edu", "MetroStudent@123")
    assert super_token

    # =========================================================================
    # SUITE A: AUTHENTICATION, RBAC & PRIVILEGE ESCALATION
    # =========================================================================

    # A1. Privilege Escalation Prevention on Register
    attacker_email = f"hacker_{uuid.uuid4().hex[:6]}@apex.edu"
    reg_res = await client.post(
        "/api/auth/register",
        json={
            "email": attacker_email,
            "full_name": "Privilege Escalator",
            "password": "Password@123",
            "role": "super_admin",
            "institution_id": 1,
        },
    )
    assert reg_res.status_code == 201
    registered_user = reg_res.json()
    assert registered_user["role"] == "student", f"Expected forced student role, got {registered_user['role']}"

    # A2. Student accessing admin user list
    res = await client.get("/api/admin/users", headers={"Authorization": f"Bearer {alex_token}"})
    assert res.status_code == 403, f"Expected 403, got {res.status_code}"

    # A3. Tenant Admin attempting to onboard new institution (Super Admin only)
    res = await client.post(
        "/api/institutions",
        headers={"Authorization": f"Bearer {apex_admin_token}"},
        json={
            "name": "Rogue University",
            "slug": f"rogue-{uuid.uuid4().hex[:4]}",
            "plan": "enterprise",
        },
    )
    assert res.status_code == 403, f"Expected 403 for tenant admin on institution creation, got {res.status_code}"

    # =========================================================================
    # SUITE B: MULTI-TENANT ISOLATION & IDOR PREVENTION
    # =========================================================================

    # B1. Cross-tenant user list scoping: Metro admin only sees Metro users
    res = await client.get("/api/admin/users", headers={"Authorization": f"Bearer {metro_admin_token}"})
    assert res.status_code == 200
    metro_users = res.json()
    assert len(metro_users) > 0
    assert all(u["institution_id"] == 2 for u in metro_users), "Metro admin saw users from other institutions!"

    # B2. Cross-tenant user modification: Metro admin tries to deactivate Apex student
    res = await client.put(
        f"/api/admin/users/{alex_user['id']}/toggle-active",
        headers={"Authorization": f"Bearer {metro_admin_token}"},
    )
    assert res.status_code == 403, f"Expected 403 Forbidden on cross-tenant user toggle, got {res.status_code}"

    # B3. Cross-tenant event export IDOR: Metro admin tries to export Apex event registrations
    apex_events_res = await client.get("/api/events?institution_id=1")
    apex_events = apex_events_res.json()["events"]
    assert len(apex_events) > 0
    apex_event_id = apex_events[0]["id"]

    res = await client.get(
        f"/api/admin/events/{apex_event_id}/export-csv",
        headers={"Authorization": f"Bearer {metro_admin_token}"},
    )
    assert res.status_code == 403, f"Expected 403 Forbidden on cross-tenant event CSV export, got {res.status_code}"

    # B4. Cross-tenant event registration: Metro student attempts to register for Apex event
    res = await client.post(
        "/api/registrations",
        headers={"Authorization": f"Bearer {metro_student_token}"},
        json={"event_id": apex_event_id},
    )
    assert res.status_code == 400 and "Cross-tenant" in res.text, (
        f"Expected 400 cross-tenant error, got {res.status_code}: {res.text}"
    )

    # B5. Cross-tenant support ticket thread IDOR: Metro student tries to access Apex ticket
    t_res = await client.post(
        "/api/helpdesk/tickets",
        headers={"Authorization": f"Bearer {alex_token}", "X-Tenant-ID": "1"},
        json={
            "category": "it_support",
            "priority": "medium",
            "title": "Apex Lab Wi-Fi",
            "description": "Need network reset",
        },
    )
    assert t_res.status_code == 201
    apex_ticket_id = t_res.json()["id"]

    res = await client.get(
        f"/api/helpdesk/tickets/{apex_ticket_id}",
        headers={"Authorization": f"Bearer {metro_student_token}", "X-Tenant-ID": "2"},
    )
    assert res.status_code == 404, f"Expected 404 for cross-tenant ticket read, got {res.status_code}"

    # =========================================================================
    # SUITE C: DATABASE INTEGRITY & DB-LEVEL UNIQUE CONSTRAINTS
    # =========================================================================

    # C1. Campus Poll: Strict 1 vote per user
    poll_res = await client.post(
        "/api/polls",
        headers={"Authorization": f"Bearer {alex_token}", "X-Tenant-ID": "1"},
        json={
            "title": f"Security Audit Poll {uuid.uuid4().hex[:4]}",
            "question": "Which architecture is best for multi-tenancy?",
            "is_anonymous": False,
            "options": ["Row-Level Shared DB", "Separate Schemas", "Separate Databases"],
        },
    )
    assert poll_res.status_code == 201
    poll = poll_res.json()
    opt_id = poll["options"][0]["id"]

    v1 = await client.post(
        f"/api/polls/{poll['id']}/vote",
        headers={"Authorization": f"Bearer {alex_token}", "X-Tenant-ID": "1"},
        json={"option_id": opt_id},
    )
    assert v1.status_code == 200

    v2 = await client.post(
        f"/api/polls/{poll['id']}/vote",
        headers={"Authorization": f"Bearer {alex_token}", "X-Tenant-ID": "1"},
        json={"option_id": opt_id},
    )
    assert v2.status_code == 400, f"Expected 400 on duplicate vote, got {v2.status_code}: {v2.text}"

    # C2. Study Group Capacity Limit
    sg_res = await client.post(
        "/api/network/study-groups",
        headers={"Authorization": f"Bearer {alex_token}", "X-Tenant-ID": "1"},
        json={
            "name": f"Auditors Group {uuid.uuid4().hex[:4]}",
            "subject": "Cybersecurity",
            "department": "CSE",
            "max_members": 1,
        },
    )
    assert sg_res.status_code == 201
    sg_id = sg_res.json()["id"]

    other_apex_email = f"student2_{uuid.uuid4().hex[:6]}@apex.edu"
    reg2 = await client.post(
        "/api/auth/register",
        json={
            "email": other_apex_email,
            "full_name": "Student Two",
            "password": "Password@123",
            "institution_id": 1,
        },
    )
    assert reg2.status_code == 201
    token2 = (
        await client.post("/api/auth/login", json={"email": other_apex_email, "password": "Password@123"})
    ).json()["access_token"]

    join_res = await client.post(
        f"/api/network/study-groups/{sg_id}/join",
        headers={"Authorization": f"Bearer {token2}", "X-Tenant-ID": "1"},
    )
    assert join_res.status_code == 400 and "capacity" in join_res.text.lower(), (
        f"Expected capacity rejection, got {join_res.status_code}: {join_res.text}"
    )

    # =========================================================================
    # SUITE D: CONCURRENCY SAFETY & OVERLAP PREVENTION
    # =========================================================================

    fac_res = await client.post(
        "/api/facilities",
        headers={"Authorization": f"Bearer {apex_admin_token}", "X-Tenant-ID": "1"},
        json={
            "name": f"Robotics Testing Bay {uuid.uuid4().hex[:4]}",
            "type": "lab",
            "location": "Engineering Block B, Room 204",
            "capacity": 20,
        },
    )
    assert fac_res.status_code == 201
    facility_id = fac_res.json()["id"]

    async def attempt_booking(user_token, purpose_label):
        return await client.post(
            f"/api/facilities/{facility_id}/book",
            headers={"Authorization": f"Bearer {user_token}", "X-Tenant-ID": "1"},
            json={
                "facility_id": facility_id,
                "date": "2026-12-15",
                "start_time": "14:00",
                "end_time": "16:00",
                "purpose": purpose_label,
            },
        )

    results = await asyncio.gather(*[attempt_booking(alex_token, f"Concurrent Runner {i}") for i in range(5)])
    statuses = [r.status_code for r in results]
    assert statuses.count(201) == 1, f"Expected 1 successful booking, got {statuses}"
    assert statuses.count(400) == 4, f"Expected 4 conflict rejections, got {statuses}"

    # =========================================================================
    # SUITE E: SECURE FILE UPLOAD & DOWNLOAD PIPELINE
    # =========================================================================

    # E1. Disallowed file extension rejected
    malicious_file = ("script.sh", io.BytesIO(b"#!/bin/bash\necho evil"), "application/x-sh")
    res = await client.post(
        "/api/resources/upload-file",
        headers={"Authorization": f"Bearer {alex_token}", "X-Tenant-ID": "1"},
        files={"file": malicious_file},
    )
    assert res.status_code == 400, f"Expected 400 for .sh extension, got {res.status_code}"

    # E2. Legitimate PDF file upload
    pdf_content = b"%PDF-1.4\n1 0 obj\n<< /Type /Catalog >>\nendobj\ntrailer\n<< /Root 1 0 R >>\n%%EOF"
    valid_file = ("LectureNotes_DistributedSystems.pdf", io.BytesIO(pdf_content), "application/pdf")
    upload_res = await client.post(
        "/api/resources/upload-file",
        headers={"Authorization": f"Bearer {alex_token}", "X-Tenant-ID": "1"},
        files={"file": valid_file},
    )
    assert upload_res.status_code == 200, f"Valid upload failed: {upload_res.text}"
    uploaded_data = upload_res.json()

    res_db = await client.post(
        "/api/resources",
        headers={"Authorization": f"Bearer {alex_token}", "X-Tenant-ID": "1"},
        json={
            "title": "Distributed Systems Lecture Notes",
            "department": "CSE",
            "semester": "Semester 6",
            "subject": "CS601",
            "resource_type": "notes",
            "file_url": uploaded_data["file_url"],
            "file_name": uploaded_data["file_name"],
            "file_size_kb": int(uploaded_data["file_size_kb"]),
        },
    )
    assert res_db.status_code == 201
    resource_id = res_db.json()["id"]

    # E3. Cross-tenant download IDOR attempt
    res = await client.get(
        f"/api/resources/{resource_id}/file",
        headers={"Authorization": f"Bearer {metro_student_token}", "X-Tenant-ID": "2"},
    )
    assert res.status_code in [403, 404], f"Expected 403/404 on cross-tenant file download, got {res.status_code}"

    # E4. Legitimate download by Apex student
    res = await client.get(
        f"/api/resources/{resource_id}/file",
        headers={"Authorization": f"Bearer {alex_token}", "X-Tenant-ID": "1"},
    )
    assert res.status_code == 200 and len(res.content) == len(pdf_content)

    # =========================================================================
    # SUITE F: WORKFLOW-DRIVEN NOTIFICATIONS
    # =========================================================================

    notif_res = await client.get(
        "/api/notifications",
        headers={"Authorization": f"Bearer {alex_token}", "X-Tenant-ID": "1"},
    )
    assert notif_res.status_code == 200
    booking_notifs = [n for n in notif_res.json() if n["type"] == "booking"]
    assert len(booking_notifs) > 0, "No booking notification found!"

    patch_res = await client.patch(
        f"/api/helpdesk/tickets/{apex_ticket_id}/status?status_val=resolved",
        headers={"Authorization": f"Bearer {apex_admin_token}", "X-Tenant-ID": "1"},
    )
    assert patch_res.status_code == 200

    notif_res2 = await client.get(
        "/api/notifications",
        headers={"Authorization": f"Bearer {alex_token}", "X-Tenant-ID": "1"},
    )
    ticket_notifs = [n for n in notif_res2.json() if n["type"] == "ticket"]
    assert len(ticket_notifs) > 0, "No ticket notification found!"


if __name__ == "__main__":
    import sys

    sys.exit(pytest.main([__file__, "-v"]))
