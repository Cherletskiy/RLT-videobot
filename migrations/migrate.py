import os
import asyncio
from db.client import get_connection
from logging_config import setup_logger

logger = setup_logger(__name__)


async def apply_migrations(migrations_dir: str = "migrations") -> None:
    """
    Применяет SQL-миграции из указанной директории.
    Файлы применяются в алфавитном порядке (например, 001_*.sql, 002_*.sql).
    """
    logger.info(f"Применение миграций из директории: {migrations_dir}")

    if not os.path.exists(migrations_dir):
        logger.warning(f"Директория миграций не найдена: {migrations_dir}")
        return

    migration_files = sorted([
        f for f in os.listdir(migrations_dir)
        if f.endswith('.sql')
    ])

    if not migration_files:
        logger.warning("Нет SQL-миграций для применения")
        return

    conn = await get_connection()
    try:
        for filename in migration_files:
            filepath = os.path.join(migrations_dir, filename)
            logger.info(f"Применение миграции: {filename}")
            with open(filepath, "r", encoding="utf-8") as f:
                sql = f.read()
            await conn.execute(sql)
        logger.info("Все миграции успешно применены")
    finally:
        await conn.close()


if __name__ == "__main__":
    asyncio.run(apply_migrations())