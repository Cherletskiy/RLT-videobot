from dataclasses import dataclass
from datetime import UTC, datetime


@dataclass(frozen=True, slots=True)
class ValidationResult:
    ok: bool
    reason: str | None = None


@dataclass(frozen=True, slots=True)
class AnalyticsResponse:
    ok: bool
    message: str
    result: int | None = None
    sql: str | None = None
    validation_reason: str | None = None


@dataclass(frozen=True, slots=True)
class QueryAuditEvent:
    user_id: str
    user_query: str
    generated_sql: str | None
    validation_ok: bool
    validation_reason: str | None
    result: int | None
    error_message: str | None
    latency_ms: int
    created_at: datetime

    @classmethod
    def build(
        cls,
        user_id: int | str,
        user_query: str,
        generated_sql: str | None,
        validation_ok: bool,
        validation_reason: str | None,
        result: int | None,
        error_message: str | None,
        latency_ms: int,
    ) -> "QueryAuditEvent":
        return cls(
            user_id=str(user_id),
            user_query=user_query,
            generated_sql=generated_sql,
            validation_ok=validation_ok,
            validation_reason=validation_reason,
            result=result,
            error_message=error_message,
            latency_ms=latency_ms,
            created_at=datetime.now(UTC),
        )
