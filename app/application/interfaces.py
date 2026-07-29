from typing import Protocol

from app.application.dto import ValidationResult


class SqlGenerator(Protocol):
    async def generate(self, user_query: str) -> str: ...


class SqlValidator(Protocol):
    def validate(self, sql: str) -> ValidationResult: ...


class NumberQueryExecutor(Protocol):
    async def execute(self, sql: str) -> int | None: ...
