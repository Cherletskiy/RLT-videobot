from collections.abc import Awaitable, Callable
from typing import Any

from aiogram import BaseMiddleware
from aiogram.types import TelegramObject

from app.application.diagnostics import DiagnosticsService
from app.application.services import AnalyticsQueryService


class QueryServiceMiddleware(BaseMiddleware):
    def __init__(
        self,
        query_service: AnalyticsQueryService,
        diagnostics_service: DiagnosticsService,
    ) -> None:
        self._query_service = query_service
        self._diagnostics_service = diagnostics_service

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        data["query_service"] = self._query_service
        data["diagnostics_service"] = self._diagnostics_service
        return await handler(event, data)
