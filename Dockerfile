# Production Dockerfile для бота анонимных сообщений
FROM python:3.11-slim

# Установка переменных окружения
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# Создание non-root пользователя для безопасности
RUN groupadd --gid 1000 botuser && \
    useradd --uid 1000 --gid 1000 --shell /bin/bash --create-home botuser

# Установка рабочей директории
WORKDIR /app

# Установка зависимостей (для лучшего кэширования)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Копирование кода приложения
COPY --chown=botuser:botuser . .

# Создание директории для SQLite базы данных
RUN mkdir -p /app/data && chown -R botuser:botuser /app/data

# Переключение на non-root пользователя
USER botuser

# Health check - проверка, что Python может импортировать основные модули
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD python -c "import main; import handlers; import db" || exit 1

# Запуск бота
CMD ["python", "main.py"]
