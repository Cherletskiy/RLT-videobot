import asyncpg

from logging_config import setup_logger

logger = setup_logger(__name__)


class PostgresAnalyticsRepository:
    def __init__(self, pool: asyncpg.Pool) -> None:
        self._pool = pool

    async def execute(self, sql: str) -> int | None:
        try:
            async with self._pool.acquire() as conn:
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
