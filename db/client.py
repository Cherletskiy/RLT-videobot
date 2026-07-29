import asyncpg

from config import get_settings
from logging_config import setup_logger

logger = setup_logger(__name__)


async def create_pool() -> asyncpg.Pool:
    settings = get_settings()
    logger.info("creating runtime database pool")
    return await asyncpg.create_pool(
        dsn=settings.runtime_dsn,
        min_size=2,
        max_size=10,
        command_timeout=10,
    )


async def execute_query_get_number(pool: asyncpg.Pool, sql: str) -> int | None:
    try:
        async with pool.acquire() as conn:
            result = await conn.fetchrow(sql)
    except Exception:
        logger.exception("query execution failed: %s", sql)
        return None

    if result is None or result[0] is None:
        logger.warning("query returned empty result: %s", sql)
        return None

    try:
        return int(result[0])
    except (TypeError, ValueError):
        logger.exception("query result is not numeric: %s", sql)
        return None


async def get_connection() -> asyncpg.Connection:
    settings = get_settings()
    logger.info("creating admin database connection")
    return await asyncpg.connect(settings.admin_dsn)
