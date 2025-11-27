"""
Главная точка входа - инициализация и запуск Telegram бота.
"""
import asyncio
import logging
import sys

from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

from config import config
from db import init_db, get_db
from handlers import router
from scheduler import setup_scheduler, start_scheduler, stop_scheduler

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout),
    ]
)
logger = logging.getLogger(__name__)

# Уменьшение шума от внешних библиотек
logging.getLogger("aiosqlite").setLevel(logging.WARNING)
logging.getLogger("apscheduler").setLevel(logging.WARNING)


async def on_startup(bot: Bot) -> None:
    """Действия при запуске бота."""
    bot_info = await bot.get_me()
    logger.info(f"Бот запущен: @{bot_info.username}")
    
    # Получение статистики
    db = await get_db()
    users_count, messages_count = await db.get_user_stats()
    logger.info(f"Статистика БД: {users_count} пользователей, {messages_count} сообщений")


async def on_shutdown(bot: Bot) -> None:
    """Действия при остановке бота."""
    logger.info("Бот останавливается...")
    stop_scheduler()
    try:
        db = await get_db()
        await db.close()
    except RuntimeError:
        pass  # БД не была инициализирована


async def main() -> None:
    """Главная функция - точка входа."""
    logger.info("Инициализация бота...")
    
    # Инициализация базы данных
    await init_db(config.DATABASE_PATH)
    
    # Инициализация бота с настройками по умолчанию
    bot = Bot(
        token=config.BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML)
    )
    
    # Инициализация диспетчера с memory storage для FSM
    dp = Dispatcher(storage=MemoryStorage())
    
    # Регистрация роутеров
    dp.include_router(router)
    
    # Регистрация хуков жизненного цикла
    dp.startup.register(on_startup)
    dp.shutdown.register(on_shutdown)
    
    # Настройка и запуск планировщика
    setup_scheduler(bot)
    start_scheduler()
    
    # Запуск polling
    try:
        logger.info("Запуск polling...")
        await dp.start_polling(
            bot,
            allowed_updates=dp.resolve_used_update_types()
        )
    finally:
        await bot.session.close()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Бот остановлен пользователем")
    except Exception as e:
        logger.error(f"Критическая ошибка: {e}")
        sys.exit(1)
