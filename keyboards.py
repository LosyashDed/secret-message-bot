"""
Модуль клавиатур - inline-клавиатуры для взаимодействия с ботом.
"""
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton


def get_message_sent_keyboard(target_id: int) -> InlineKeyboardMarkup:
    """Клавиатура, показываемая отправителю после отправки сообщения."""
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(
            text="📨 Отправить ещё",
            callback_data=f"send_again:{target_id}"
        )]
    ])


def get_received_message_keyboard(sender_id: int) -> InlineKeyboardMarkup:
    """Клавиатура, показываемая получателю с анонимным сообщением."""
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(
            text="↩️ Ответить",
            callback_data=f"reply:{sender_id}"
        )],
        [InlineKeyboardButton(
            text="🔍 Раскрыть автора",
            callback_data="reveal_author"
        )]
    ])


def get_fake_message_keyboard(bot_username: str) -> InlineKeyboardMarkup:
    """Клавиатура для fake retention-сообщений."""
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(
            text="↩️ Ответить",
            url=f"https://t.me/{bot_username}?start=anonymous"
        )]
    ])
