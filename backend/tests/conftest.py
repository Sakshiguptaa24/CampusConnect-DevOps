import asyncio
import os
import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker

from app.core.database import Base, get_db
from app.core.security import get_password_hash, create_access_token
from app.models.user import User
from app.models.event import Event
from app.models.registration import Registration
from app.main import app

TEST_DB_FILE = "./test_suite.db"
TEST_DATABASE_URL = f"sqlite+aiosqlite:///{TEST_DB_FILE}"

test_engine = create_async_engine(
    TEST_DATABASE_URL,
    echo=False,
    connect_args={"check_same_thread": False},
)
TestingSessionLocal = async_sessionmaker(
    test_engine, class_=AsyncSession, expire_on_commit=False
)


@pytest_asyncio.fixture(scope="session", autouse=True)
async def prepare_test_db():
    if os.path.exists(TEST_DB_FILE):
        try:
            os.remove(TEST_DB_FILE)
        except OSError:
            pass

    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    # Seed admin and student
    async with TestingSessionLocal() as session:
        admin = User(
            email="test_admin@campusconnect.com",
            full_name="Test Admin",
            hashed_password=get_password_hash("AdminPass123!"),
            is_admin=True,
            is_active=True,
            department="Admin Dept",
        )
        student = User(
            email="test_student@campusconnect.com",
            full_name="Test Student",
            hashed_password=get_password_hash("StudentPass123!"),
            is_admin=False,
            is_active=True,
            department="CS",
        )
        session.add_all([admin, student])
        await session.commit()


async def override_get_db():
    async with TestingSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()


app.dependency_overrides[get_db] = override_get_db


@pytest_asyncio.fixture
async def client():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


@pytest_asyncio.fixture
async def admin_token():
    async with TestingSessionLocal() as session:
        from sqlalchemy import select
        res = await session.execute(
            select(User).where(User.email == "test_admin@campusconnect.com")
        )
        user = res.scalar_one()
        return create_access_token({"sub": str(user.id), "email": user.email, "is_admin": True})


@pytest_asyncio.fixture
async def student_token():
    async with TestingSessionLocal() as session:
        from sqlalchemy import select
        res = await session.execute(
            select(User).where(User.email == "test_student@campusconnect.com")
        )
        user = res.scalar_one()
        return create_access_token({"sub": str(user.id), "email": user.email, "is_admin": False})


@pytest_asyncio.fixture
async def admin_headers(admin_token):
    return {"Authorization": f"Bearer {admin_token}"}


@pytest_asyncio.fixture
async def student_headers(student_token):
    return {"Authorization": f"Bearer {student_token}"}


@pytest_asyncio.fixture
async def seeded_async_client(tmp_path, monkeypatch):
    """
    Provide an isolated AsyncClient backed by a fresh temporary SQLite DB seeded
    with multi-tenant demo data and an isolated temporary upload directory.
    Never touches campusconnect.db or test_suite.db.
    """
    from app.core import config as config_module
    from app.core import security as security_module
    from app.core import seed as seed_module
    from app.core.config import Settings
    from app.core.seed import seed_database
    from app.api.routes import resources as resources_module

    iso_db_path = tmp_path / "isolated_e2e.db"
    iso_uploads_dir = tmp_path / "uploads"
    iso_uploads_dir.mkdir(parents=True, exist_ok=True)

    dev_settings = Settings(
        _env_file=None,
        ENVIRONMENT="development",
        ENABLE_DEMO_SEED=True,
        DATABASE_URL=f"sqlite+aiosqlite:///{iso_db_path}",
    )
    monkeypatch.setattr(config_module, "settings", dev_settings)
    monkeypatch.setattr(security_module, "settings", dev_settings)
    monkeypatch.setattr(seed_module, "settings", dev_settings)
    monkeypatch.setattr(resources_module, "UPLOAD_BASE_DIR", str(iso_uploads_dir))

    iso_engine = create_async_engine(
        f"sqlite+aiosqlite:///{iso_db_path}",
        echo=False,
        connect_args={"check_same_thread": False},
    )
    iso_session_maker = async_sessionmaker(iso_engine, class_=AsyncSession, expire_on_commit=False)

    async with iso_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with iso_session_maker() as seed_session:
        await seed_database(seed_session)

    async def override_iso_get_db():
        async with iso_session_maker() as session:
            try:
                yield session
            finally:
                await session.close()

    prev_override = app.dependency_overrides.get(get_db)
    app.dependency_overrides[get_db] = override_iso_get_db

    try:
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as ac:
            yield ac, iso_db_path
    finally:
        if prev_override is not None:
            app.dependency_overrides[get_db] = prev_override
        else:
            app.dependency_overrides.pop(get_db, None)
        await iso_engine.dispose()
