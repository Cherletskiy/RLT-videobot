import asyncio
import re
import time

from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from aiogram.types import Message

from config import settings
from db.client import create_pool, execute_query_get_number
from logging_config import setup_logger
from ollama_local.client import generate_sql

logger = setup_logger(__name__)

bot = Bot(token=settings.BOT_TOKEN)
dp = Dispatcher()


class DbPoolMiddleware:
    def __init__(self, pool):
        self.pool = pool

    async def __call__(self, handler, event: types.Message, data):
        data["pool"] = self.pool
        return await handler(event, data)


def is_safe_sql(sql: str) -> bool:
    sql_upper = sql.strip().upper()
    if not sql_upper.startswith("SELECT"):
        return False

    dangerous_keywords = [
        "INSERT",
        "UPDATE",
        "DELETE",
        "DROP",
        "ALTER",
        "CREATE",
        "EXEC",
        "TRUNCATE",
    ]
    for kw in dangerous_keywords:
        if re.search(rf"\b{kw}\b", sql_upper):
            return False

    allowed_tables = {"videos", "video_snapshots"}
    found_tables = re.findall(r"\b(videos|video_snapshots)\b", sql.lower())
    if not found_tables or not set(found_tables).issubset(allowed_tables):
        return False

    return True


@dp.message(Command("start"))
async def start_handler(message: Message):
    await message.answer(
        "Привет! Задавай вопросы на русском о статистике видео — я верну одно число.\n\n"
        "Например:\n"
        "• Сколько всего просмотров?\n"
        "• Насколько выросли лайки 28 ноября 2025?\n"
        "• Сколько видео опубликовано 27 ноября?"
    )


@dp.message()
async def message_handler(message: Message, pool):
    user_id = message.from_user.id
    user_query = message.text.strip()
    if not user_query:
        await message.answer("Пожалуйста, введите запрос.")
        return

    handler_start = time.time()
    logger.info(f"Получен запрос от пользователя id={user_id}: {user_query}")

    # Генерация SQL
    sql_gen_start = time.time()
    try:
        sql = await generate_sql(user_query)
    except Exception as e:
        logger.error(f"Ошибка генерации SQL для пользователя id={user_id}: {e}")
        await message.answer("Произошла ошибка при обработке запроса.")
        return
    sql_gen_time = time.time() - sql_gen_start

    if not sql:
        await message.answer("Не удалось сгенерировать SQL-запрос.")
        return

    sql = sql.strip().rstrip(";")
    logger.info(
        f"Сгенерированный SQL для пользователя id={user_id}: {sql} | Время генерации: {sql_gen_time:.2f}с"
    )

    if not is_safe_sql(sql):
        logger.warning(f"Отклонён небезопасный SQL от пользователя id={user_id}: {sql}")
        await message.answer("Запрос содержит недопустимые операции.")
        return

    # Выполнение SQL
    number = await execute_query_get_number(pool, sql)
    handler_total_time = time.time() - handler_start

    if number is None:
        await message.answer(
            "Не удалось получить результат. Возможно, запрос некорректен."
        )
        logger.info(
            f"Отправлен ответ пользователю id={user_id}: ошибка | Общее время выполнения: {handler_total_time:.2f}с"
        )
    else:
        await message.answer(str(number))
        logger.info(
            f"Отправлен ответ пользователю id={user_id}: {number} | Общее время выполнения: {handler_total_time:.2f}с"
        )


async def main():
    logger.info("Запуск бота...")
    pool = await create_pool()
    dp.update.middleware(DbPoolMiddleware(pool))
    await dp.start_polling(bot)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logger.info("Бот остановлен.")
