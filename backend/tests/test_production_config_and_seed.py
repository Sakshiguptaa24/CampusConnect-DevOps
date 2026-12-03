import os
import subprocess
import sys
import pytest
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker

from app.core.config import (
    Settings,
    DEV_DEFAULT_SECRET_KEY,
)
from app.core.database import normalize_async_database_url
from app.core.public_demo_seed import seed_public_demo
from app.core.security import verify_password
from app.core import config as config_module
from app.core import security as security_module
from app.core import seed as seed_module
from app import main as main_module
from app.core.database import Base
from app.models.institution import Institution
from app.models.user import User


# =============================================================================
# 1. PRODUCTION SECRET CONFIGURATION TESTS
# =============================================================================


def test_development_config_uses_dev_fallback_secret():
    cfg = Settings(_env_file=None, ENVIRONMENT="development", SECRET_KEY=None)
    assert cfg.ENVIRONMENT == "development"
    assert not cfg.is_production
    assert cfg.SECRET_KEY == DEV_DEFAULT_SECRET_KEY
    assert cfg.demo_seed_enabled is True


@pytest.mark.parametrize(
    "bad_secret",
    [
        None,
        "",
        "   ",
        "short",
        "campusconnect-secret-key-change-in-production-2024",
        DEV_DEFAULT_SECRET_KEY,
        "test-secret-key-for-ci-pipeline",
        "changeme",
        "secret",
        "your-secret-key",
    ],
)
def test_production_refuses_missing_or_default_secret(bad_secret):
    with pytest.raises(ValueError, match="Production startup refused"):
        Settings(_env_file=None, ENVIRONMENT="production", SECRET_KEY=bad_secret)


def test_production_accepts_strong_secret_and_disables_demo_seed_by_default():
    strong_secret = "xK9#vQ2mP8$zL4nR7wT1yB6jF3hD5cA0"
    cfg = Settings(_env_file=None, ENVIRONMENT="production", SECRET_KEY=strong_secret)
    assert cfg.is_production
    assert cfg.SECRET_KEY == strong_secret
    assert cfg.demo_seed_enabled is False


def test_jwt_sign_and_verify_use_validated_config(monkeypatch):
    strong_secret = "pR4!mN8@wZ2#kL9$vB5^xT7&cQ1*jF6y"
    prod_cfg = Settings(_env_file=None, ENVIRONMENT="production", SECRET_KEY=strong_secret)
    monkeypatch.setattr(config_module, "settings", prod_cfg)
    monkeypatch.setattr(security_module, "settings", prod_cfg)

    token = security_module.create_access_token({"sub": "42", "email": "u@apex.edu", "is_admin": False})
    payload = security_module.verify_token(token)
    assert payload is not None
    assert payload["sub"] == "42"

    # Mutating SECRET_KEY to a known dev default in production must fail verification/signing
    monkeypatch.setattr(prod_cfg, "SECRET_KEY", DEV_DEFAULT_SECRET_KEY)
    with pytest.raises(ValueError, match="Production startup refused"):
        security_module.create_access_token({"sub": "42"})
    with pytest.raises(ValueError, match="Production startup refused"):
        security_module.verify_token(token)


def test_subprocess_production_startup_refuses_missing_secret(tmp_path):
    backend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    env = os.environ.copy()
    env["ENVIRONMENT"] = "production"
    env["SECRET_KEY"] = "campusconnect-secret-key-change-in-production-2024"
    env["DATABASE_URL"] = f"sqlite+aiosqlite:///{tmp_path / 'subproc.db'}"

    proc = subprocess.run(
        [sys.executable, "-c", "from app.core.config import Settings; Settings(_env_file=None)"],
        cwd=backend_dir,
        env=env,
        capture_output=True,
        text=True,
    )
    assert proc.returncode != 0
    assert "Production startup refused" in proc.stderr


# =============================================================================
# 2. DEMO SEEDING CONFIGURATION & PERSISTENCE TESTS
# =============================================================================


@pytest.mark.asyncio
async def test_development_demo_seeding_enabled_and_idempotent(tmp_path, monkeypatch):
    db_path = tmp_path / "dev_seed.db"
    engine = create_async_engine(f"sqlite+aiosqlite:///{db_path}", connect_args={"check_same_thread": False})
    session_maker = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    dev_cfg = Settings(_env_file=None, ENVIRONMENT="development")
    assert dev_cfg.demo_seed_enabled is True

    monkeypatch.setattr(seed_module, "settings", dev_cfg)
    monkeypatch.setattr(main_module, "settings", dev_cfg)
    monkeypatch.setattr(main_module, "async_session_maker", session_maker)

    async def init_tables():
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

    monkeypatch.setattr(main_module, "create_all_tables", init_tables)

    # First startup seeds demo data
    async with main_module.lifespan(main_module.app):
        async with session_maker() as db:
            inst_count = (await db.execute(select(func.count(Institution.id)))).scalar_one()
            user_count = (await db.execute(select(func.count(User.id)))).scalar_one()
            assert inst_count == 2
            assert user_count >= 7

    # Repeated development startup remains idempotent without duplicating or overwriting
    async with main_module.lifespan(main_module.app):
        async with session_maker() as db:
            inst_count_after = (await db.execute(select(func.count(Institution.id)))).scalar_one()
            user_count_after = (await db.execute(select(func.count(User.id)))).scalar_one()
            assert inst_count_after == inst_count
            assert user_count_after == user_count

    await engine.dispose()


@pytest.mark.asyncio
async def test_production_demo_seeding_disabled_by_default(tmp_path, monkeypatch):
    db_path = tmp_path / "prod_noseed.db"
    engine = create_async_engine(f"sqlite+aiosqlite:///{db_path}", connect_args={"check_same_thread": False})
    session_maker = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    prod_cfg = Settings(
        _env_file=None,
        ENVIRONMENT="production",
        SECRET_KEY="pR4!mN8@wZ2#kL9$vB5^xT7&cQ1*jF6y",
    )
    assert prod_cfg.demo_seed_enabled is False

    monkeypatch.setattr(seed_module, "settings", prod_cfg)
    monkeypatch.setattr(main_module, "settings", prod_cfg)
    monkeypatch.setattr(main_module, "async_session_maker", session_maker)

    async def init_tables():
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

    monkeypatch.setattr(main_module, "create_all_tables", init_tables)

    async with main_module.lifespan(main_module.app):
        async with session_maker() as db:
            inst_count = (await db.execute(select(func.count(Institution.id)))).scalar_one()
            user_count = (await db.execute(select(func.count(User.id)))).scalar_one()
            assert inst_count == 0
            assert user_count == 0

    # Direct invocation of seed_database in production is also blocked
    async with session_maker() as db:
        with pytest.raises(RuntimeError, match="Demo seeding is disabled in production"):
            await seed_module.seed_database(db)

    await engine.dispose()


def test_production_with_demo_seed_explicitly_enabled_is_rejected():
    with pytest.raises(ValueError, match="ENABLE_DEMO_SEED=true is not permitted in production"):
        Settings(
            _env_file=None,
            ENVIRONMENT="production",
            SECRET_KEY="pR4!mN8@wZ2#kL9$vB5^xT7&cQ1*jF6y",
            ENABLE_DEMO_SEED=True,
        )


@pytest.mark.asyncio
async def test_existing_database_records_remain_intact(tmp_path, monkeypatch):
    db_path = tmp_path / "existing_data.db"
    engine = create_async_engine(f"sqlite+aiosqlite:///{db_path}", connect_args={"check_same_thread": False})
    session_maker = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    # Pre-populate custom non-demo institution & user
    async with session_maker() as db:
        custom_inst = Institution(
            id=1,
            slug="custom-uni",
            name="Custom University",
            domain="custom.edu",
            plan="enterprise",
            is_active=True,
        )
        custom_user = User(
            email="real.admin@custom.edu",
            full_name="Real Administrator",
            hashed_password="hashed-value-do-not-overwrite",
            role="institution_admin",
            institution_id=1,
            is_admin=True,
            is_active=True,
        )
        db.add_all([custom_inst, custom_user])
        await db.commit()

    dev_cfg = Settings(_env_file=None, ENVIRONMENT="development", ENABLE_DEMO_SEED=True)
    monkeypatch.setattr(seed_module, "settings", dev_cfg)
    monkeypatch.setattr(main_module, "settings", dev_cfg)
    monkeypatch.setattr(main_module, "async_session_maker", session_maker)

    async def init_tables():
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

    monkeypatch.setattr(main_module, "create_all_tables", init_tables)

    async with main_module.lifespan(main_module.app):
        async with session_maker() as db:
            insts = (await db.execute(select(Institution))).scalars().all()
            users = (await db.execute(select(User))).scalars().all()
            assert len(insts) == 1
            assert insts[0].slug == "custom-uni"
            assert insts[0].name == "Custom University"
            assert len(users) == 1
            assert users[0].email == "real.admin@custom.edu"
            assert users[0].hashed_password == "hashed-value-do-not-overwrite"

    await engine.dispose()


def test_normalize_async_database_url_for_postgres_and_sqlite():
    sqlite_url, sqlite_args = normalize_async_database_url("sqlite+aiosqlite:///./campusconnect.db")
    assert sqlite_url == "sqlite+aiosqlite:///./campusconnect.db"
    assert sqlite_args == {"check_same_thread": False}

    neon_url, neon_args = normalize_async_database_url(
        "postgresql://user:pass@ep-demo.us-east-2.aws.neon.tech/campusconnect?sslmode=require&channel_binding=require"
    )
    assert neon_url == "postgresql+asyncpg://user:pass@ep-demo.us-east-2.aws.neon.tech/campusconnect"
    assert neon_args == {"ssl": "require"}

    render_url, render_args = normalize_async_database_url("postgres://u:p@host:5432/db?sslmode=disable")
    assert render_url == "postgresql+asyncpg://u:p@host:5432/db"
    assert render_args == {}


@pytest.mark.asyncio
async def test_public_demo_seed_safeguards_and_idempotency(tmp_path):
    db_path = tmp_path / "public_demo.db"
    engine = create_async_engine(f"sqlite+aiosqlite:///{db_path}", connect_args={"check_same_thread": False})
    session_maker = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    dev_cfg = Settings(_env_file=None, ENVIRONMENT="development")
    prod_cfg = Settings(
        _env_file=None,
        ENVIRONMENT="production",
        SECRET_KEY="pR4!mN8@wZ2#kL9$vB5^xT7&cQ1*jF6y",
        ENABLE_DEMO_SEED=False,
    )

    async with session_maker() as db:
        # Must refuse without confirmation flag
        with pytest.raises(ValueError, match="confirm-public-demo-init"):
            await seed_public_demo(db, confirm_init=False, current_settings=prod_cfg)

        # Must refuse outside ENVIRONMENT=production
        with pytest.raises(RuntimeError, match="requires ENVIRONMENT=production"):
            await seed_public_demo(db, confirm_init=True, current_settings=dev_cfg)

        # Safe one-time initialization in production
        seeded = await seed_public_demo(db, confirm_init=True, current_settings=prod_cfg)
        assert seeded is True

        # Verify NO Super Admin account is created
        super_admins = (await db.execute(select(User).where(User.role == "super_admin"))).scalars().all()
        assert len(super_admins) == 0

        # Verify internal admin/faculty seed owners cannot use known dev passwords
        apex_admin = (await db.execute(select(User).where(User.email == "admin@campusconnect.com"))).scalar_one()
        metro_admin = (await db.execute(select(User).where(User.email == "admin@metro.edu"))).scalar_one()
        faculty = (await db.execute(select(User).where(User.email == "faculty@campusconnect.com"))).scalar_one()
        assert not verify_password("Admin@123", apex_admin.hashed_password)
        assert not verify_password("MetroAdmin@123", metro_admin.hashed_password)
        assert not verify_password("Faculty@123", faculty.hashed_password)

        # Verify non-admin student/club accounts exist across both tenants
        alex = (await db.execute(select(User).where(User.email == "student@campusconnect.com"))).scalar_one()
        maya = (await db.execute(select(User).where(User.email == "student@metro.edu"))).scalar_one()
        sarah = (await db.execute(select(User).where(User.email == "sarah.chen@campusconnect.com"))).scalar_one()
        assert alex.is_admin is False and alex.institution_id == 1
        assert maya.is_admin is False and maya.institution_id == 2
        assert sarah.is_admin is False and sarah.role == "club_admin" and sarah.institution_id == 1

        # Re-running must be strictly idempotent and leave records untouched
        user_count_before = (await db.execute(select(func.count(User.id)))).scalar_one()
        seeded_again = await seed_public_demo(db, confirm_init=True, current_settings=prod_cfg)
        user_count_after = (await db.execute(select(func.count(User.id)))).scalar_one()
        assert seeded_again is False
        assert user_count_after == user_count_before

    await engine.dispose()
