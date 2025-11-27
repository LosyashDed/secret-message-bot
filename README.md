# 🕵️ Бот Анонимных Сообщений

Production-ready Telegram бот для анонимных сообщений на Python 3.11 с использованием aiogram 3.x, aiosqlite и APScheduler.

## ✨ Возможности

- **Анонимные сообщения**: Пользователи делятся ссылкой, другие отправляют анонимные сообщения
- **Мультиформат**: Текст, фото, голосовые сообщения, кружочки, стикеры
- **Система ответов**: Получатели могут анонимно отвечать отправителям
- **Retention-система**: Автоматические fake-сообщения для возвращения неактивных пользователей
- **FSM управление состояниями**: Чистое переключение контекста между диалогами
- **Docker Ready**: Полная контейнеризация с docker-compose
- **Кнопка "Моя ссылка"**: Постоянная клавиатура для быстрого получения персональной ссылки

## 🚀 Быстрый старт

### Требования

- Docker и Docker Compose
- Токен Telegram бота (от [@BotFather](https://t.me/BotFather))

### Установка

1. **Клонируйте и настройте**:
   ```bash
   cd secret-message-bot
   cp env.example .env
   ```

2. **Отредактируйте файл `.env`**:
   ```env
   BOT_TOKEN=ваш_токен_бота
   BOT_USERNAME=имя_вашего_бота
   ```

3. **Запустите через Docker**:
   ```bash
   docker-compose up -d --build
   ```

4. **Просмотр логов**:
   ```bash
   docker-compose logs -f bot
   ```

### Ручной запуск (без Docker)

```bash
# Создайте виртуальное окружение
python -m venv venv
source venv/bin/activate  # На Windows: venv\Scripts\activate

# Установите зависимости
pip install -r requirements.txt

# Создайте .env файл
cp env.example .env
# Отредактируйте .env с вашими значениями

# Запуск
python main.py
```

## 📁 Структура проекта

```
secret-message-bot/
├── main.py           # Точка входа, инициализация бота
├── config.py         # Конфигурация из переменных окружения
├── db.py             # Операции с БД (aiosqlite)
├── handlers.py       # Обработчики сообщений и callback'ов
├── states.py         # Определение FSM состояний
├── keyboards.py      # Генераторы inline-клавиатур
├── scheduler.py      # Задачи APScheduler
├── requirements.txt  # Зависимости Python
├── Dockerfile        # Сборка контейнера
├── docker-compose.yml
└── env.example       # Шаблон переменных окружения
```

## 🔄 Логика работы бота

### Для получателей (владельцев ссылки)
1. Пользователь запускает бота → Получает персональную анонимную ссылку
2. Размещает ссылку в Instagram/Telegram сторис
3. Получает анонимные сообщения с кнопкой "Ответить"

### Для отправителей
1. Открывает чью-то ссылку → Бот просит написать сообщение
2. Отправляет текст/фото/голосовое → Сообщение доставляется анонимно
3. Получает кнопку "Отправить ещё" + свою ссылку (если новый пользователь)

## ⚙️ Конфигурация

| Переменная | Описание | По умолчанию |
|------------|----------|--------------|
| `BOT_TOKEN` | Токен Telegram бота | Обязательно |
| `BOT_USERNAME` | Имя бота (без @) | Обязательно |
| `DATABASE_PATH` | Путь к SQLite базе данных | `data/bot.db` |
| `RETENTION_CHECK_HOURS` | Интервал проверки fake-сообщений (часы) | `24` |
| `INACTIVE_THRESHOLD_HOURS` | Часов неактивности для fake-сообщений | `48` |

## 🗄️ Схема базы данных

### Таблица users (пользователи)
| Колонка | Тип | Описание |
|---------|-----|----------|
| id | INTEGER | Первичный ключ |
| telegram_id | INTEGER | Telegram ID пользователя (уникальный) |
| joined_at | DATETIME | Время регистрации |
| last_activity | DATETIME | Время последней активности |

### Таблица messages (сообщения)
| Колонка | Тип | Описание |
|---------|-----|----------|
| id | INTEGER | Первичный ключ |
| sender_id | INTEGER | telegram_id отправителя |
| recipient_id | INTEGER | telegram_id получателя |
| text | TEXT | Содержимое сообщения |
| message_type | TEXT | Тип: text/photo/voice и т.д. |
| created_at | DATETIME | Время отправки |

## 🐳 Docker команды

```bash
# Запуск бота
docker-compose up -d

# Просмотр логов
docker-compose logs -f bot

# Остановка бота
docker-compose down

# Пересборка после изменений кода
docker-compose up -d --build

# Доступ к базе данных (во время работы)
docker-compose exec bot python -c "import sqlite3; c=sqlite3.connect('/app/data/bot.db'); print(c.execute('SELECT COUNT(*) FROM users').fetchone()[0], 'пользователей')"
```

## 📝 Лицензия

MIT License
