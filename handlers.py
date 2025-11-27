"""
Модуль обработчиков - все обработчики сообщений и callback'ов бота.
"""
import logging
from aiogram import Router, F, Bot
from aiogram.types import Message, CallbackQuery
from aiogram.filters import Command, CommandStart, CommandObject
from aiogram.fsm.context import FSMContext

from states import Form
from keyboards import (
    get_message_sent_keyboard,
    get_received_message_keyboard,
    get_main_keyboard,
    MY_LINK_BUTTON_TEXT
)
from db import get_db
from config import config

logger = logging.getLogger(__name__)

router = Router()


# ============== Обработчики команд ==============

@router.message(CommandStart(deep_link=True))
async def cmd_start_deep_link(
    message: Message,
    command: CommandObject,
    state: FSMContext,
    bot: Bot
) -> None:
    """Обработка /start с deep link параметром (target_id)."""
    # Всегда сначала очищаем предыдущее состояние - приоритет последнему действию
    await state.clear()
    
    target_id_str = command.args
    db = await get_db()
    
    # Регистрация отправителя, если не существует (будет использовано позже после отправки)
    sender_id = message.from_user.id
    await db.register_user(sender_id)
    await db.update_user_activity(sender_id)
    
    # Валидация target_id
    try:
        target_id = int(target_id_str)
    except (ValueError, TypeError):
        await message.answer("❌ Неверная ссылка.", reply_markup=get_main_keyboard())
        return
    
    # Проверка существования целевого пользователя
    if not await db.user_exists(target_id):
        await message.answer("❌ Пользователь не найден.", reply_markup=get_main_keyboard())
        return
    
    # Запрет отправки самому себе
    if target_id == sender_id:
        await message.answer(
            "🤔 Вы не можете отправить анонимное сообщение самому себе.\n\n"
            f"Ваша персональная ссылка: t.me/{config.BOT_USERNAME}?start={sender_id}\n"
            "Разместите её в сторис!",
            reply_markup=get_main_keyboard()
        )
        return
    
    # Установка FSM состояния для составления сообщения
    await state.set_state(Form.waiting_for_message)
    await state.update_data(target_id=target_id, is_new_user=False)
    
    await message.answer(
        "✍️ Напишите сообщение для этого пользователя.\n\n"
        "Вы можете отправить текст, фото или голосовое сообщение.\n"
        "Всё полностью анонимно! 🕵️",
        reply_markup=get_main_keyboard()
    )


@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext) -> None:
    """Обработка простой команды /start без аргументов."""
    # Всегда сначала очищаем предыдущее состояние
    await state.clear()
    
    user_id = message.from_user.id
    db = await get_db()
    
    # Регистрация пользователя
    is_new = await db.register_user(user_id)
    await db.update_user_activity(user_id)
    
    welcome_text = (
        "👋 Добро пожаловать в бот анонимных сообщений!\n\n"
        f"🔗 Ваша персональная ссылка:\n"
        f"`t.me/{config.BOT_USERNAME}?start={user_id}`\n\n"
        "📱 Разместите её в своих сторис и получайте анонимные сообщения!"
    )
    
    await message.answer(welcome_text, parse_mode="Markdown", reply_markup=get_main_keyboard())


# ============== Обработчики сообщений ==============

@router.message(Form.waiting_for_message, F.text)
async def process_text_message(
    message: Message,
    state: FSMContext,
    bot: Bot
) -> None:
    """Обработка текстового сообщения в состоянии waiting_for_message."""
    await _process_message(message, state, bot, "text")


@router.message(Form.waiting_for_message, F.photo)
async def process_photo_message(
    message: Message,
    state: FSMContext,
    bot: Bot
) -> None:
    """Обработка фото в состоянии waiting_for_message."""
    await _process_message(message, state, bot, "photo")


@router.message(Form.waiting_for_message, F.voice)
async def process_voice_message(
    message: Message,
    state: FSMContext,
    bot: Bot
) -> None:
    """Обработка голосового сообщения в состоянии waiting_for_message."""
    await _process_message(message, state, bot, "voice")


@router.message(Form.waiting_for_message, F.video_note)
async def process_video_note_message(
    message: Message,
    state: FSMContext,
    bot: Bot
) -> None:
    """Обработка кружочка (video note) в состоянии waiting_for_message."""
    await _process_message(message, state, bot, "video_note")


@router.message(Form.waiting_for_message, F.sticker)
async def process_sticker_message(
    message: Message,
    state: FSMContext,
    bot: Bot
) -> None:
    """Обработка стикера в состоянии waiting_for_message."""
    await _process_message(message, state, bot, "sticker")


async def _process_message(
    message: Message,
    state: FSMContext,
    bot: Bot,
    msg_type: str
) -> None:
    """Обработка любого типа сообщения и пересылка получателю."""
    data = await state.get_data()
    target_id = data.get("target_id")
    
    if not target_id:
        await state.clear()
        await message.answer("❌ Ошибка. Попробуйте снова.", reply_markup=get_main_keyboard())
        return
    
    sender_id = message.from_user.id
    db = await get_db()
    
    # Проверка, был ли отправитель новым пользователем до этого взаимодействия
    is_new_user = not await db.user_exists(sender_id)
    if is_new_user:
        await db.register_user(sender_id)
    
    await db.update_user_activity(sender_id)
    
    # Логирование содержимого сообщения (только текст для конфиденциальности)
    log_text = message.text if msg_type == "text" else f"[{msg_type}]"
    await db.log_message(sender_id, target_id, log_text, msg_type)
    
    # Попытка переслать сообщение получателю
    try:
        # Отправка заголовка сообщения получателю
        await bot.send_message(
            target_id,
            "💌 Вам пришло анонимное сообщение:"
        )
        
        # Пересылка контента в зависимости от типа
        if msg_type == "text":
            await bot.send_message(
                target_id,
                f"📝 {message.text}",
                reply_markup=get_received_message_keyboard(sender_id)
            )
        elif msg_type == "photo":
            await bot.send_photo(
                target_id,
                message.photo[-1].file_id,
                caption=message.caption or "📷 Фото",
                reply_markup=get_received_message_keyboard(sender_id)
            )
        elif msg_type == "voice":
            await bot.send_voice(
                target_id,
                message.voice.file_id,
                reply_markup=get_received_message_keyboard(sender_id)
            )
        elif msg_type == "video_note":
            await bot.send_video_note(
                target_id,
                message.video_note.file_id
            )
            await bot.send_message(
                target_id,
                "👆 Кружочек выше",
                reply_markup=get_received_message_keyboard(sender_id)
            )
        elif msg_type == "sticker":
            await bot.send_sticker(
                target_id,
                message.sticker.file_id
            )
            await bot.send_message(
                target_id,
                "👆 Стикер выше",
                reply_markup=get_received_message_keyboard(sender_id)
            )
        
        # Подтверждение отправителю (inline-кнопки для повторной отправки)
        await message.answer(
            "✅ Сообщение отправлено!",
            reply_markup=get_message_sent_keyboard(target_id)
        )
        
        # Очистка состояния после успешной отправки
        await state.clear()
        
        # Если новый пользователь, отправить его персональную ссылку с клавиатурой
        if is_new_user:
            await message.answer(
                f"🎉 Кстати, вот ваша персональная ссылка:\n"
                f"`t.me/{config.BOT_USERNAME}?start={sender_id}`\n\n"
                "Разместите её в сторис и получайте анонимные сообщения!",
                parse_mode="Markdown",
                reply_markup=get_main_keyboard()
            )
        
        logger.info(f"Сообщение отправлено от {sender_id} к {target_id} (тип: {msg_type})")
        
    except Exception as e:
        logger.error(f"Не удалось отправить сообщение к {target_id}: {e}")
        await message.answer(
            "❌ Не удалось доставить сообщение. "
            "Возможно, пользователь заблокировал бота.",
            reply_markup=get_main_keyboard()
        )
        await state.clear()


# ============== Обработчики callback'ов ==============

@router.callback_query(F.data.startswith("send_again:"))
async def callback_send_again(
    callback: CallbackQuery,
    state: FSMContext
) -> None:
    """Обработка нажатия кнопки 'Отправить ещё'."""
    # Всегда сначала очищаем предыдущее состояние
    await state.clear()
    
    target_id_str = callback.data.split(":")[1]
    
    try:
        target_id = int(target_id_str)
    except ValueError:
        await callback.answer("❌ Ошибка", show_alert=True)
        return
    
    db = await get_db()
    
    # Проверка, что целевой пользователь всё ещё существует
    if not await db.user_exists(target_id):
        await callback.answer("❌ Пользователь не найден", show_alert=True)
        return
    
    # Установка нового состояния
    await state.set_state(Form.waiting_for_message)
    await state.update_data(target_id=target_id)
    
    await callback.message.answer(
        "✍️ Напишите ещё одно сообщение для этого пользователя:",
        reply_markup=get_main_keyboard()
    )
    await callback.answer()


@router.callback_query(F.data.startswith("reply:"))
async def callback_reply(
    callback: CallbackQuery,
    state: FSMContext
) -> None:
    """Обработка нажатия кнопки 'Ответить'."""
    # Всегда сначала очищаем предыдущее состояние
    await state.clear()
    
    original_sender_id_str = callback.data.split(":")[1]
    
    try:
        original_sender_id = int(original_sender_id_str)
    except ValueError:
        await callback.answer("❌ Ошибка", show_alert=True)
        return
    
    db = await get_db()
    
    # Регистрация отвечающего, если не существует
    replier_id = callback.from_user.id
    await db.register_user(replier_id)
    await db.update_user_activity(replier_id)
    
    # Проверка, что исходный отправитель всё ещё существует
    if not await db.user_exists(original_sender_id):
        await callback.answer("❌ Пользователь не найден", show_alert=True)
        return
    
    # Установка состояния для ответа
    await state.set_state(Form.waiting_for_message)
    await state.update_data(target_id=original_sender_id)
    
    await callback.message.answer(
        "✍️ Напишите ваш анонимный ответ:",
        reply_markup=get_main_keyboard()
    )
    await callback.answer()


@router.callback_query(F.data == "reveal_author")
async def callback_reveal_author(callback: CallbackQuery) -> None:
    """Обработка кнопки 'Раскрыть автора' - заглушка для монетизации."""
    await callback.answer(
        "🔒 Эта функция скоро будет доступна!\n"
        "Следите за обновлениями.",
        show_alert=True
    )


# ============== Обработчик кнопки "Моя ссылка" ==============

@router.message(F.text == MY_LINK_BUTTON_TEXT)
async def handle_my_link_button(message: Message) -> None:
    """Обработка нажатия кнопки 'Моя ссылка'."""
    user_id = message.from_user.id
    db = await get_db()
    await db.register_user(user_id)
    await db.update_user_activity(user_id)
    
    await message.answer(
        f"🔗 Ваша персональная ссылка:\n"
        f"`t.me/{config.BOT_USERNAME}?start={user_id}`\n\n"
        "📱 Разместите её в сторис и получайте анонимные сообщения!",
        parse_mode="Markdown",
        reply_markup=get_main_keyboard()
    )


# ============== Fallback обработчики ==============

@router.message(F.text)
async def handle_unexpected_text(message: Message, state: FSMContext) -> None:
    """Обработка текстовых сообщений вне FSM состояния."""
    user_id = message.from_user.id
    db = await get_db()
    await db.update_user_activity(user_id)
    
    await message.answer(
        "🤔 Не понимаю, что вы хотите сделать.\n\n"
        f"🔗 Ваша ссылка для анонимных сообщений:\n"
        f"`t.me/{config.BOT_USERNAME}?start={user_id}`",
        parse_mode="Markdown",
        reply_markup=get_main_keyboard()
    )
