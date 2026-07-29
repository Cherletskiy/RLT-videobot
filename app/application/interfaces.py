from typing import TYPE_CHECKING, Protocol

from app.application.dto import QueryAuditEvent, ValidationResult

if TYPE_CHECKING:
    from app.application.diagnostics import ProbeStatus


class SqlGenerator(Protocol):
    async def generate(self, user_query: str) -> str: ...


class SqlValidator(Protocol):
    def validate(self, sql: str) -> ValidationResult: ...


class NumberQueryExecutor(Protocol):
    async def execute(self, sql: str) -> int | None: ...


class QueryAuditWriter(Protocol):
    async def write(self, event: QueryAuditEvent) -> None: ...


class ServiceProbe(Protocol):
    async def check(self) -> "ProbeStatus": ...
