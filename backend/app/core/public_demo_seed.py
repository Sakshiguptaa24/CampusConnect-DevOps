import argparse
import asyncio
import logging
import sys
from typing import Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, settings
from app.core.seed import _seed_demo_entities

logger = logging.getLogger("campusconnect.public_demo_seed")


async def seed_public_demo(
    db: AsyncSession,
    *,
    confirm_init: bool = False,
    current_settings: Optional[Settings] = None,
) -> bool:
    """
    Safely initialize one-time demo data for a public production deployment.

    Safeguards:
    1. Requires explicit confirm_init=True (--confirm-public-demo-init).
    2. Requires ENVIRONMENT=production (validates non-default strong SECRET_KEY
       and rejects ENABLE_DEMO_SEED=true).
    3. Strictly non-destructive and idempotent: never drops, truncates, or
       overwrites any existing tables or records.
    4. Creates NO Super Admin account and assigns cryptographically random
       unguessable passwords to privileged internal seed owner accounts.
    """
    if not confirm_init:
        raise ValueError("Refusing to initialize public demo without explicit --confirm-public-demo-init confirmation.")

    active_settings = current_settings or settings
    active_settings.validate_runtime_security()

    if not active_settings.is_production:
        raise RuntimeError(
            "Public demo initialization requires ENVIRONMENT=production with a strong non-default SECRET_KEY."
        )

    return await _seed_demo_entities(
        db,
        include_super_admin=False,
        use_random_privileged_passwords=True,
    )


async def _run_public_demo_cli(confirm_init: bool) -> int:
    from app.core.database import async_session_maker, create_all_tables

    settings.validate_runtime_security()
    if not settings.is_production:
        raise RuntimeError(
            "Refusing public demo init outside ENVIRONMENT=production. "
            "Set ENVIRONMENT=production, ENABLE_DEMO_SEED=false, and a strong SECRET_KEY."
        )

    # Non-destructive schema creation only (CREATE TABLE IF NOT EXISTS)
    await create_all_tables()
    async with async_session_maker() as db:
        seeded = await seed_public_demo(db, confirm_init=confirm_init, current_settings=settings)
        if seeded:
            logger.info("Public demo database initialized cleanly without Super Admin or default admin passwords.")
        else:
            logger.info("Existing database records preserved; no rows were modified or seeded.")
    return 0


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="One-time, non-destructive, idempotent CampusConnect 3.0 public demo initializer."
    )
    parser.add_argument(
        "--confirm-public-demo-init",
        action="store_true",
        help="Explicitly confirm one-time non-destructive initialization of safe public demo data.",
    )
    args = parser.parse_args(argv)
    if not args.confirm_public_demo_init:
        parser.error("--confirm-public-demo-init is required. Destructive resets are not supported.")
    return asyncio.run(_run_public_demo_cli(confirm_init=True))


if __name__ == "__main__":
    sys.exit(main())
