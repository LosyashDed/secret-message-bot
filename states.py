"""
Модуль FSM состояний - определение состояний бота для диалогов.
"""
from aiogram.fsm.state import State, StatesGroup


class Form(StatesGroup):
    """Состояния формы для потока анонимных сообщений."""
    waiting_for_message = State()
