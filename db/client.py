import asyncpg
from config import settings
from logging_config import setup_logger

logger = setup_logger(__name__)


async def create_pool():
    logger.info("Создание пула подключений к БД...")
    try:
        pool = await asyncpg.create_pool(
            dsn=settings.DSN,
            min_size=2,
            max_size=10,
            command_timeout=10,
        )
        logger.info("Пул подключений успешно создан.")
        return pool
    except Exception as e:
        logger.error(f"Ошибка создания пула: {e}")
        raise


async def execute_query_get_number(pool: asyncpg.Pool, sql: str) -> int | None:
    """
    Выполняет SQL-запрос и возвращает одно число.
    Ожидается, что запрос возвращает одну строку с одним значением.
    """
    try:
        async with pool.acquire() as conn:
            result = await conn.fetchrow(sql)
            if result is None:
                logger.warning(f"Запрос вернул пустой результат. SQL: {sql}")
                return None
            value = result[0]
            if value is None:
                return 0  # или None — зависит от логики
            return int(value)
    except ValueError as e:
        logger.error(f"Ошибка преобразования результата в число: {e}. SQL: {sql}")
        return None
    except Exception as e:
        logger.error(f"Ошибка выполнения SQL: {e}. SQL: {sql}")
        return None


async def get_connection():
    """
    Создаёт одиночное подключение к БД (без пула).
    Используется для скриптов вроде load_data.py.
    """
    logger.info("Создание одиночного подключения к БД...")
    return await asyncpg.connect(settings.DSN)