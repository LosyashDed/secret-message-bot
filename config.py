"""
Модуль конфигурации - загрузка настроек из переменных окружения.
"""
import os
from dataclasses import dataclass
from dotenv import load_dotenv

load_dotenv()


@dataclass
class Config:
    """Конфигурация бота."""
    BOT_TOKEN: str
    BOT_USERNAME: str
    DATABASE_PATH: str
    
    # Настройки планировщика
    RETENTION_CHECK_HOURS: int = 24
    INACTIVE_THRESHOLD_HOURS: int = 48
    
    @classmethod
    def from_env(cls) -> "Config":
        """Загрузка конфигурации из переменных окружения."""
        bot_token = os.getenv("BOT_TOKEN")
        if not bot_token:
            raise ValueError("Переменная окружения BOT_TOKEN обязательна")
        
        bot_username = os.getenv("BOT_USERNAME")
        if not bot_username:
            raise ValueError("Переменная окружения BOT_USERNAME обязательна")
        
        return cls(
            BOT_TOKEN=bot_token,
            BOT_USERNAME=bot_username,
            DATABASE_PATH=os.getenv("DATABASE_PATH", "data/bot.db"),
            RETENTION_CHECK_HOURS=int(os.getenv("RETENTION_CHECK_HOURS", "24")),
            INACTIVE_THRESHOLD_HOURS=int(os.getenv("INACTIVE_THRESHOLD_HOURS", "48")),
        )


config = Config.from_env()
