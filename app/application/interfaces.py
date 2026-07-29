from typing import Protocol


class SqlGenerator(Protocol):
    async def generate(self, user_query: str) -> str: ...


class SqlValidator(Protocol):
    def validate(self, sql: str) -> bool: ...


class NumberQueryExecutor(Protocol):
    async def execute(self, sql: str) -> int | None: ...
