import asyncio

from aiogram import Bot, Dispatcher
from aiogram.client.session.aiohttp import AiohttpSession

from app.application.diagnostics import DiagnosticsService
from app.application.services import AnalyticsQueryService
from app.infrastructure.diagnostics import DatabaseProbe, OllamaProbe
from app.infrastructure.query_repository import (
    PostgresAnalyticsRepository,
    PostgresQueryAuditRepository,
)
from app.infrastructure.sql_generator import build_sql_generator
from app.infrastructure.sql_validator import ReadOnlySqlValidator
from app.presentation.telegram.dependencies import QueryServiceMiddleware
from app.presentation.telegram.router import router
from config import get_settings
from db.client import create_pool
from logging_config import setup_logger

logger = setup_logger(__name__)


async def main() -> None:
    settings = get_settings()
    pool = await create_pool()
    session = (
        AiohttpSession(proxy=settings.telegram_proxy_url)
        if settings.telegram_proxy_url
        else AiohttpSession()
    )
    bot = Bot(token=settings.bot_token, session=session)
    dispatcher = Dispatcher()

    query_service = AnalyticsQueryService(
        sql_generator=build_sql_generator(),
        sql_validator=ReadOnlySqlValidator(),
        query_executor=PostgresAnalyticsRepository(pool),
        audit_writer=PostgresQueryAuditRepository(pool),
    )
    diagnostics_service = DiagnosticsService(
        probes=(
            DatabaseProbe(pool),
            OllamaProbe(settings.ollama_host),
        ),
    )

    dispatcher.update.middleware(QueryServiceMiddleware(query_service, diagnostics_service))
    dispatcher.include_router(router)

    try:
        await dispatcher.start_polling(bot)
    finally:
        await bot.session.close()
        await pool.close()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logger.info("bot stopped")
