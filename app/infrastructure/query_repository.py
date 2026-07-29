import asyncpg

from app.application.dto import QueryAuditEvent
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


class PostgresQueryAuditRepository:
    def __init__(self, pool: asyncpg.Pool) -> None:
        self._pool = pool

    async def write(self, event: QueryAuditEvent) -> None:
        async with self._pool.acquire() as conn:
            await conn.execute(
                """
                INSERT INTO query_audit_log (
                    user_id,
                    user_query,
                    generated_sql,
                    validation_ok,
                    validation_reason,
                    result,
                    error_message,
                    latency_ms,
                    created_at
                ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9)
                """,
                event.user_id,
                event.user_query,
                event.generated_sql,
                event.validation_ok,
                event.validation_reason,
                event.result,
                event.error_message,
                event.latency_ms,
                event.created_at,
            )
