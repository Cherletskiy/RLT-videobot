import time

from app.application.dto import AnalyticsResponse
from app.application.interfaces import NumberQueryExecutor, SqlGenerator, SqlValidator
from logging_config import setup_logger

logger = setup_logger(__name__)


class AnalyticsQueryService:
    def __init__(
        self,
        sql_generator: SqlGenerator,
        sql_validator: SqlValidator,
        query_executor: NumberQueryExecutor,
    ) -> None:
        self._sql_generator = sql_generator
        self._sql_validator = sql_validator
        self._query_executor = query_executor

    async def handle_query(self, user_id: int | str, user_query: str) -> AnalyticsResponse:
        started_at = time.perf_counter()
        logger.info("request received user_id=%s query=%s", user_id, user_query)

        try:
            sql = await self._sql_generator.generate(user_query)
        except Exception:
            logger.exception("sql generation failed user_id=%s", user_id)
            return AnalyticsResponse(ok=False, message="Failed to process the request.")

        if not sql:
            return AnalyticsResponse(
                ok=False,
                message="The request could not be converted into SQL.",
            )

        logger.info("sql generated user_id=%s sql=%s", user_id, sql)

        validation = self._sql_validator.validate(sql)
        if not validation.ok:
            logger.warning("unsafe sql rejected user_id=%s sql=%s", user_id, sql)
            return AnalyticsResponse(
                ok=False,
                message="The generated query did not pass validation.",
                sql=sql,
                validation_reason=validation.reason,
            )

        result = await self._query_executor.execute(sql)
        elapsed = time.perf_counter() - started_at

        if result is None:
            logger.info("request failed user_id=%s duration=%.2f", user_id, elapsed)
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
        return AnalyticsResponse(ok=True, message=str(result), result=result, sql=sql)
