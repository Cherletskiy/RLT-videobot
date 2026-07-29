import asyncio
from pathlib import Path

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


async def apply_migrations(migrations_dir: str = "migrations") -> None:
    files = get_migration_files(migrations_dir)
    if not files:
        return

    conn = await get_connection()
    try:
        for path in files:
            logger.info("applying migration: %s", path.name)
            await conn.execute(path.read_text(encoding="utf-8"))
    finally:
        await conn.close()


if __name__ == "__main__":
    asyncio.run(apply_migrations())
