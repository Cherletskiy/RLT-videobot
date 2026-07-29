import asyncio

from config import get_settings
from load_data import load_data
from logging_config import setup_logger
from migrations.migrate import apply_migrations

logger = setup_logger(__name__)


async def main() -> None:
    settings = get_settings()
    logger.info("starting bootstrap flow")
    await apply_migrations()
    await load_data(settings.bootstrap_data_file)
    logger.info("bootstrap flow completed")


if __name__ == "__main__":
    asyncio.run(main())
