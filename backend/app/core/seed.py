import logging
import secrets
import uuid
from datetime import datetime, timezone, timedelta
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.security import get_password_hash
from app.models.institution import Institution
from app.models.user import User
from app.models.event import Event
from app.models.registration import Registration
from app.models.feed import Announcement
from app.models.club import Club, ClubMember, ClubPost
from app.models.resource import AcademicResource
from app.models.facility import Facility, FacilityBooking
from app.models.helpdesk import HelpdeskTicket, TicketMessage
from app.models.lost_found import LostFoundItem
from app.models.student_network import StudentProfile, StudyGroup, StudyGroupMember
from app.models.planner import AcademicSchedule
from app.models.marketplace import MarketplaceListing
from app.models.poll import CampusPoll, PollOption, PollVote
from app.models.notification import Notification

logger = logging.getLogger("campusconnect.seed")


async def seed_database(db: AsyncSession):
    """Seed comprehensive multi-tenant SaaS demo data for local development environments."""
    if settings.is_production:
        raise RuntimeError(
            "Demo seeding is disabled in production mode. Existing or production databases must not be seeded with demo credentials."
        )
    await _seed_demo_entities(
        db,
        include_super_admin=True,
        use_random_privileged_passwords=False,
    )


async def _seed_demo_entities(
    db: AsyncSession,
    *,
    include_super_admin: bool,
    use_random_privileged_passwords: bool,
) -> bool:
    """
    Idempotently seed multi-tenant campus data into an empty database within a transaction.
    Returns True if data was seeded, False if existing records were detected.
    Rolls back on failure so partially flushed records never persist on the session.
    """
    try:
        return await _populate_demo_entities(
            db,
            include_super_admin=include_super_admin,
            use_random_privileged_passwords=use_random_privileged_passwords,
        )
    except Exception:
        await db.rollback()
        raise


async def _populate_demo_entities(
    db: AsyncSession,
    *,
    include_super_admin: bool,
    use_random_privileged_passwords: bool,
) -> bool:
    """
    Idempotently seed multi-tenant campus data into an empty database.
    Returns True if data was seeded, False if existing records were detected.
    Never drops, truncates, or overwrites existing records.
    """
    inst_check = await db.execute(select(Institution).where(Institution.slug == "apex"))
    if inst_check.scalar_one_or_none():
        logger.info("Multi-tenant database already seeded. Skipping seed process.")
        return False

    existing_inst_count = (await db.execute(select(func.count(Institution.id)))).scalar_one() or 0
    existing_user_count = (await db.execute(select(func.count(User.id)))).scalar_one() or 0
    if existing_inst_count > 0 or existing_user_count > 0:
        logger.info(
            "Existing records detected (institutions=%s, users=%s). Skipping demo seed to avoid overwriting existing data.",
            existing_inst_count,
            existing_user_count,
        )
        return False

    logger.info(
        "Seeding CampusConnect 3.0 Multi-Tenant Platform demo data (include_super_admin=%s, restricted_admins=%s)...",
        include_super_admin,
        use_random_privileged_passwords,
    )
    now = datetime.now(timezone.utc)

    # 1. Institutions (auto-increment preserves Postgres sequence integrity)
    apex_inst = Institution(
        slug="apex",
        name="Apex Institute of Technology",
        domain="apex.edu",
        plan="enterprise",
        logo_url="https://images.unsplash.com/photo-1562774053-701939374585?w=200&auto=format&fit=crop&q=80",
        primary_color="#8B5CF6",
        is_active=True,
        settings_json='{"timezone": "Asia/Kolkata", "features": ["events", "feed", "clubs", "resources", "facilities", "helpdesk", "lost_found", "network", "planner", "marketplace", "polls"]}',
        created_at=now,
    )
    metro_inst = Institution(
        slug="metro",
        name="Metro State University",
        domain="metro.edu",
        plan="standard",
        logo_url="https://images.unsplash.com/photo-1541339907198-e08756dedf3f?w=200&auto=format&fit=crop&q=80",
        primary_color="#22D3EE",
        is_active=True,
        settings_json='{"timezone": "Asia/Kolkata", "features": ["events", "feed", "clubs", "resources", "helpdesk", "polls"]}',
        created_at=now,
    )
    db.add_all([apex_inst, metro_inst])
    await db.flush()

    apex_admin_pwd = secrets.token_urlsafe(32) if use_random_privileged_passwords else settings.ADMIN_PASSWORD
    metro_admin_pwd = secrets.token_urlsafe(32) if use_random_privileged_passwords else "MetroAdmin@123"
    faculty_pwd = secrets.token_urlsafe(32) if use_random_privileged_passwords else "Faculty@123"

    # 2. Users (Public demo skips Super Admin and locks privileged accounts with random passwords)
    apex_admin = User(
        email=settings.ADMIN_EMAIL,  # admin@campusconnect.com
        full_name="Dr. Eleanor Vance (Dean)",
        hashed_password=get_password_hash(apex_admin_pwd),
        role="institution_admin",
        institution_id=apex_inst.id,
        is_admin=True,
        is_active=True,
        department="Administration",
        phone="+1 555-0100",
        created_at=now,
    )
    apex_faculty = User(
        email="faculty@campusconnect.com",
        full_name="Prof. Robert Thorne",
        hashed_password=get_password_hash(faculty_pwd),
        role="faculty",
        institution_id=apex_inst.id,
        is_admin=False,
        is_active=True,
        department="Computer Science & Engineering",
        phone="+1 555-0105",
        created_at=now,
    )
    student_alex = User(
        email="student@campusconnect.com",
        full_name="Alex Johnson",
        hashed_password=get_password_hash("Student@123"),
        role="student",
        institution_id=apex_inst.id,
        is_admin=False,
        is_active=True,
        department="Computer Science & Engineering",
        phone="+1 555-0101",
        created_at=now,
    )
    student_sarah = User(
        email="sarah.chen@campusconnect.com",
        full_name="Sarah Chen",
        hashed_password=get_password_hash("Student@123"),
        role="club_admin",
        institution_id=apex_inst.id,
        is_admin=False,
        is_active=True,
        department="Information Technology",
        phone="+1 555-0102",
        created_at=now,
    )
    student_rahul = User(
        email="rahul.sharma@campusconnect.com",
        full_name="Rahul Sharma",
        hashed_password=get_password_hash("Student@123"),
        role="student",
        institution_id=apex_inst.id,
        is_admin=False,
        is_active=True,
        department="Mechanical Engineering",
        phone="+1 555-0103",
        created_at=now,
    )
    # Metro University Users
    metro_admin = User(
        email="admin@metro.edu",
        full_name="Marcus Sterling",
        hashed_password=get_password_hash(metro_admin_pwd),
        role="institution_admin",
        institution_id=metro_inst.id,
        is_admin=True,
        is_active=True,
        department="Campus IT Operations",
        phone="+1 555-0200",
        created_at=now,
    )
    metro_student = User(
        email="student@metro.edu",
        full_name="Maya Lin",
        hashed_password=get_password_hash("MetroStudent@123"),
        role="student",
        institution_id=metro_inst.id,
        is_admin=False,
        is_active=True,
        department="Robotics & AI",
        phone="+1 555-0201",
        created_at=now,
    )

    users_to_add = [
        apex_admin,
        apex_faculty,
        student_alex,
        student_sarah,
        student_rahul,
        metro_admin,
        metro_student,
    ]
    if include_super_admin:
        super_admin = User(
            email="superadmin@campusconnect.com",
            full_name="Platform Super Administrator",
            hashed_password=get_password_hash("SuperAdmin@123"),
            role="super_admin",
            institution_id=apex_inst.id,
            is_admin=True,
            is_active=True,
            department="Executive Management",
            phone="+1 555-0000",
            created_at=now,
        )
        users_to_add.insert(0, super_admin)

    db.add_all(users_to_add)
    await db.flush()

    # 3. Events for Apex Institute
    events_data = [
        {
            "institution_id": 1,
            "title": "AI & Cloud Tech Summit 2026",
            "description": "Explore cutting-edge advancements in generative AI, distributed cloud systems, and scalable infrastructure with industry pioneers from Google, AWS, and leading startups. Includes hands-on demo sessions.",
            "date": (now + timedelta(days=5)).strftime("%Y-%m-%d"),
            "time": "09:30",
            "end_time": "17:00",
            "location": "Main Auditorium, Science Block",
            "category": "Technology",
            "capacity": 50,
            "registered_count": 3,
            "image_url": "https://images.unsplash.com/photo-1540575467063-178a50c2df87?w=800&auto=format&fit=crop&q=80",
            "is_active": True,
            "created_by": apex_admin.id,
        },
        {
            "institution_id": 1,
            "title": "Campus Hackathon 24H: HackTheFuture",
            "description": "24-hour sprint to build AI-driven solutions addressing university and sustainability challenges. Meals, energy drinks, and mentor support provided throughout.",
            "date": (now + timedelta(days=12)).strftime("%Y-%m-%d"),
            "time": "10:00",
            "end_time": "10:00",
            "location": "Innovation Hub, 3rd Floor",
            "category": "Technology",
            "capacity": 2,  # Intentionally small to demo waitlist!
            "registered_count": 2,
            "image_url": "https://images.unsplash.com/photo-1504384308090-c894fdcc538d?w=800&auto=format&fit=crop&q=80",
            "is_active": True,
            "created_by": apex_admin.id,
        },
        {
            "institution_id": 1,
            "title": "Annual Cultural Fest - Resonance 2026",
            "description": "The largest collegiate cultural extravaganza featuring live music battles, inter-college choreography showdowns, dramatic performances, and gourmet street food stalls.",
            "date": (now + timedelta(days=18)).strftime("%Y-%m-%d"),
            "time": "16:00",
            "end_time": "22:00",
            "location": "Central Open Amphitheatre",
            "category": "Cultural",
            "capacity": 200,
            "registered_count": 2,
            "image_url": "https://images.unsplash.com/photo-1492684223066-81342ee5ff30?w=800&auto=format&fit=crop&q=80",
            "is_active": True,
            "created_by": apex_admin.id,
        },
        {
            "institution_id": 1,
            "title": "Design Systems & Modern UI/UX Masterclass",
            "description": "A deep dive into building enterprise-grade design systems with Figma and Tailwind CSS. Learn atomic design, accessibility tokens, and animation choreography.",
            "date": (now + timedelta(days=9)).strftime("%Y-%m-%d"),
            "time": "14:00",
            "end_time": "17:30",
            "location": "Design Lab 2B, Arts Building",
            "category": "Workshop",
            "capacity": 30,
            "registered_count": 2,
            "image_url": "https://images.unsplash.com/photo-1581291518857-4e27b48ff24e?w=800&auto=format&fit=crop&q=80",
            "is_active": True,
            "created_by": apex_admin.id,
        },
        {
            "institution_id": 2,
            "title": "Metro Robotics & Autonomous Systems Expo",
            "description": "Showcase of quadruped robotics, drone navigation algorithms, and industrial automation prototypes developed by Metro engineering labs.",
            "date": (now + timedelta(days=8)).strftime("%Y-%m-%d"),
            "time": "11:00",
            "end_time": "16:00",
            "location": "Metro Tech Pavilion",
            "category": "Technology",
            "capacity": 100,
            "registered_count": 1,
            "image_url": "https://images.unsplash.com/photo-1485827404703-89b55fcc595e?w=800&auto=format&fit=crop&q=80",
            "is_active": True,
            "created_by": metro_admin.id,
        },
    ]

    created_events = []
    for edata in events_data:
        event = Event(**edata)
        db.add(event)
        created_events.append(event)
    await db.flush()

    # Event Registrations
    ev_tech = created_events[0]
    ev_hack = created_events[1]
    ev_fest = created_events[2]
    ev_workshop = created_events[3]
    ev_metro = created_events[4]

    reg1 = Registration(
        user_id=student_sarah.id,
        event_id=ev_hack.id,
        status="confirmed",
        qr_code=str(uuid.uuid4()),
        registered_at=now - timedelta(hours=3),
    )
    reg2 = Registration(
        user_id=student_rahul.id,
        event_id=ev_hack.id,
        status="confirmed",
        qr_code=str(uuid.uuid4()),
        registered_at=now - timedelta(hours=2),
    )
    reg3 = Registration(
        user_id=student_alex.id,
        event_id=ev_hack.id,
        status="waitlisted",
        qr_code=str(uuid.uuid4()),
        registered_at=now - timedelta(hours=1),
        waitlist_position=1,
    )
    reg4 = Registration(
        user_id=student_alex.id,
        event_id=ev_tech.id,
        status="confirmed",
        qr_code=str(uuid.uuid4()),
        registered_at=now - timedelta(days=1),
    )
    reg5 = Registration(
        user_id=student_sarah.id,
        event_id=ev_tech.id,
        status="confirmed",
        qr_code=str(uuid.uuid4()),
        registered_at=now - timedelta(days=1),
    )
    reg6 = Registration(
        user_id=student_alex.id,
        event_id=ev_fest.id,
        status="confirmed",
        qr_code=str(uuid.uuid4()),
        registered_at=now - timedelta(days=2),
    )
    reg7 = Registration(
        user_id=student_alex.id,
        event_id=ev_workshop.id,
        status="attended",
        qr_code=str(uuid.uuid4()),
        registered_at=now - timedelta(days=3),
    )
    reg8 = Registration(
        user_id=metro_student.id,
        event_id=ev_metro.id,
        status="confirmed",
        qr_code=str(uuid.uuid4()),
        registered_at=now - timedelta(days=1),
    )
    db.add_all([reg1, reg2, reg3, reg4, reg5, reg6, reg7, reg8])

    # 4. Announcements (Campus Feed)
    announcements = [
        Announcement(
            institution_id=1,
            author_id=apex_admin.id,
            title="End-Semester Examination Schedule Published",
            content="The official timetable for Fall 2026 examinations is now available on the Academic Portal. Hall tickets will be issued starting Monday.",
            category="academic",
            priority="high",
            target_department="All Departments",
            is_pinned=True,
            published_at=now - timedelta(hours=10),
        ),
        Announcement(
            institution_id=1,
            author_id=apex_faculty.id,
            title="Annual Tech Summit 2026 Keynote Lineup Announced",
            content="We are thrilled to welcome engineering leaders from Google Cloud and DeepMind for keynote speeches on generative AI architectures in modern edge devices.",
            category="event",
            priority="medium",
            target_department="Computer Science & Engineering",
            is_pinned=False,
            published_at=now - timedelta(days=1),
        ),
        Announcement(
            institution_id=1,
            author_id=apex_admin.id,
            title="Scheduled Campus Wi-Fi & Network Maintenance",
            content="Core campus network upgrades will occur between 01:00 AM and 04:00 AM on Saturday. Internet services in hostel blocks will experience brief interruptions.",
            category="facility",
            priority="urgent",
            target_department="All Departments",
            is_pinned=False,
            published_at=now - timedelta(days=2),
        ),
        Announcement(
            institution_id=2,
            author_id=metro_admin.id,
            title="Welcome to Metro State University Fall Semester",
            content="Orientation week schedules and lab clearance badges are ready for pickup at the Central Student Services Desk.",
            category="general",
            priority="medium",
            target_department="All Departments",
            is_pinned=True,
            published_at=now - timedelta(hours=5),
        ),
    ]
    db.add_all(announcements)

    # 5. Clubs & Communities
    club_robotics = Club(
        institution_id=1,
        name="Apex Robotics & Automation Society",
        slug="robotics-apex",
        description="Pioneering autonomous drones, quadruped robotics, and embedded systems engineering.",
        category="Technical",
        lead_user_id=student_sarah.id,
        logo_url="https://images.unsplash.com/photo-1581092160607-ee22621dd758?w=100&auto=format&fit=crop&q=80",
        is_active=True,
        created_at=now,
    )
    club_acm = Club(
        institution_id=1,
        name="ACM Student Chapter",
        slug="acm-apex",
        description="Competitive programming, algorithmic research, hackathons, and software architecture workshops.",
        category="Technical",
        lead_user_id=student_alex.id,
        logo_url="https://images.unsplash.com/photo-1526374965328-7f61d4dc18c5?w=100&auto=format&fit=crop&q=80",
        is_active=True,
        created_at=now,
    )
    club_arts = Club(
        institution_id=1,
        name="Shutterbugs Photography & Media Guild",
        slug="shutterbugs-apex",
        description="Capturing campus life, visual storytelling, cinematic videography, and color theory masterclasses.",
        category="Arts",
        lead_user_id=student_rahul.id,
        logo_url="https://images.unsplash.com/photo-1516035069371-29a1b244cc32?w=100&auto=format&fit=crop&q=80",
        is_active=True,
        created_at=now,
    )
    club_metro = Club(
        institution_id=2,
        name="Metro Coding Society",
        slug="coding-metro",
        description="Metro State's open-source and competitive development collaborative.",
        category="Technical",
        lead_user_id=metro_student.id,
        is_active=True,
        created_at=now,
    )
    db.add_all([club_robotics, club_acm, club_arts, club_metro])
    await db.flush()

    # Club Members
    cm1 = ClubMember(club_id=club_robotics.id, user_id=student_sarah.id, role="lead")
    cm2 = ClubMember(club_id=club_robotics.id, user_id=student_alex.id, role="member")
    cm3 = ClubMember(club_id=club_acm.id, user_id=student_alex.id, role="lead")
    cm4 = ClubMember(club_id=club_acm.id, user_id=student_sarah.id, role="member")
    db.add_all([cm1, cm2, cm3, cm4])

    # Club Posts
    cp1 = ClubPost(
        club_id=club_robotics.id,
        author_id=student_sarah.id,
        content="Our drone team qualified for the National UAV Challenge! Team meeting tomorrow at 5 PM in Turing Lab.",
        created_at=now - timedelta(days=1),
    )
    db.add(cp1)

    # 6. Academic Resources Hub
    resources = [
        AcademicResource(
            institution_id=1,
            uploader_id=apex_faculty.id,
            title="Data Structures & Algorithms Comprehensive Lecture Notes",
            description="Complete handwritten and typed notes covering trees, graphs, DP, and asymptotic analysis.",
            department="Computer Science & Engineering",
            semester="Semester 3",
            subject="Data Structures",
            resource_type="notes",
            file_url="/files/dsa-notes.pdf",
            file_name="dsa-complete-notes.pdf",
            file_size_kb=3420,
            download_count=142,
            is_verified=True,
            created_at=now - timedelta(days=15),
        ),
        AcademicResource(
            institution_id=1,
            uploader_id=student_alex.id,
            title="Database Management Systems 2024-2025 Solved PYQs",
            description="Solved past year questions covering SQL normalization, ACID properties, and B-Tree indexing.",
            department="Computer Science & Engineering",
            semester="Semester 4",
            subject="DBMS",
            resource_type="pyq",
            file_url="/files/dbms-pyq-solved.pdf",
            file_name="dbms-pyq-2024-2025.pdf",
            file_size_kb=2150,
            download_count=89,
            is_verified=True,
            created_at=now - timedelta(days=10),
        ),
        AcademicResource(
            institution_id=1,
            uploader_id=apex_faculty.id,
            title="Applied Machine Learning Lab Manual & Syllabus v2.4",
            description="Official syllabus, experiment rubrics, and Python notebook templates for Semester 6.",
            department="Computer Science & Engineering",
            semester="Semester 6",
            subject="Machine Learning",
            resource_type="syllabus",
            file_url="/files/aml-syllabus-v2.pdf",
            file_name="aml-syllabus-2026.pdf",
            file_size_kb=1280,
            download_count=65,
            is_verified=True,
            created_at=now - timedelta(days=5),
        ),
    ]
    db.add_all(resources)

    # 7. Smart Facilities & Bookings (with overlap verification demo)
    fac_auditorium = Facility(
        institution_id=1,
        name="Vikram Sarabhai Main Auditorium",
        type="Auditorium",
        location="Science & Tech Complex, Ground Floor",
        capacity=500,
        is_available=True,
        image_url="https://images.unsplash.com/photo-1517457373958-b7bdd4587205?w=500&auto=format&fit=crop&q=80",
    )
    fac_lab = Facility(
        institution_id=1,
        name="Alan Turing High-Performance Computing Lab",
        type="Computer Lab",
        location="IT Tower, 3rd Floor, Room 302",
        capacity=60,
        is_available=True,
        image_url="https://images.unsplash.com/photo-1562774053-701939374585?w=500&auto=format&fit=crop&q=80",
    )
    fac_hall = Facility(
        institution_id=1,
        name="Sir CV Raman Executive Seminar Hall",
        type="Seminar Hall",
        location="Administrative Block, West Wing",
        capacity=90,
        is_available=True,
        image_url="https://images.unsplash.com/photo-1497366216548-37526070297c?w=500&auto=format&fit=crop&q=80",
    )
    db.add_all([fac_auditorium, fac_lab, fac_hall])
    await db.flush()

    # Confirmed booking for Turing Lab
    booking_date = (now + timedelta(days=1)).strftime("%Y-%m-%d")
    booking1 = FacilityBooking(
        institution_id=1,
        facility_id=fac_lab.id,
        user_id=apex_faculty.id,
        date=booking_date,
        start_time="14:00",
        end_time="16:00",
        purpose="AI Capstone Final Project Defense",
        status="confirmed",
        created_at=now,
    )
    db.add(booking1)

    # 8. Helpdesk & Support Tickets
    ticket1 = HelpdeskTicket(
        institution_id=1,
        ticket_number="TICK-1001",
        user_id=student_alex.id,
        category="Network & IT",
        priority="medium",
        title="Hostel Block 4 Wi-Fi DNS Resolution Errors",
        description="Frequent connection drops and 5-minute DNS stalls on eduroam Wi-Fi router on the 3rd floor corridor.",
        status="open",
        created_at=now - timedelta(hours=6),
        updated_at=now - timedelta(hours=6),
    )
    ticket2 = HelpdeskTicket(
        institution_id=1,
        ticket_number="TICK-1002",
        user_id=student_sarah.id,
        category="Library & Academic",
        priority="low",
        title="IEEE Xplore Institutional Remote Access Renewal",
        description="Remote VPN login for IEEE digital library database shows expired token.",
        status="resolved",
        created_at=now - timedelta(days=3),
        updated_at=now - timedelta(days=1),
        resolved_at=now - timedelta(days=1),
    )
    db.add_all([ticket1, ticket2])
    await db.flush()

    tm1 = TicketMessage(
        ticket_id=ticket1.id,
        sender_id=student_alex.id,
        message="Logs indicate access point 4-West loses upstream gateway connectivity periodically.",
        created_at=now - timedelta(hours=5),
    )
    tm2 = TicketMessage(
        ticket_id=ticket1.id,
        sender_id=apex_admin.id,
        message="Network operations team dispatched a technician to inspect switch 4-W.",
        created_at=now - timedelta(hours=2),
    )
    db.add_all([tm1, tm2])

    # 9. Lost & Found
    lf1 = LostFoundItem(
        institution_id=1,
        reporter_id=student_sarah.id,
        type="found",
        category="Electronics",
        title="Sony WH-1000XM4 Noise-Cancelling Headphones (Silver)",
        description="Found on the 2nd floor library reading table near row G.",
        location="Central Library, 2nd Floor",
        date_reported=(now - timedelta(days=1)).strftime("%Y-%m-%d"),
        status="open",
        contact_masked="s***@campusconnect.com",
        created_at=now - timedelta(days=1),
    )
    lf2 = LostFoundItem(
        institution_id=1,
        reporter_id=student_rahul.id,
        type="lost",
        category="Accessories",
        title="Casio fx-991EX Scientific Calculator with Blue Vinyl Sticker",
        description="Left inside Mechanical Design Lab 102 after Tuesday afternoon practicals.",
        location="Mechanical Engineering Block",
        date_reported=(now - timedelta(days=2)).strftime("%Y-%m-%d"),
        status="open",
        contact_masked="r***@campusconnect.com",
        created_at=now - timedelta(days=2),
    )
    db.add_all([lf1, lf2])

    # 10. Student Network Profiles & Study Groups
    prof_alex = StudentProfile(
        user_id=student_alex.id,
        bio="Junior CS major interested in distributed systems, modern web platforms, and machine learning infrastructure.",
        skills="Python, TypeScript, React, Docker, FastAPI, Go",
        interests="Cloud Architecture, Open Source, Hackathons",
        is_mentor=True,
        github_url="https://github.com/alex-johnson",
        linkedin_url="https://linkedin.com/in/alex-johnson-dev",
        is_directory_visible=True,
    )
    prof_sarah = StudentProfile(
        user_id=student_sarah.id,
        bio="IT senior specializing in autonomous robotics firmware and computer vision pipelines.",
        skills="C++, ROS2, OpenCV, PyTorch, Embedded C",
        interests="Robotics, Drone Avionics, Microcontrollers",
        is_mentor=True,
        github_url="https://github.com/sarah-chen",
        is_directory_visible=True,
    )
    db.add_all([prof_alex, prof_sarah])

    group1 = StudyGroup(
        institution_id=1,
        created_by=student_alex.id,
        name="LeetCode 75 & System Design Master Circle",
        subject="Technical Interview Prep",
        department="Computer Science & Engineering",
        description="Bi-weekly mock technical interviews, graph algorithms, and distributed system case studies.",
        max_members=8,
        meeting_link="https://meet.jit.si/Apex-LeetCode-Circle",
        created_at=now,
    )
    db.add(group1)
    await db.flush()

    sg_mem1 = StudyGroupMember(group_id=group1.id, user_id=student_alex.id)
    sg_mem2 = StudyGroupMember(group_id=group1.id, user_id=student_sarah.id)
    db.add_all([sg_mem1, sg_mem2])

    # 11. Personal Academic Planner & Deadlines
    schedules = [
        AcademicSchedule(
            institution_id=1,
            user_id=student_alex.id,
            title="Distributed Cloud Systems Lecture",
            type="class",
            day_of_week="Monday",
            start_time="09:30",
            end_time="11:00",
            location="Room 401, CS Tower",
            notes="Prof. Thorne - Review Paxos and Raft consensus protocols",
        ),
        AcademicSchedule(
            institution_id=1,
            user_id=student_alex.id,
            title="Advanced Operating Systems Lab",
            type="class",
            day_of_week="Wednesday",
            start_time="14:00",
            end_time="16:30",
            location="Turing Lab 302",
            notes="Kernel modules and memory management assignment",
        ),
        AcademicSchedule(
            institution_id=1,
            user_id=student_alex.id,
            title="AI Capstone Milestone 2 Submission",
            type="assignment",
            date=(now + timedelta(days=6)).strftime("%Y-%m-%d"),
            start_time="23:59",
            end_time="23:59",
            location="LMS Portal",
            notes="Submit model checkpoint weights and architecture report",
        ),
        AcademicSchedule(
            institution_id=1,
            user_id=student_alex.id,
            title="Database Systems Mid-Term Exam",
            type="exam",
            date=(now + timedelta(days=14)).strftime("%Y-%m-%d"),
            start_time="10:00",
            end_time="12:00",
            location="Main Exam Hall B",
            notes="Bring scientific calculator and student ID card",
        ),
    ]
    db.add_all(schedules)

    # 12. Student Marketplace (₹0 platform fee / direct peer-to-peer)
    listings = [
        MarketplaceListing(
            institution_id=1,
            seller_id=student_sarah.id,
            title="Introduction to Algorithms (CLRS 4th Edition)",
            description="Hardcover in immaculate condition. No markings, highlights, or tears. Essential for Semester 3 DSA.",
            category="textbook",
            price=450,
            condition="like_new",
            status="available",
            image_url="https://images.unsplash.com/photo-1544716278-ca5e3f4abd8c?w=400&auto=format&fit=crop&q=80",
            created_at=now - timedelta(days=2),
        ),
        MarketplaceListing(
            institution_id=1,
            seller_id=student_rahul.id,
            title="Casio fx-991ES Plus 2nd Gen Scientific Calculator",
            description="Fully functional with natural textbook display and slide-on protective hard case.",
            category="calculator",
            price=500,
            condition="good",
            status="available",
            image_url="https://images.unsplash.com/photo-1594980596870-8aa52a78d8cd?w=400&auto=format&fit=crop&q=80",
            created_at=now - timedelta(days=4),
        ),
        MarketplaceListing(
            institution_id=1,
            seller_id=student_alex.id,
            title="Foldable Ergonomic Laptop Stand (Aluminium)",
            description="Six adjustable height levels, portable silicone grips. Great for hostel desk setups.",
            category="hostel_gear",
            price=300,
            condition="like_new",
            status="available",
            image_url="https://images.unsplash.com/photo-1527864550417-7fd91fc51a46?w=400&auto=format&fit=crop&q=80",
            created_at=now - timedelta(days=1),
        ),
    ]
    db.add_all(listings)

    # 13. Campus Polls & Feedback
    poll1 = CampusPoll(
        institution_id=1,
        creator_id=apex_admin.id,
        title="Preferred Kickoff Timing for HackTheFuture 2026",
        question="To maximize convenience and project completion quality, when should our 24-hour campus hackathon begin?",
        is_anonymous=False,
        expires_at=(now + timedelta(days=10)).strftime("%Y-%m-%d"),
        created_at=now - timedelta(days=1),
    )
    poll2 = CampusPoll(
        institution_id=1,
        creator_id=student_alex.id,
        title="Cafeteria & Student Dining Improvements",
        question="Which healthy food station should be added to the Central Food Court this semester?",
        is_anonymous=True,
        expires_at=(now + timedelta(days=14)).strftime("%Y-%m-%d"),
        created_at=now - timedelta(days=3),
    )
    db.add_all([poll1, poll2])
    await db.flush()

    p1_opt1 = PollOption(poll_id=poll1.id, text="Friday 6:00 PM - Saturday 6:00 PM", vote_count=24)
    p1_opt2 = PollOption(poll_id=poll1.id, text="Saturday 10:00 AM - Sunday 10:00 AM", vote_count=52)
    p1_opt3 = PollOption(poll_id=poll1.id, text="Over upcoming Mid-Semester break", vote_count=11)

    p2_opt1 = PollOption(poll_id=poll2.id, text="Fresh Protein Bowls & Salad Bar", vote_count=38)
    p2_opt2 = PollOption(poll_id=poll2.id, text="Live South Indian Dosa/Idli Counter", vote_count=65)
    p2_opt3 = PollOption(poll_id=poll2.id, text="Pan-Asian Noodle & Dim Sum Corner", vote_count=42)

    db.add_all([p1_opt1, p1_opt2, p1_opt3, p2_opt1, p2_opt2, p2_opt3])
    await db.flush()

    # Pre-record a vote for Alex on Poll 1
    pv1 = PollVote(poll_id=poll1.id, user_id=student_alex.id, option_id=p1_opt2.id, voted_at=now - timedelta(hours=8))
    db.add(pv1)

    # 14. Notifications for Alex Johnson
    notifications = [
        Notification(
            institution_id=1,
            user_id=student_alex.id,
            title="Waitlist Position Update",
            message="You are #1 on the waitlist for HackTheFuture 24H. If a confirmed participant cancels, you will automatically be promoted!",
            type="alert",
            link="/events",
            is_read=False,
            created_at=now - timedelta(hours=2),
        ),
        Notification(
            institution_id=1,
            user_id=student_alex.id,
            title="Helpdesk Ticket Status",
            message="Technician dispatched to inspect hostel Wi-Fi switch for Ticket #TICK-1001.",
            type="ticket",
            link="/helpdesk",
            is_read=False,
            created_at=now - timedelta(hours=3),
        ),
        Notification(
            institution_id=1,
            user_id=student_alex.id,
            title="New Campus Announcement",
            message="End-Semester Examination Schedule for Fall 2026 has been officially released.",
            type="info",
            link="/feed",
            is_read=True,
            created_at=now - timedelta(hours=10),
        ),
    ]
    db.add_all(notifications)

    await db.commit()
    logger.info("CampusConnect 3.0 multi-tenant database seeding successfully completed.")
    return True
