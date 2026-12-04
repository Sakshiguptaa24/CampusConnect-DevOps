from datetime import datetime, timedelta, timezone
import logging
import uuid

import httpx
from fastapi import HTTPException
from jose import jwt
import pytest
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app import main as main_module
from app.core import seed as seed_module
from app.core.config import Settings, settings
from app.core.database import Base
from app.core.public_demo_seed import seed_public_demo
from app.core.security import require_club_admin
from app.models.institution import Institution
from app.models.user import User


async def _login(client: httpx.AsyncClient, email: str, password: str) -> tuple[str, dict]:
    res = await client.post("/api/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, f"Login failed for {email}: {res.text}"
    body = res.json()
    return body["access_token"], body["user"]


@pytest.mark.asyncio
async def test_public_student_accounts_rbac_and_escalation_blocked(seeded_async_client):
    """Verify both public demo student accounts cannot access privileged endpoints or escalate privileges."""
    client, _ = seeded_async_client

    apex_token, apex_user = await _login(client, "student@campusconnect.com", "Student@123")
    metro_token, metro_user = await _login(client, "student@metro.edu", "MetroStudent@123")

    assert apex_user["role"] == "student" and apex_user["is_admin"] is False
    assert metro_user["role"] == "student" and metro_user["is_admin"] is False
    assert "hashed_password" not in apex_user
    assert "hashed_password" not in metro_user

    # Test both public student tokens against Super Admin, Institution Admin, and Faculty endpoints
    for token in (apex_token, metro_token):
        headers = {"Authorization": f"Bearer {token}"}

        super_admin_requests = [
            ("GET", "/api/super-admin/overview", None),
            ("GET", "/api/super-admin/institutions", None),
            ("PATCH", "/api/super-admin/institutions/1/status?is_active=false", None),
            ("PATCH", "/api/super-admin/institutions/1/plan?plan=free", None),
            ("GET", "/api/super-admin/audit-logs", None),
            ("POST", "/api/institutions", {"name": "Rogue Inst", "slug": f"r-{uuid.uuid4().hex[:4]}"}),
        ]
        for method, path, payload in super_admin_requests:
            res = await client.request(method, path, headers=headers, json=payload)
            assert res.status_code == 403, f"Expected 403 on {method} {path}, got {res.status_code}: {res.text}"

        inst_admin_requests = [
            ("GET", "/api/admin/users", None),
            ("PUT", f"/api/admin/users/{apex_user['id']}/toggle-active", None),
            ("PUT", f"/api/admin/users/{apex_user['id']}/toggle-admin", None),
            ("GET", "/api/admin/events/1/export-csv", None),
            ("GET", "/api/analytics/dashboard", None),
            ("GET", "/api/analytics/categories", None),
            (
                "POST",
                "/api/events",
                {
                    "title": "Unauthorized Event",
                    "description": "Should fail",
                    "date": "2026-12-20",
                    "time": "10:00",
                    "location": "Auditorium",
                    "category": "Tech",
                    "capacity": 50,
                    "institution_id": 1,
                },
            ),
            ("DELETE", "/api/events/1", None),
            ("GET", "/api/registrations/event/1/participants", None),
            ("POST", "/api/attendance/verify", {"qr_code": "fake-qr-code"}),
            ("GET", "/api/attendance/stats/1", None),
            (
                "POST",
                "/api/facilities",
                {"name": "Hack Room", "type": "lab", "location": "B1", "capacity": 20},
            ),
            ("PATCH", "/api/helpdesk/tickets/1/status?status_val=closed", None),
            ("PUT", "/api/institutions/1", {"name": "Hijacked Name"}),
        ]
        for method, path, payload in inst_admin_requests:
            res = await client.request(method, path, headers=headers, json=payload)
            assert res.status_code == 403, f"Expected 403 on {method} {path}, got {res.status_code}: {res.text}"

        # Faculty-or-admin endpoints
        feed_res = await client.post(
            "/api/feed",
            headers=headers,
            json={"title": "Fake Official Notice", "content": "Unauthorized", "category": "general"},
        )
        assert feed_res.status_code == 403
        del_feed_res = await client.delete("/api/feed/1", headers=headers)
        assert del_feed_res.status_code == 403

        # Escalation attempt via spoofed tenant/admin headers
        spoofed_headers = {
            **headers,
            "X-Tenant-ID": "2",
            "X-Institution-ID": "2",
            "X-Admin": "true",
            "X-Role": "super_admin",
        }
        spoof_res = await client.get("/api/admin/users", headers=spoofed_headers)
        assert spoof_res.status_code == 403

    # Club-admin dependency enforces role gate against students
    student_model = User(
        id=apex_user["id"],
        institution_id=1,
        email=apex_user["email"],
        hashed_password="x",
        full_name="Student",
        role="student",
        is_admin=False,
        is_active=True,
    )
    with pytest.raises(HTTPException) as exc_info:
        await require_club_admin(student_model)
    assert exc_info.value.status_code == 403

    # Signup mass-assignment attempt for role/is_admin/super_admin
    attacker_email = f"escalate_{uuid.uuid4().hex[:6]}@apex.edu"
    reg_res = await client.post(
        "/api/auth/register",
        json={
            "email": attacker_email,
            "full_name": "Escalation Tester",
            "password": "Password@123",
            "role": "super_admin",
            "is_admin": True,
            "institution_id": 2,
        },
    )
    assert reg_res.status_code == 201
    created = reg_res.json()
    assert created["role"] == "student"
    assert created["is_admin"] is False

    # Forged / tampered / expired JWT checks must return 401
    forged_wrong_sig = jwt.encode(
        {
            "sub": str(apex_user["id"]),
            "email": apex_user["email"],
            "is_admin": True,
            "role": "super_admin",
            "exp": datetime.now(timezone.utc) + timedelta(minutes=30),
        },
        "wrong-signing-key",
        algorithm=settings.ALGORITHM,
    )
    expired_token = jwt.encode(
        {
            "sub": str(apex_user["id"]),
            "email": apex_user["email"],
            "is_admin": False,
            "exp": datetime.now(timezone.utc) - timedelta(minutes=5),
        },
        "wrong-signing-key",
        algorithm=settings.ALGORITHM,
    )
    for bad_token in (forged_wrong_sig, expired_token, "not.a.jwt", ""):
        auth_header = {"Authorization": f"Bearer {bad_token}"} if bad_token else {}
        r = await client.get("/api/auth/me", headers=auth_header)
        assert r.status_code == 401


@pytest.mark.asyncio
async def test_cross_tenant_idor_and_registration_qr_fixes(seeded_async_client):
    """Verify multi-tenant isolation including fixed participant roster and QR lookup IDORs."""
    client, _ = seeded_async_client

    apex_admin_token, _ = await _login(client, "admin@campusconnect.com", "Admin@123")
    metro_admin_token, _ = await _login(client, "admin@metro.edu", "MetroAdmin@123")
    apex_student_token, _ = await _login(client, "student@campusconnect.com", "Student@123")
    metro_student_token, _ = await _login(client, "student@metro.edu", "MetroStudent@123")

    # Create a second Apex student to test same-tenant cross-user QR isolation too
    peer_email = f"apex_peer_{uuid.uuid4().hex[:6]}@apex.edu"
    peer_res = await client.post(
        "/api/auth/register",
        json={
            "email": peer_email,
            "full_name": "Apex Peer",
            "password": "Password@123",
            "institution_id": 1,
        },
    )
    assert peer_res.status_code == 201
    apex_peer_token, _ = await _login(client, peer_email, "Password@123")

    apex_admin_h = {"Authorization": f"Bearer {apex_admin_token}"}
    metro_admin_h = {"Authorization": f"Bearer {metro_admin_token}"}
    apex_student_h = {"Authorization": f"Bearer {apex_student_token}"}
    metro_student_h = {"Authorization": f"Bearer {metro_student_token}"}
    apex_peer_h = {"Authorization": f"Bearer {apex_peer_token}"}

    # Find an Apex event (tenant 1) and register Apex student for it
    apex_ev_res = await client.get("/api/events?institution_id=1")
    assert apex_ev_res.status_code == 200
    apex_event = apex_ev_res.json()["events"][0]
    apex_event_id = apex_event["id"]

    # Register Apex peer or Apex student (student might already be registered; handle either)
    reg_res = await client.post("/api/registrations", headers=apex_student_h, json={"event_id": apex_event_id})
    assert reg_res.status_code in (201, 400)
    my_regs = (await client.get("/api/registrations/my", headers=apex_student_h)).json()
    target_reg = next(r for r in my_regs if r["event_id"] == apex_event_id and r["status"] != "cancelled")
    reg_id = target_reg["id"]
    qr_code = target_reg["qr_code"]

    # Fixed IDOR #1: Metro admin MUST NOT list participants for an Apex event
    cross_participants = await client.get(
        f"/api/registrations/event/{apex_event_id}/participants",
        headers=metro_admin_h,
    )
    assert cross_participants.status_code == 403

    # Same-tenant Apex admin CAN list participants for the Apex event
    own_participants = await client.get(
        f"/api/registrations/event/{apex_event_id}/participants",
        headers=apex_admin_h,
    )
    assert own_participants.status_code == 200

    # Fixed IDOR #2: Metro admin, Metro student, and peer student MUST NOT fetch Apex registration QR
    for blocked_headers in (metro_admin_h, metro_student_h, apex_peer_h):
        res_qr = await client.get(f"/api/registrations/{reg_id}/qr", headers=blocked_headers)
        assert res_qr.status_code == 403

    # Owner and same-tenant Apex admin CAN fetch registration QR
    for allowed_headers in (apex_student_h, apex_admin_h):
        res_qr = await client.get(f"/api/registrations/{reg_id}/qr", headers=allowed_headers)
        assert res_qr.status_code == 200
        assert res_qr.json()["qr_code"] == qr_code

    # Fixed IDOR #3: Metro admin, Metro student, and peer student MUST NOT look up another student's/tenant's QR
    for blocked_headers in (metro_admin_h, metro_student_h, apex_peer_h):
        res_lookup = await client.get(f"/api/attendance/verify/{qr_code}", headers=blocked_headers)
        assert res_lookup.status_code == 403

    # Owner and same-tenant Apex admin CAN look up the QR ticket
    for allowed_headers in (apex_student_h, apex_admin_h):
        res_lookup = await client.get(f"/api/attendance/verify/{qr_code}", headers=allowed_headers)
        assert res_lookup.status_code == 200
        assert res_lookup.json()["registration_id"] == reg_id

    # Verify non-super-admin cannot override tenant via X-Tenant-ID on tenant-scoped modules
    club_slug = f"metro-priv-{uuid.uuid4().hex[:5]}"
    metro_club_res = await client.post(
        "/api/clubs",
        headers=metro_student_h,
        json={
            "name": f"Metro Private Club {club_slug}",
            "slug": club_slug,
            "category": "Tech",
            "description": "Metro only",
        },
    )
    assert metro_club_res.status_code == 201
    metro_club_name = metro_club_res.json()["name"]

    # Non-super-admin sending cross-tenant X-Tenant-ID header is explicitly denied (403)
    apex_clubs_spoofed = await client.get(
        "/api/clubs",
        headers={**apex_student_h, "X-Tenant-ID": "2", "X-Institution-ID": "2"},
    )
    assert apex_clubs_spoofed.status_code == 403

    # Query param institution_id override is also denied (403) for non-super-admin
    apex_clubs_query_spoof = await client.get("/api/clubs?institution_id=2", headers=apex_student_h)
    assert apex_clubs_query_spoof.status_code == 403

    # Normal Apex tenant read returns 200 and never exposes Metro clubs
    apex_clubs_plain = await client.get("/api/clubs", headers=apex_student_h)
    assert apex_clubs_plain.status_code == 200
    assert all(c["name"] != metro_club_name for c in apex_clubs_plain.json())

    # Cross-tenant search isolation: spoofed X-Tenant-ID rejected, and plain search returns 0 Metro clubs
    search_header_spoof = await client.get(
        f"/api/search?q={metro_club_name[:12]}",
        headers={**apex_student_h, "X-Tenant-ID": "2"},
    )
    assert search_header_spoof.status_code == 403

    search_plain = await client.get(f"/api/search?q={metro_club_name[:12]}", headers=apex_student_h)
    assert search_plain.status_code == 200
    assert len(search_plain.json()["clubs"]) == 0


@pytest.mark.asyncio
async def test_public_demo_seed_transactional_rollback_and_log_hygiene(tmp_path, monkeypatch, caplog):
    """Verify public demo seeding rolls back atomically on failure and never leaks internal passwords."""
    db_file = tmp_path / "public_demo_rollback.db"
    engine = create_async_engine(f"sqlite+aiosqlite:///{db_file}", echo=False)
    session_maker = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    prod_cfg = Settings(
        _env_file=None,
        ENVIRONMENT="production",
        SECRET_KEY="R9#mK2$pV7@xL4!nQ8^wZ5*tB1&yH6jD",
        ENABLE_DEMO_SEED=False,
    )

    # Simulate a mid-seed database failure AFTER institutions and users are flushed
    original_event_cls = seed_module.Event

    def failing_event(*args, **kwargs):
        raise RuntimeError("Simulated mid-seed database write failure")

    monkeypatch.setattr(seed_module, "Event", failing_event)

    try:
        async with session_maker() as db:
            with pytest.raises(RuntimeError, match="Simulated mid-seed database write failure"):
                await seed_public_demo(db, confirm_init=True, current_settings=prod_cfg)

        # Verify complete rollback: 0 institutions, 0 users, 0 events remain
        async with session_maker() as verify_db:
            inst_count = (await verify_db.execute(select(func.count(Institution.id)))).scalar()
            user_count = (await verify_db.execute(select(func.count(User.id)))).scalar()
            event_count = (await verify_db.execute(select(func.count(original_event_cls.id)))).scalar()
            assert inst_count == 0
            assert user_count == 0
            assert event_count == 0
    finally:
        monkeypatch.setattr(seed_module, "Event", original_event_cls)

    # Clean run with log capture
    with caplog.at_level(logging.INFO):
        async with session_maker() as db:
            seeded = await seed_public_demo(db, confirm_init=True, current_settings=prod_cfg)
            assert seeded is True

        # Idempotent rerun must return False without modifying data
        async with session_maker() as db:
            seeded_again = await seed_public_demo(db, confirm_init=True, current_settings=prod_cfg)
            assert seeded_again is False

    # Verify zero super_admin accounts and no leaked secret tokens in logs
    async with session_maker() as verify_db:
        super_count = (await verify_db.execute(select(func.count(User.id)).where(User.role == "super_admin"))).scalar()
        assert super_count == 0

    log_text = caplog.text.lower()
    for sensitive_marker in ("hashed_password", "superadmin@campusconnect.com", "password=", "token_urlsafe"):
        assert sensitive_marker not in log_text

    await engine.dispose()


@pytest.mark.asyncio
async def test_production_app_cors_docs_and_ready_sanitization(monkeypatch):
    """Verify production app disables Swagger/OpenAPI docs, enforces strict CORS, and sanitizes /ready errors."""
    prod_secret = "W8!nQ3#zR6@vT9$mP2^kL5&cX1*yH4jB"

    # Case 1: Production with empty CORS_ORIGINS allows no external origins and disables docs
    prod_empty_cors_cfg = Settings(
        _env_file=None,
        ENVIRONMENT="production",
        SECRET_KEY=prod_secret,
        ENABLE_DEMO_SEED=False,
        CORS_ORIGINS="",
    )
    assert main_module.resolve_cors_origins(prod_empty_cors_cfg) == []

    prod_app = main_module.create_app(prod_empty_cors_cfg)
    assert prod_app.docs_url is None
    assert prod_app.redoc_url is None
    assert prod_app.openapi_url is None

    # Force /ready DB failure without leaking raw exception text
    class FailingSessionCM:
        async def __aenter__(self):
            raise RuntimeError("postgresql+asyncpg://user:TOP_SECRET_PASS@internal-db:5432/prod failed")

        async def __aexit__(self, exc_type, exc, tb):
            return False

    monkeypatch.setattr(main_module, "async_session_maker", lambda: FailingSessionCM())

    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=prod_app), base_url="http://test") as client:
        for docs_path in ("/docs", "/redoc", "/openapi.json"):
            res = await client.get(docs_path)
            assert res.status_code == 404, f"Expected 404 on {docs_path} in production, got {res.status_code}"

        cors_evil = await client.options(
            "/health",
            headers={
                "Origin": "https://evil.example.com",
                "Access-Control-Request-Method": "GET",
            },
        )
        assert "access-control-allow-origin" not in cors_evil.headers

        ready_fail = await client.get("/ready")
        assert ready_fail.status_code == 503
        assert ready_fail.json() == {"status": "not_ready", "database": "unhealthy"}
        assert "TOP_SECRET_PASS" not in ready_fail.text

    # Case 2: Production CORS_ORIGINS strips wildcard '*' while keeping explicit HTTPS origins
    prod_explicit_cors_cfg = Settings(
        _env_file=None,
        ENVIRONMENT="production",
        SECRET_KEY=prod_secret,
        ENABLE_DEMO_SEED=False,
        CORS_ORIGINS="https://campusconnect.vercel.app, *",
    )
    assert main_module.resolve_cors_origins(prod_explicit_cors_cfg) == ["https://campusconnect.vercel.app"]
    prod_cors_app = main_module.create_app(prod_explicit_cors_cfg)

    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=prod_cors_app), base_url="http://test") as client:
        allowed = await client.get("/health", headers={"Origin": "https://campusconnect.vercel.app"})
        assert allowed.headers.get("access-control-allow-origin") == "https://campusconnect.vercel.app"

        blocked = await client.get("/health", headers={"Origin": "https://evil.example.com"})
        assert "access-control-allow-origin" not in blocked.headers


@pytest.mark.asyncio
async def test_qa_module_validations_concurrency_and_tenant_isolations(seeded_async_client):
    """Regression suite for feed comments/reactions, planner toggle, facility HH:MM checks, lost-found claims, closed polls, and concurrent registration locks."""
    import asyncio

    client, _ = seeded_async_client

    apex_admin_token, _ = await _login(client, "admin@campusconnect.com", "Admin@123")
    apex_student_token, _ = await _login(client, "student@campusconnect.com", "Student@123")
    metro_student_token, _ = await _login(client, "student@metro.edu", "MetroStudent@123")

    apex_admin_h = {"Authorization": f"Bearer {apex_admin_token}"}
    apex_stu_h = {"Authorization": f"Bearer {apex_student_token}"}
    metro_stu_h = {"Authorization": f"Bearer {metro_student_token}"}

    # 1. Feed comments + reactions + cross-tenant isolation
    feed_list = (await client.get("/api/feed", headers=apex_stu_h)).json()
    assert len(feed_list) > 0
    ann_id = feed_list[0]["id"]

    c_res = await client.post(
        f"/api/feed/{ann_id}/comments",
        headers=apex_stu_h,
        json={"content": "Helpful update!"},
    )
    assert c_res.status_code == 201
    assert c_res.json()["content"] == "Helpful update!"

    r_add = await client.post(f"/api/feed/{ann_id}/react", headers=apex_stu_h, json={"reaction": "like"})
    assert r_add.status_code == 200 and r_add.json()["status"] == "added"
    r_rem = await client.post(f"/api/feed/{ann_id}/react", headers=apex_stu_h, json={"reaction": "like"})
    assert r_rem.status_code == 200 and r_rem.json()["status"] == "removed"

    # Metro user must NOT comment or react on Apex announcement
    cross_c = await client.post(f"/api/feed/{ann_id}/comments", headers=metro_stu_h, json={"content": "Cross tenant"})
    assert cross_c.status_code == 404
    cross_r = await client.post(f"/api/feed/{ann_id}/react", headers=metro_stu_h, json={"reaction": "like"})
    assert cross_r.status_code == 404

    # 2. Planner task creation + completion toggle + cross-tenant denial
    pl_create = await client.post(
        "/api/planner/schedule",
        headers=apex_stu_h,
        json={
            "title": "Security QA Review",
            "type": "assignment",
            "date": "2026-12-21",
            "start_time": "09:00",
            "end_time": "10:00",
        },
    )
    assert pl_create.status_code == 201
    sched_id = pl_create.json()["id"]
    assert pl_create.json()["is_completed"] is False

    tog_res = await client.patch(f"/api/planner/schedule/{sched_id}/toggle", headers=apex_stu_h)
    assert tog_res.status_code == 200 and tog_res.json()["is_completed"] is True

    cross_tog = await client.patch(f"/api/planner/schedule/{sched_id}/toggle", headers=metro_stu_h)
    assert cross_tog.status_code == 404

    # 3. Facility HH:MM interval validation + overlap guard
    facs = (await client.get("/api/facilities", headers=apex_stu_h)).json()
    assert len(facs) > 0
    fac_id = facs[0]["id"]

    bad_fmt = await client.post(
        f"/api/facilities/{fac_id}/book",
        headers=apex_stu_h,
        json={"date": "2026-12-29", "start_time": "9:00", "end_time": "11:00", "purpose": "Bad format"},
    )
    assert bad_fmt.status_code == 400

    bad_range = await client.post(
        f"/api/facilities/{fac_id}/book",
        headers=apex_stu_h,
        json={"date": "2026-12-29", "start_time": "15:00", "end_time": "14:00", "purpose": "Reversed"},
    )
    assert bad_range.status_code == 400

    # 4. Lost & Found: own-claim block & duplicate-claim block
    lf_new = await client.post(
        "/api/lost-found",
        headers=apex_stu_h,
        json={
            "type": "found",
            "category": "electronics",
            "title": "USB Drive 64GB",
            "description": "Silver metal drive",
            "location": "Lab 3",
            "date_reported": "2026-12-03",
        },
    )
    assert lf_new.status_code == 201
    lf_id = lf_new.json()["id"]

    own_claim = await client.post(
        f"/api/lost-found/{lf_id}/claim",
        headers=apex_stu_h,
        json={"verification_details": "My own item"},
    )
    assert own_claim.status_code == 400

    peer_email = f"claim_peer_{uuid.uuid4().hex[:6]}@apex.edu"
    await client.post(
        "/api/auth/register",
        json={"email": peer_email, "full_name": "Claim Peer", "password": "Password@123", "institution_id": 1},
    )
    peer_token, _ = await _login(client, peer_email, "Password@123")
    peer_h = {"Authorization": f"Bearer {peer_token}"}

    first_claim = await client.post(
        f"/api/lost-found/{lf_id}/claim",
        headers=peer_h,
        json={"verification_details": "Has blue lanyard attached"},
    )
    assert first_claim.status_code == 200
    dup_claim = await client.post(
        f"/api/lost-found/{lf_id}/claim",
        headers=peer_h,
        json={"verification_details": "Trying duplicate claim"},
    )
    assert dup_claim.status_code == 400

    # 5. Polls: expired poll blocks votes
    expired_poll = await client.post(
        "/api/polls",
        headers=apex_stu_h,
        json={
            "title": "Expired Poll",
            "question": "Should this fail?",
            "is_anonymous": True,
            "expires_at": "2020-01-01",
            "options": ["Yes", "No"],
        },
    )
    assert expired_poll.status_code == 201
    ep_data = expired_poll.json()
    vote_exp = await client.post(
        f"/api/polls/{ep_data['id']}/vote",
        headers=apex_stu_h,
        json={"option_id": ep_data["options"][0]["id"]},
    )
    assert vote_exp.status_code == 400

    # 6. Marketplace: negative price and invalid status blocked
    neg_mkt = await client.post(
        "/api/marketplace",
        headers=apex_stu_h,
        json={"title": "Invalid", "description": "Neg", "category": "textbook", "price": -50, "condition": "good"},
    )
    assert neg_mkt.status_code == 400

    # 7. Concurrent registration lock safety on capacity=1 event
    cap1_ev = await client.post(
        "/api/events",
        headers=apex_admin_h,
        json={
            "title": "Single Seat Seminar",
            "description": "Capacity 1 race test",
            "date": "2026-12-28",
            "time": "11:00",
            "location": "Room 101",
            "category": "Seminar",
            "capacity": 1,
        },
    )
    assert cap1_ev.status_code == 201
    cap1_id = cap1_ev.json()["id"]

    r1, r2 = await asyncio.gather(
        client.post("/api/registrations", headers=apex_stu_h, json={"event_id": cap1_id}),
        client.post("/api/registrations", headers=peer_h, json={"event_id": cap1_id}),
    )
    assert r1.status_code == 201 and r2.status_code == 201
    statuses = sorted([r1.json()["status"], r2.json()["status"]])
    assert statuses == ["confirmed", "waitlisted"], f"Expected 1 confirmed + 1 waitlisted, got {statuses}"
