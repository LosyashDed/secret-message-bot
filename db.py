"""
Модуль базы данных - обработка всех операций SQLite с aiosqlite.
"""
import aiosqlite
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional, List, Tuple
import logging

logger = logging.getLogger(__name__)


class Database:
    """Асинхронный обработчик SQLite базы данных."""
    
    def __init__(self, db_path: str):
        self.db_path = db_path
        self._connection: Optional[aiosqlite.Connection] = None
    
    async def connect(self) -> None:
        """Инициализация подключения к БД и создание таблиц."""
        # Убедиться, что директория существует
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        
        self._connection = await aiosqlite.connect(self.db_path)
        self._connection.row_factory = aiosqlite.Row
        
        await self._create_tables()
        logger.info(f"База данных подключена: {self.db_path}")
    
    async def close(self) -> None:
        """Закрытие подключения к базе данных."""
        if self._connection:
            await self._connection.close()
            self._connection = None
            logger.info("Подключение к БД закрыто")
    
    async def _create_tables(self) -> None:
        """Создание таблиц БД, если они не существуют."""
        async with self._connection.cursor() as cursor:
            # Таблица пользователей
            await cursor.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    telegram_id INTEGER UNIQUE NOT NULL,
                    joined_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    last_activity DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Таблица сообщений
            await cursor.execute("""
                CREATE TABLE IF NOT EXISTS messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    sender_id INTEGER NOT NULL,
                    recipient_id INTEGER NOT NULL,
                    text TEXT,
                    message_type TEXT DEFAULT 'text',
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (sender_id) REFERENCES users(telegram_id),
                    FOREIGN KEY (recipient_id) REFERENCES users(telegram_id)
                )
            """)
            
            # Создание индексов для лучшей производительности
            await cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_users_telegram_id 
                ON users(telegram_id)
            """)
            await cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_messages_recipient 
                ON messages(recipient_id)
            """)
            await cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_users_last_activity 
                ON users(last_activity)
            """)
            
            await self._connection.commit()
    
    async def user_exists(self, telegram_id: int) -> bool:
        """Проверка существования пользователя в БД."""
        async with self._connection.cursor() as cursor:
            await cursor.execute(
                "SELECT 1 FROM users WHERE telegram_id = ?",
                (telegram_id,)
            )
            return await cursor.fetchone() is not None
    
    async def register_user(self, telegram_id: int) -> bool:
        """
        Регистрация нового пользователя.
        Возвращает True если пользователь создан, False если уже существует.
        """
        try:
            async with self._connection.cursor() as cursor:
                await cursor.execute(
                    "INSERT INTO users (telegram_id) VALUES (?)",
                    (telegram_id,)
                )
                await self._connection.commit()
                logger.info(f"Новый пользователь зарегистрирован: {telegram_id}")
                return True
        except aiosqlite.IntegrityError:
            # Пользователь уже существует
            return False
    
    async def update_user_activity(self, telegram_id: int) -> None:
        """Обновление времени последней активности пользователя."""
        async with self._connection.cursor() as cursor:
            await cursor.execute(
                "UPDATE users SET last_activity = ? WHERE telegram_id = ?",
                (datetime.utcnow(), telegram_id)
            )
            await self._connection.commit()
    
    async def log_message(
        self,
        sender_id: int,
        recipient_id: int,
        text: Optional[str] = None,
        message_type: str = "text"
    ) -> None:
        """Логирование сообщения в базу данных."""
        async with self._connection.cursor() as cursor:
            await cursor.execute(
                """INSERT INTO messages (sender_id, recipient_id, text, message_type)
                   VALUES (?, ?, ?, ?)""",
                (sender_id, recipient_id, text, message_type)
            )
            await self._connection.commit()
    
    async def get_inactive_users(self, hours: int) -> List[int]:
        """Получение списка telegram_id пользователей, неактивных более указанного времени."""
        threshold = datetime.utcnow() - timedelta(hours=hours)
        
        async with self._connection.cursor() as cursor:
            await cursor.execute(
                """SELECT telegram_id FROM users 
                   WHERE last_activity < ?""",
                (threshold,)
            )
            rows = await cursor.fetchall()
            return [row["telegram_id"] for row in rows]
    
    async def get_all_user_ids(self) -> List[int]:
        """Получение всех telegram ID зарегистрированных пользователей."""
        async with self._connection.cursor() as cursor:
            await cursor.execute("SELECT telegram_id FROM users")
            rows = await cursor.fetchall()
            return [row["telegram_id"] for row in rows]
    
    async def get_user_stats(self) -> Tuple[int, int]:
        """Получение общего количества пользователей и сообщений."""
        async with self._connection.cursor() as cursor:
            await cursor.execute("SELECT COUNT(*) as count FROM users")
            users_count = (await cursor.fetchone())["count"]
            
            await cursor.execute("SELECT COUNT(*) as count FROM messages")
            messages_count = (await cursor.fetchone())["count"]
            
            return users_count, messages_count


# Глобальный экземпляр базы данных
db: Optional[Database] = None


async def init_db(db_path: str) -> Database:
    """Инициализация и возврат экземпляра базы данных."""
    global db
    db = Database(db_path)
    await db.connect()
    return db


async def get_db() -> Database:
    """Получение экземпляра базы данных."""
    if db is None:
        raise RuntimeError("База данных не инициализирована. Сначала вызовите init_db().")
    return db
