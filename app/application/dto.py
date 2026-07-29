from dataclasses import dataclass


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
