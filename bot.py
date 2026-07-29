import asyncio
import re
import time
from collections.abc import Awaitable, Callable
from typing import Any

import asyncpg
from aiogram import BaseMiddleware, Bot, Dispatcher, Router
from aiogram.filters import Command
from aiogram.types import Message, TelegramObject

from config import get_settings
from db.client import create_pool, execute_query_get_number
from logging_config import setup_logger
from ollama_local.client import generate_sql

logger = setup_logger(__name__)

router = Router()


class DbPoolMiddleware(BaseMiddleware):
    def __init__(self, pool: asyncpg.Pool) -> None:
        self.pool = pool

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        data["pool"] = self.pool
        return await handler(event, data)


def is_safe_sql(sql: str) -> bool:
    sql_upper = sql.strip().upper()
    if not sql_upper.startswith("SELECT"):
        return False

    dangerous_keywords = (
        "INSERT",
        "UPDATE",
        "DELETE",
        "DROP",
        "ALTER",
        "CREATE",
        "EXEC",
        "TRUNCATE",
    )
    if any(re.search(rf"\b{keyword}\b", sql_upper) for keyword in dangerous_keywords):
        return False

    found_tables = re.findall(r"\b(videos|video_snapshots)\b", sql.lower())
    return bool(found_tables)


@router.message(Command("start"))
async def start_handler(message: Message) -> None:
    await message.answer(
        "Send a Russian analytics question about video performance. The bot returns one number.",
    )


@router.message()
async def message_handler(message: Message, pool: asyncpg.Pool) -> None:
    if message.text is None:
        await message.answer("Send a text query.")
        return

    query = message.text.strip()
    if not query:
        await message.answer("Send a non-empty query.")
        return

    user_id = message.from_user.id if message.from_user else "unknown"
    started_at = time.perf_counter()
    logger.info("request received user_id=%s query=%s", user_id, query)

    try:
        sql = await generate_sql(query)
    except Exception:
        logger.exception("sql generation failed user_id=%s", user_id)
        await message.answer("Failed to process the request.")
        return

    if not sql:
        await message.answer("The request could not be converted into SQL.")
        return

    logger.info("sql generated user_id=%s sql=%s", user_id, sql)

    if not is_safe_sql(sql):
        logger.warning("unsafe sql rejected user_id=%s sql=%s", user_id, sql)
        await message.answer("The generated query did not pass validation.")
        return

    result = await execute_query_get_number(pool, sql)
    elapsed = time.perf_counter() - started_at

    if result is None:
        logger.info("request failed user_id=%s duration=%.2f", user_id, elapsed)
        await message.answer("No result was produced for the request.")
        return

    logger.info(
        "request completed user_id=%s result=%s duration=%.2f",
        user_id,
        result,
        elapsed,
    )
    await message.answer(str(result))


async def main() -> None:
    settings = get_settings()
    pool = await create_pool()
    bot = Bot(token=settings.bot_token)
    dispatcher = Dispatcher()
    dispatcher.update.middleware(DbPoolMiddleware(pool))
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
