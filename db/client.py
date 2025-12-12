import asyncpg
from config import settings
from logging_config import setup_logger

logger = setup_logger(__name__)

async def get_connection():
    logger.info("Connecting to database...")
    return await asyncpg.connect(settings.DSN)

async def close_connection(conn):
    logger.info("Closing database connection...")
    await conn.close()