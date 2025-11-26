"""
Модуль планировщика - задачи APScheduler для retention и fake-сообщений.
"""
import logging
import random
from datetime import datetime
from typing import List
from aiogram import Bot
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger

from db import get_db
from keyboards import get_fake_message_keyboard
from config import config

logger = logging.getLogger(__name__)

# Провокационные fake-сообщения для retention
FAKE_MESSAGES: List[str] = [
    "Давно хотел(а) тебе сказать... ты мне очень нравишься 💕",
    "Ты такой(ая) классный(ая), хотел(а) бы познакомиться поближе 😊",
    "Привет! Видел(а) тебя сегодня, ты был(а) просто огонь 🔥",
    "Мне кажется, ты даже не представляешь, как ты хорош(а)...",
    "Кое-кто по тебе скучает... 🥺",
    "У тебя такая красивая улыбка ✨",
    "Хочу признаться кое в чём... ты мне давно нравишься",
    "Ты заметил(а), как на тебя смотрят? 👀",
    "Кто-то думает о тебе прямо сейчас... 💭",
    "Ты даже не догадываешься, кто в тебя влюблён(а) 💗",
]

scheduler: AsyncIOScheduler = None


def get_random_fake_message() -> str:
    """Получение случайного провокационного сообщения."""
    return random.choice(FAKE_MESSAGES)


async def send_retention_messages(bot: Bot) -> None:
    """
    Отправка fake-сообщений неактивным пользователям.
    Эта задача запускается периодически для удержания пользователей.
    """
    logger.info("Запуск задачи retention-сообщений...")
    
    try:
        db = await get_db()
        inactive_users = await db.get_inactive_users(config.INACTIVE_THRESHOLD_HOURS)
        
        if not inactive_users:
            logger.info("Неактивных пользователей не найдено")
            return
        
        logger.info(f"Найдено {len(inactive_users)} неактивных пользователей")
        
        sent_count = 0
        failed_count = 0
        
        for user_id in inactive_users:
            try:
                fake_message = get_random_fake_message()
                
                # Отправка сообщения, которое выглядит как настоящее анонимное
                await bot.send_message(
                    user_id,
                    f"💌 Вам пришло анонимное сообщение:\n\n"
                    f"📝 {fake_message}",
                    reply_markup=get_fake_message_keyboard(config.BOT_USERNAME)
                )
                
                # Обновление активности, чтобы не спамить
                await db.update_user_activity(user_id)
                
                sent_count += 1
                logger.debug(f"Retention-сообщение отправлено пользователю {user_id}")
                
            except Exception as e:
                failed_count += 1
                logger.warning(f"Не удалось отправить retention-сообщение пользователю {user_id}: {e}")
        
        logger.info(
            f"Задача retention завершена: {sent_count} отправлено, {failed_count} неудачно"
        )
        
    except Exception as e:
        logger.error(f"Ошибка задачи retention: {e}")


def setup_scheduler(bot: Bot) -> AsyncIOScheduler:
    """Инициализация и настройка планировщика."""
    global scheduler
    
    scheduler = AsyncIOScheduler(timezone="UTC")
    
    # Добавление задачи retention - запускается каждые RETENTION_CHECK_HOURS
    scheduler.add_job(
        send_retention_messages,
        trigger=IntervalTrigger(hours=config.RETENTION_CHECK_HOURS),
        args=[bot],
        id="retention_messages",
        name="Отправка retention-сообщений неактивным пользователям",
        replace_existing=True,
        max_instances=1,
    )
    
    logger.info(
        f"Планировщик настроен: проверка retention каждые {config.RETENTION_CHECK_HOURS}ч, "
        f"таргетинг на пользователей неактивных {config.INACTIVE_THRESHOLD_HOURS}ч+"
    )
    
    return scheduler


def start_scheduler() -> None:
    """Запуск планировщика."""
    if scheduler and not scheduler.running:
        scheduler.start()
        logger.info("Планировщик запущен")


def stop_scheduler() -> None:
    """Корректная остановка планировщика."""
    if scheduler and scheduler.running:
        scheduler.shutdown(wait=False)
        logger.info("Планировщик остановлен")
