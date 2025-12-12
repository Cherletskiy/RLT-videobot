import os

from dotenv import load_dotenv

from logging_config import setup_logger

logger = setup_logger(__name__)

load_dotenv()


class Settings:
    """Settings for the application. If LOCAL_APP is True en .env file,
    the bot runs on the host, and you need to connect to the database using 5433 port.
    Else the bot runs on the docker, and you need to connect to the database using 5432 port.
    """

    def __init__(self):
        self.LOCAL_APP: bool = os.getenv("LOCAL_APP", "False").lower() == "true"
        self.BOT_TOKEN: str = os.getenv("BOT_TOKEN")

        self.DB_USER: str = os.getenv("DB_USER")
        self.DB_PASSWORD: str = os.getenv("DB_PASSWORD")
        self.DB_NAME: str = os.getenv("DB_NAME")

        if self.LOCAL_APP:
            self.DB_HOST: str = "localhost"
            self.DB_PORT: str = "5433"
            logger.info("LOCAL_APP is True, running in local mode")
        else:
            self.DB_HOST: str = os.getenv("DB_HOST", "db")  # для Docker
            self.DB_PORT: str = os.getenv("DB_PORT", "5432")

        self.DSN = f"postgresql://{self.DB_USER}:{self.DB_PASSWORD}@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}"

        self.OLLAMA_HOST: str = os.getenv("OLLAMA_HOST", "http://localhost:11434")
        self.OLLAMA_MODEL: str = os.getenv("OLLAMA_MODEL", "llama3.1:8b-instruct")


settings = Settings()
