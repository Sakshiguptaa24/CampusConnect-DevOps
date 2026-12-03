import io
import uuid
import pytest


@pytest.mark.asyncio
async def test_complete_e2e_acceptance(seeded_async_client):
    """End-to-end acceptance test exercising all 15 CampusConnect 3.0 modules in an isolated seeded DB."""
    client, _ = seeded_async_client
    results = {}

    def record(name, passed, detail=""):
        status_str = "PASS" if passed else "FAIL"
        results[name] = {"status": status_str, "detail": detail}
        if not passed:
            raise AssertionError(f"Step {name} failed: {detail}")

    async def login(email, password):
        r = await client.post("/api/auth/login", json={"email": email, "password": password})
        assert r.status_code == 200, f"Login failed for {email}: {r.text}"
        data = r.json()
        return data["access_token"], data["user"]

    super_token, _ = await login("superadmin@campusconnect.com", "SuperAdmin@123")
    apex_admin_token, _ = await login("admin@campusconnect.com", "Admin@123")
    alex_token, _ = await login("student@campusconnect.com", "Student@123")

    # 1. Campus Events: Create, Register, Waitlist, Cancel, Attendance
    event_title = f"Autonomous AI Hackathon {uuid.uuid4().hex[:4]}"
    ev_res = await client.post(
        "/api/events",
        headers={"Authorization": f"Bearer {apex_admin_token}", "X-Tenant-ID": "1"},
        json={
            "title": event_title,
            "description": "24-hour hackathon for building autonomous agents",
            "date": "2026-12-20",
            "time": "09:00",
            "end_time": "18:00",
            "location": "Innovation Lab Hall A",
            "category": "Technical",
            "capacity": 1,
            "image_url": "https://images.unsplash.com/photo-1517245386807-bb43f82c33c4",
        },
    )
    record("Events: Create Event", ev_res.status_code == 201, f"Event ID {ev_res.json().get('id')}")
    event_id = ev_res.json()["id"]

    reg1_res = await client.post(
        "/api/registrations",
        headers={"Authorization": f"Bearer {alex_token}", "X-Tenant-ID": "1"},
        json={"event_id": event_id},
    )
    record(
        "Events: Register (Confirmed)",
        reg1_res.status_code == 201 and reg1_res.json()["status"] == "confirmed",
        f"Reg status: {reg1_res.json().get('status')}",
    )

    other_student_email = f"student_waitlist_{uuid.uuid4().hex[:6]}@apex.edu"
    await client.post(
        "/api/auth/register",
        json={
            "email": other_student_email,
            "full_name": "Waitlisted Student",
            "password": "Password@123",
            "institution_id": 1,
        },
    )
    other_token = (
        await client.post("/api/auth/login", json={"email": other_student_email, "password": "Password@123"})
    ).json()["access_token"]
    reg2_res = await client.post(
        "/api/registrations",
        headers={"Authorization": f"Bearer {other_token}", "X-Tenant-ID": "1"},
        json={"event_id": event_id},
    )
    record(
        "Events: Waitlist when at capacity",
        reg2_res.status_code == 201 and reg2_res.json()["status"] == "waitlisted",
        f"Waitlist pos: {reg2_res.json().get('waitlist_position')}",
    )

    cancel_res = await client.delete(
        f"/api/registrations/{event_id}",
        headers={"Authorization": f"Bearer {alex_token}", "X-Tenant-ID": "1"},
    )
    record("Events: Cancel Registration", cancel_res.status_code == 200, f"Cancelled ID {cancel_res.json().get('id')}")

    my_regs = (
        await client.get("/api/registrations/my", headers={"Authorization": f"Bearer {other_token}", "X-Tenant-ID": "1"})
    ).json()
    promoted_reg = next((r for r in my_regs if r["event_id"] == event_id), None)
    record(
        "Events: Waitlist Auto-Promotion",
        promoted_reg and promoted_reg["status"] == "confirmed",
        f"Promoted status: {promoted_reg.get('status') if promoted_reg else None}",
    )
    promoted_qr = promoted_reg["qr_code"]

    att_res = await client.post(
        "/api/attendance/verify",
        headers={"Authorization": f"Bearer {apex_admin_token}", "X-Tenant-ID": "1"},
        json={"qr_code": promoted_qr},
    )
    record(
        "Events: Attendance Check-in via QR",
        att_res.status_code == 200 and att_res.json()["status"] == "attended",
        f"Check-in message: {att_res.json().get('message')}",
    )

    # 2. Campus Feed: Publish, Pin, and Read Announcements
    feed_post = await client.post(
        "/api/feed",
        headers={"Authorization": f"Bearer {apex_admin_token}", "X-Tenant-ID": "1"},
        json={
            "title": f"Mid-Term Schedule Released {uuid.uuid4().hex[:4]}",
            "content": "Official schedule for winter semester mid-terms is now live.",
            "category": "Exam",
            "is_pinned": True,
        },
    )
    record("Feed: Publish Announcement", feed_post.status_code == 201, f"Feed Post ID: {feed_post.json().get('id')}")

    feed_get = await client.get("/api/feed", headers={"Authorization": f"Bearer {alex_token}", "X-Tenant-ID": "1"})
    record(
        "Feed: Read Scoped Announcements",
        feed_get.status_code == 200 and len(feed_get.json()) > 0,
        f"Fetched {len(feed_get.json())} items",
    )

    # 3. Clubs: Create, View, Join, Post, and Leave
    club_slug = f"robotics-{uuid.uuid4().hex[:4]}"
    club_create = await client.post(
        "/api/clubs",
        headers={"Authorization": f"Bearer {alex_token}", "X-Tenant-ID": "1"},
        json={
            "name": "Robotics Innovation Club",
            "slug": club_slug,
            "category": "Technical",
            "description": "Autonomous bots and hardware hacking",
        },
    )
    record("Clubs: Create Club", club_create.status_code == 201, f"Club Slug: {club_slug}")
    club_id = club_create.json()["id"]

    join_club = await client.post(
        f"/api/clubs/{club_id}/join",
        headers={"Authorization": f"Bearer {other_token}", "X-Tenant-ID": "1"},
    )
    record(
        "Clubs: Join Club",
        join_club.status_code == 200 and join_club.json()["status"] == "joined",
        f"Status: {join_club.json().get('status')}",
    )

    club_post = await client.post(
        f"/api/clubs/{club_id}/posts",
        headers={"Authorization": f"Bearer {other_token}", "X-Tenant-ID": "1"},
        json={"content": "Welcome everyone to our first robotics hack session!"},
    )
    record("Clubs: Create Club Post", club_post.status_code == 201, f"Post ID: {club_post.json().get('id')}")

    leave_club = await client.post(
        f"/api/clubs/{club_id}/join",
        headers={"Authorization": f"Bearer {other_token}", "X-Tenant-ID": "1"},
    )
    record(
        "Clubs: Leave Club",
        leave_club.status_code == 200 and leave_club.json()["status"] == "left",
        f"Status: {leave_club.json().get('status')}",
    )

    # 4. Resources: Upload, Filter, Download
    file_bytes = b"%PDF-1.4\nAcademic syllabus and study guide for Software Engineering.\n%%EOF"
    upload_res = await client.post(
        "/api/resources/upload-file",
        headers={"Authorization": f"Bearer {alex_token}", "X-Tenant-ID": "1"},
        files={"file": ("SE_StudyGuide.pdf", io.BytesIO(file_bytes), "application/pdf")},
    )
    record("Resources: Secure Upload", upload_res.status_code == 200, f"Stored: {upload_res.json().get('stored_file')}")
    uploaded_meta = upload_res.json()

    res_record = await client.post(
        "/api/resources",
        headers={"Authorization": f"Bearer {alex_token}", "X-Tenant-ID": "1"},
        json={
            "title": "Software Engineering Complete Syllabus",
            "department": "CSE",
            "semester": "Semester 5",
            "subject": "CS502",
            "resource_type": "syllabus",
            "file_url": uploaded_meta["file_url"],
            "file_name": uploaded_meta["file_name"],
            "file_size_kb": int(uploaded_meta["file_size_kb"]),
        },
    )
    record("Resources: Register in Catalog", res_record.status_code == 201, f"Resource ID: {res_record.json().get('id')}")
    resource_id = res_record.json()["id"]

    download_res = await client.get(
        f"/api/resources/{resource_id}/file",
        headers={"Authorization": f"Bearer {alex_token}", "X-Tenant-ID": "1"},
    )
    record(
        "Resources: Authenticated Download",
        download_res.status_code == 200 and len(download_res.content) == len(file_bytes),
        f"Received {len(download_res.content)} bytes",
    )

    # 5. Facilities: Availability and Booking
    fac_list = (
        await client.get("/api/facilities", headers={"Authorization": f"Bearer {alex_token}", "X-Tenant-ID": "1"})
    ).json()
    record("Facilities: List Available", len(fac_list) > 0, f"Found {len(fac_list)} facilities")
    target_fac = fac_list[0]["id"]

    book_res = await client.post(
        f"/api/facilities/{target_fac}/book",
        headers={"Authorization": f"Bearer {alex_token}", "X-Tenant-ID": "1"},
        json={
            "facility_id": target_fac,
            "date": "2026-12-28",
            "start_time": "15:00",
            "end_time": "17:00",
            "purpose": "Hardware integration test",
        },
    )
    record("Facilities: Book Facility", book_res.status_code == 201, f"Booking ID: {book_res.json().get('id')}")
    booking_id = book_res.json()["id"]

    cancel_booking = await client.delete(
        f"/api/facilities/bookings/{booking_id}",
        headers={"Authorization": f"Bearer {alex_token}", "X-Tenant-ID": "1"},
    )
    record("Facilities: Cancel Booking", cancel_booking.status_code == 200, f"Cancelled booking ID: {booking_id}")

    # 6. Helpdesk: Create Ticket, Reply, Resolve
    ticket_res = await client.post(
        "/api/helpdesk/tickets",
        headers={"Authorization": f"Bearer {alex_token}", "X-Tenant-ID": "1"},
        json={
            "category": "hostel",
            "priority": "high",
            "title": "Air Conditioning Maintenance in Hostel B",
            "description": "AC unit in Room 302 is vibrating heavily.",
        },
    )
    record("Helpdesk: Create Ticket", ticket_res.status_code == 201, f"Ticket: {ticket_res.json().get('ticket_number')}")
    ticket_id = ticket_res.json()["id"]

    reply_res = await client.post(
        f"/api/helpdesk/tickets/{ticket_id}/reply",
        headers={"Authorization": f"Bearer {apex_admin_token}", "X-Tenant-ID": "1"},
        json={"message": "Maintenance team has been dispatched to Room 302."},
    )
    record("Helpdesk: Admin Reply", reply_res.status_code == 200, f"Message ID: {reply_res.json().get('id')}")

    resolve_res = await client.patch(
        f"/api/helpdesk/tickets/{ticket_id}/status?status_val=resolved",
        headers={"Authorization": f"Bearer {apex_admin_token}", "X-Tenant-ID": "1"},
    )
    record(
        "Helpdesk: Resolve Ticket",
        resolve_res.status_code == 200 and resolve_res.json()["status"] == "resolved",
        f"Status: {resolve_res.json().get('status')}",
    )

    # 7. Lost & Found: Publish Item and Submit Claim
    item_res = await client.post(
        "/api/lost-found",
        headers={"Authorization": f"Bearer {alex_token}", "X-Tenant-ID": "1"},
        json={
            "type": "lost",
            "category": "Electronics",
            "title": f"Blue Mechanical Keyboard {uuid.uuid4().hex[:4]}",
            "description": "Keychron K2 wireless keyboard left in Lab 4",
            "location": "Turing Lab Room 204",
            "date_reported": "2026-11-28",
        },
    )
    record("Lost & Found: Report Item", item_res.status_code == 201, f"Item ID: {item_res.json().get('id')}")
    item_id = item_res.json()["id"]

    claim_res = await client.post(
        f"/api/lost-found/{item_id}/claim",
        headers={"Authorization": f"Bearer {other_token}", "X-Tenant-ID": "1"},
        json={"verification_details": "Serial number is K2-89218 with brown switches"},
    )
    record("Lost & Found: File Claim", claim_res.status_code == 200, f"Claim status: {claim_res.json().get('status')}")

    # 8. Student Network: Directory and Study Groups
    dir_res = await client.get(
        "/api/network/directory",
        headers={"Authorization": f"Bearer {alex_token}", "X-Tenant-ID": "1"},
    )
    record(
        "Network: Discover Peers",
        dir_res.status_code == 200 and len(dir_res.json()) > 0,
        f"Found {len(dir_res.json())} peers",
    )

    group_res = await client.post(
        "/api/network/study-groups",
        headers={"Authorization": f"Bearer {alex_token}", "X-Tenant-ID": "1"},
        json={
            "name": f"Algorithmic Thinking Circle {uuid.uuid4().hex[:4]}",
            "subject": "Algorithms",
            "department": "CSE",
            "description": "LeetCode hard and graph theory preparation",
            "max_members": 4,
            "meeting_link": "https://meet.google.com/xyz-demo",
        },
    )
    record("Network: Create Study Group", group_res.status_code == 201, f"Group ID: {group_res.json().get('id')}")

    # 9. Academic Planner: Schedule Items
    plan_res = await client.post(
        "/api/planner/schedule",
        headers={"Authorization": f"Bearer {alex_token}", "X-Tenant-ID": "1"},
        json={
            "title": "Operating Systems Virtual Memory Lab",
            "type": "assignment",
            "date": "2026-12-10",
            "start_time": "14:00",
            "end_time": "16:00",
            "location": "Turing Lab Room 204",
            "notes": "Bring memory virtualization pre-lab notes",
        },
    )
    record("Planner: Add Item", plan_res.status_code == 201, f"Item ID: {plan_res.json().get('id')}")
    plan_id = plan_res.json()["id"]

    plan_del = await client.delete(
        f"/api/planner/schedule/{plan_id}",
        headers={"Authorization": f"Bearer {alex_token}", "X-Tenant-ID": "1"},
    )
    record("Planner: Delete Item", plan_del.status_code == 204, f"Deleted schedule item ID: {plan_id}")

    # 10. Marketplace: Peer-to-Peer Exchange
    market_res = await client.post(
        "/api/marketplace",
        headers={"Authorization": f"Bearer {alex_token}", "X-Tenant-ID": "1"},
        json={
            "title": f"Computer Architecture Textbook 5th Ed {uuid.uuid4().hex[:4]}",
            "description": "Mint condition, no pencil markings",
            "category": "Textbooks",
            "price": 450.0,
            "condition": "like_new",
        },
    )
    record("Marketplace: Post Listing", market_res.status_code == 201, f"Listing ID: {market_res.json().get('id')}")
    mkt_id = market_res.json()["id"]

    reserve_res = await client.patch(
        f"/api/marketplace/{mkt_id}/status",
        headers={"Authorization": f"Bearer {alex_token}", "X-Tenant-ID": "1"},
        json={"status": "reserved"},
    )
    record(
        "Marketplace: Update Status to Reserved",
        reserve_res.status_code == 200 and reserve_res.json()["status"] == "reserved",
        f"Status: {reserve_res.json().get('status')}",
    )

    # 11. Polls: Create and Vote
    poll_res = await client.post(
        "/api/polls",
        headers={"Authorization": f"Bearer {alex_token}", "X-Tenant-ID": "1"},
        json={
            "title": f"E2E Acceptance Vote {uuid.uuid4().hex[:4]}",
            "question": "Which tech stack is most productive for university portals?",
            "is_anonymous": False,
            "options": ["React + FastAPI", "Next.js + Node", "Vue + Django"],
        },
    )
    record("Polls: Create Poll", poll_res.status_code == 201, f"Poll ID: {poll_res.json().get('id')}")
    poll_id = poll_res.json()["id"]
    option_id = poll_res.json()["options"][0]["id"]

    vote_res = await client.post(
        f"/api/polls/{poll_id}/vote",
        headers={"Authorization": f"Bearer {alex_token}", "X-Tenant-ID": "1"},
        json={"option_id": option_id},
    )
    record(
        "Polls: Cast Vote",
        vote_res.status_code == 200 and vote_res.json()["total_votes"] == 1,
        f"Total votes: {vote_res.json().get('total_votes')}",
    )

    # 12. Notifications Engine
    notif_list = (
        await client.get("/api/notifications", headers={"Authorization": f"Bearer {alex_token}", "X-Tenant-ID": "1"})
    ).json()
    record(
        "Notifications: Fetch Notifications",
        len(notif_list) > 0,
        f"Found {len(notif_list)} notifications for Alex",
    )
    unread_id = notif_list[0]["id"]

    read_res = await client.patch(
        f"/api/notifications/{unread_id}/read",
        headers={"Authorization": f"Bearer {alex_token}", "X-Tenant-ID": "1"},
    )
    record(
        "Notifications: Mark as Read",
        read_res.status_code == 200 and read_res.json()["is_read"] is True,
        f"Notification #{unread_id} marked read",
    )

    # 13. Universal Search
    search_res = await client.get(
        "/api/search?q=Engineering",
        headers={"Authorization": f"Bearer {alex_token}", "X-Tenant-ID": "1"},
    )
    total_found = search_res.json().get("total_matches", 0)
    record(
        "Universal Search: Multi-Entity Search",
        search_res.status_code == 200 and total_found > 0,
        f"Found {total_found} cross-module matches",
    )

    # 14. Campus Intelligence Assistant
    ai_res = await client.post(
        "/api/intelligence/query",
        headers={"Authorization": f"Bearer {alex_token}", "X-Tenant-ID": "1"},
        json={"query": "What events or hackathons are scheduled?"},
    )
    record(
        "Campus AI Assistant: Query Synthesis",
        ai_res.status_code == 200 and len(ai_res.json()["response"]) > 0,
        f"AI Answer: {ai_res.json()['response'][:80]}...",
    )

    # 15. Super Admin Console
    overview_res = await client.get(
        "/api/super-admin/overview",
        headers={"Authorization": f"Bearer {super_token}"},
    )
    record(
        "Super Admin: Platform Overview",
        overview_res.status_code == 200 and overview_res.json()["total_institutions"] >= 2,
        f"Institutions: {overview_res.json().get('total_institutions')}, Users: {overview_res.json().get('total_users')}",
    )

    assert len(results) == 36


if __name__ == "__main__":
    import sys

    sys.exit(pytest.main([__file__, "-v"]))
