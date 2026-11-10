from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder

def get_question_keyboard(question_id: int, options: list[dict]) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for index, option in enumerate(options):
        # Callback передает ID вопроса и порядковый номер выбранного ответа
        builder.button(
            text=option["text"],
            callback_data=f"ans:{question_id}:{index}"
        )
    builder.adjust(1)  # Кнопки располагаются друг под другом
    return builder.as_markup()

def get_start_quiz_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="🚀 Пройти тест на специальность", callback_data="start_quiz")
    return builder.as_markup()