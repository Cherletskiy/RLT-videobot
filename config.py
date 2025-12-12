import os
from dotenv import load_dotenv
from logging_config import setup_logger


logger = setup_logger(__name__)

load_dotenv()


class Settings:
    """Settings for the application. If LOCAL_APP is True en .env file,
    the bot runs on the host, and you need to connect to the database using 5433 port.
    Else the bot runs on the docker, and you need to connect to the database using 5432 port."""

    LOCAL_APP: bool = os.getenv("LOCAL_APP", False)

    BOT_TOKEN: str = os.getenv("BOT_TOKEN")

    DB_USER: str = os.getenv("DB_USER")
    DB_PASSWORD: str = os.getenv("DB_PASSWORD")
    DB_HOST: str = os.getenv("DB_HOST")
    DB_PORT: str = os.getenv("DB_PORT")
    DB_NAME: str = os.getenv("DB_NAME")

    if LOCAL_APP:
        logger.info("LOCAL_APP is True, running in local mode")
        # DB for local use
        DB_HOST: str = "localhost"
        DB_PORT: str = "5433"

    DSN = (
        f"postgresql://{DB_USER}:{DB_PASSWORD}"
        f"@{DB_HOST}:{DB_PORT}/{DB_NAME}"
    )

    OLLAMA_HOST: str = os.getenv("OLLAMA_HOST", "http://localhost:11434")
    OLLAMA_MODEL: str = "llama3.1:8b"


settings = Settings()