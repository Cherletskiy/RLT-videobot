from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class AnalyticsResponse:
    ok: bool
    message: str
    result: int | None = None
    sql: str | None = None
