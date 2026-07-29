import time

from app.application.dto import AnalyticsResponse, QueryAuditEvent
from app.application.interfaces import (
    NumberQueryExecutor,
    QueryAuditWriter,
    SqlGenerator,
    SqlValidator,
)
from logging_config import setup_logger

logger = setup_logger(__name__)


class AnalyticsQueryService:
    def __init__(
        self,
        sql_generator: SqlGenerator,
        sql_validator: SqlValidator,
        query_executor: NumberQueryExecutor,
        audit_writer: QueryAuditWriter,
    ) -> None:
        self._sql_generator = sql_generator
        self._sql_validator = sql_validator
        self._query_executor = query_executor
        self._audit_writer = audit_writer

    async def _write_audit_event(self, event: QueryAuditEvent) -> None:
        try:
            await self._audit_writer.write(event)
        except Exception:
            logger.exception("failed to persist query audit event")

    async def handle_query(self, user_id: int | str, user_query: str) -> AnalyticsResponse:
        started_at = time.perf_counter()
        logger.info("request received user_id=%s query=%s", user_id, user_query)

        try:
            sql = await self._sql_generator.generate(user_query)
        except Exception:
            logger.exception("sql generation failed user_id=%s", user_id)
            elapsed_ms = int((time.perf_counter() - started_at) * 1000)
            await self._write_audit_event(
                QueryAuditEvent.build(
                    user_id=user_id,
                    user_query=user_query,
                    generated_sql=None,
                    validation_ok=False,
                    validation_reason=None,
                    result=None,
                    error_message="Failed to process the request.",
                    latency_ms=elapsed_ms,
                ),
            )
            return AnalyticsResponse(ok=False, message="Failed to process the request.")

        if not sql:
            elapsed_ms = int((time.perf_counter() - started_at) * 1000)
            await self._write_audit_event(
                QueryAuditEvent.build(
                    user_id=user_id,
                    user_query=user_query,
                    generated_sql=None,
                    validation_ok=False,
                    validation_reason=None,
                    result=None,
                    error_message="The request could not be converted into SQL.",
                    latency_ms=elapsed_ms,
                ),
            )
            return AnalyticsResponse(
                ok=False,
                message="The request could not be converted into SQL.",
            )

        logger.info("sql generated user_id=%s sql=%s", user_id, sql)

        validation = self._sql_validator.validate(sql)
        if not validation.ok:
            logger.warning("unsafe sql rejected user_id=%s sql=%s", user_id, sql)
            elapsed_ms = int((time.perf_counter() - started_at) * 1000)
            await self._write_audit_event(
                QueryAuditEvent.build(
                    user_id=user_id,
                    user_query=user_query,
                    generated_sql=sql,
                    validation_ok=False,
                    validation_reason=validation.reason,
                    result=None,
                    error_message="The generated query did not pass validation.",
                    latency_ms=elapsed_ms,
                ),
            )
            return AnalyticsResponse(
                ok=False,
                message="The generated query did not pass validation.",
                sql=sql,
                validation_reason=validation.reason,
            )

        result = await self._query_executor.execute(sql)
        elapsed = time.perf_counter() - started_at
        elapsed_ms = int(elapsed * 1000)

        if result is None:
            logger.info("request failed user_id=%s duration=%.2f", user_id, elapsed)
            await self._write_audit_event(
                QueryAuditEvent.build(
                    user_id=user_id,
                    user_query=user_query,
                    generated_sql=sql,
                    validation_ok=True,
                    validation_reason=validation.reason,
                    result=None,
                    error_message="No result was produced for the request.",
                    latency_ms=elapsed_ms,
                ),
            )
            return AnalyticsResponse(
                ok=False,
                message="No result was produced for the request.",
                sql=sql,
                validation_reason=validation.reason,
            )

        logger.info(
            "request completed user_id=%s result=%s duration=%.2f",
            user_id,
            result,
            elapsed,
        )
        await self._write_audit_event(
            QueryAuditEvent.build(
                user_id=user_id,
                user_query=user_query,
                generated_sql=sql,
                validation_ok=True,
                validation_reason=validation.reason,
                result=result,
                error_message=None,
                latency_ms=elapsed_ms,
            ),
        )
        return AnalyticsResponse(ok=True, message=str(result), result=result, sql=sql)
