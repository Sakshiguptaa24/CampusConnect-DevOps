from typing import Any, Dict, Tuple
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit
from sqlalchemy import event
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase
from app.core.config import settings


def normalize_async_database_url(raw_url: str) -> Tuple[str, Dict[str, Any]]:
    """
    Normalize SQLite or PostgreSQL connection URLs for SQLAlchemy async drivers.
    Translates postgres:// or postgresql:// to postgresql+asyncpg:// and maps
    sslmode query parameters into asyncpg connect_args['ssl'].
    """
    url = (raw_url or "").strip()
    if "sqlite" in url:
        return url, {"check_same_thread": False}

    if url.startswith("postgres://"):
        url = "postgresql+asyncpg://" + url[len("postgres://") :]
    elif url.startswith("postgresql://"):
        url = "postgresql+asyncpg://" + url[len("postgresql://") :]

    connect_args: Dict[str, Any] = {}
    parsed = urlsplit(url)
    if parsed.query:
        filtered_params = []
        for k, v in parse_qsl(parsed.query, keep_blank_values=True):
            key_lower = k.lower()
            if key_lower == "sslmode":
                val_lower = v.lower()
                if val_lower != "disable":
                    connect_args["ssl"] = "require"
            elif key_lower == "channel_binding":
                continue
            else:
                filtered_params.append((k, v))
        url = urlunsplit((parsed.scheme, parsed.netloc, parsed.path, urlencode(filtered_params), parsed.fragment))

    return url, connect_args


ASYNC_DATABASE_URL, CONNECT_ARGS = normalize_async_database_url(settings.DATABASE_URL)

engine = create_async_engine(
    ASYNC_DATABASE_URL,
    echo=False,
    connect_args=CONNECT_ARGS,
)

if "sqlite" in ASYNC_DATABASE_URL:

    @event.listens_for(engine.sync_engine, "connect")
    def _configure_sqlite_pragmas(dbapi_conn, _connection_record):
        cursor = dbapi_conn.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.execute("PRAGMA busy_timeout=5000")
        cursor.close()


async_session_maker = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


async def get_db():
    async with async_session_maker() as session:
        try:
            yield session
        finally:
            await session.close()


async def create_all_tables():
    from sqlalchemy import inspect, text
    import app.models  # noqa: F401

    def _sync_create_and_migrate(sync_conn):
        Base.metadata.create_all(sync_conn)
        inspector = inspect(sync_conn)
        if "academic_schedules" in inspector.get_table_names():
            cols = {col["name"] for col in inspector.get_columns("academic_schedules")}
            if "is_completed" not in cols:
                sync_conn.execute(
                    text("ALTER TABLE academic_schedules ADD COLUMN is_completed BOOLEAN NOT NULL DEFAULT 0")
                )

    async with engine.begin() as conn:
        await conn.run_sync(_sync_create_and_migrate)
