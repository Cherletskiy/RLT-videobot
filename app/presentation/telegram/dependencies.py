from collections.abc import Awaitable, Callable
from typing import Any

from aiogram import BaseMiddleware
from aiogram.types import TelegramObject

from app.application.services import AnalyticsQueryService


class QueryServiceMiddleware(BaseMiddleware):
    def __init__(self, service: AnalyticsQueryService) -> None:
        self._service = service

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        data["query_service"] = self._service
        return await handler(event, data)
