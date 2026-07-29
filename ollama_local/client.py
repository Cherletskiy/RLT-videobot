from collections.abc import Callable
from typing import Any

from app.infrastructure.sql_generator import (
    OllamaSqlGenerator,
    build_sql_generator,
    normalize_sql,
)


def _generate_sql_sync(
    user_query: str,
    generate: Callable[..., dict[str, Any]] | None = None,
) -> str:
    generator = build_sql_generator()
    return generator._generate_sync(user_query, generate=generate)


async def generate_sql(user_query: str) -> str:
    generator = build_sql_generator()
    return await generator.generate(user_query)


__all__ = [
    "OllamaSqlGenerator",
    "_generate_sql_sync",
    "generate_sql",
    "normalize_sql",
]
