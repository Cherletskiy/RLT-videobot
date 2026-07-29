import asyncio
from pathlib import Path

import asyncpg

from config import get_settings
from db.client import get_connection
from logging_config import setup_logger

logger = setup_logger(__name__)


def get_migration_files(migrations_dir: str) -> list[Path]:
    directory = Path(migrations_dir)
    if not directory.exists():
        logger.warning("migration directory not found: %s", directory)
        return []

    files = sorted(path for path in directory.iterdir() if path.suffix == ".sql")
    if not files:
        logger.warning("no sql migrations found")

    return files


def quote_identifier(value: str) -> str:
    return '"' + value.replace('"', '""') + '"'


async def ensure_runtime_read_only_role(conn: asyncpg.Connection) -> None:
    settings = get_settings()
    quoted_role = quote_identifier(settings.app_db_user)
    quoted_db = quote_identifier(settings.db_name)

    await conn.execute(
        f"""
        DO $$
        BEGIN
            IF NOT EXISTS (
                SELECT 1
                FROM pg_catalog.pg_roles
                WHERE rolname = {settings.app_db_user!r}
            ) THEN
                EXECUTE format(
                    'CREATE ROLE %I LOGIN PASSWORD %L',
                    {settings.app_db_user!r},
                    {settings.app_db_password!r}
                );
            ELSE
                EXECUTE format(
                    'ALTER ROLE %I WITH LOGIN PASSWORD %L',
                    {settings.app_db_user!r},
                    {settings.app_db_password!r}
                );
            END IF;
        END
        $$;
        """
    )

    await conn.execute(f"REVOKE ALL ON DATABASE {quoted_db} FROM {quoted_role}")
    await conn.execute(f"GRANT CONNECT ON DATABASE {quoted_db} TO {quoted_role}")
    await conn.execute(f"REVOKE ALL ON SCHEMA public FROM {quoted_role}")
    await conn.execute(f"GRANT USAGE ON SCHEMA public TO {quoted_role}")
    await conn.execute(f"GRANT SELECT ON TABLE videos TO {quoted_role}")
    await conn.execute(f"GRANT SELECT ON TABLE video_snapshots TO {quoted_role}")
    await conn.execute(f"GRANT INSERT ON TABLE query_audit_log TO {quoted_role}")
    await conn.execute(f"GRANT USAGE, SELECT ON SEQUENCE query_audit_log_id_seq TO {quoted_role}")
    await conn.execute(
        f"ALTER DEFAULT PRIVILEGES FOR ROLE CURRENT_USER IN SCHEMA public REVOKE ALL ON TABLES FROM {quoted_role}"
    )
    await conn.execute(
        f"ALTER DEFAULT PRIVILEGES FOR ROLE CURRENT_USER IN SCHEMA public GRANT SELECT ON TABLES TO {quoted_role}"
    )
    await conn.execute(
        f"ALTER DEFAULT PRIVILEGES FOR ROLE CURRENT_USER IN SCHEMA public REVOKE ALL ON SEQUENCES FROM {quoted_role}"
    )
    await conn.execute(
        f"ALTER DEFAULT PRIVILEGES FOR ROLE CURRENT_USER IN SCHEMA public GRANT USAGE, SELECT ON SEQUENCES TO {quoted_role}"
    )


async def apply_migrations(migrations_dir: str = "migrations") -> None:
    files = get_migration_files(migrations_dir)
    if not files:
        return

    conn = await get_connection()
    try:
        for path in files:
            logger.info("applying migration: %s", path.name)
            await conn.execute(path.read_text(encoding="utf-8"))
        await ensure_runtime_read_only_role(conn)
        logger.info("runtime read-only role is configured")
    finally:
        await conn.close()


if __name__ == "__main__":
    asyncio.run(apply_migrations())
