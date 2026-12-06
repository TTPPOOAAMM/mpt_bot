from aiogram.types import InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder


def get_main_menu_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="🚀 Пройти профориентационный тест", callback_data="start_quiz")
    builder.button(text="📊 История тестов и сравнение", callback_data="test_history")
    builder.button(text="📚 Все специальности колледжа", callback_data="catalog:0")
    builder.button(text="ℹ️ Абитуриенту (FAQ)", callback_data="faq_info")
    builder.button(text="📞 Приемная комиссия", callback_data="contacts_info")
    builder.adjust(1)
    return builder.as_markup()


def get_catalog_keyboard(current_idx: int, total: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()

    prev_idx = (current_idx - 1) % total
    next_idx = (current_idx + 1) % total

    builder.button(text="⬅️", callback_data=f"catalog:{prev_idx}")
    builder.button(text=f"{current_idx + 1} из {total}", callback_data="noop")
    builder.button(text="➡️", callback_data=f"catalog:{next_idx}")

    builder.button(text="📞 Приемная комиссия", callback_data="contacts_info")
    builder.button(text="🏠 В главное меню", callback_data="main_menu")

    builder.adjust(3, 1, 1)
    return builder.as_markup()


def get_back_to_menu_keyboard(include_contacts: bool = False) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    if include_contacts:
        builder.button(text="📞 Контакты приемной комиссии", callback_data="contacts_info")
    builder.button(text="🚀 Пройти тест", callback_data="start_quiz")
    builder.button(text="🏠 В главное меню", callback_data="main_menu")
    builder.adjust(1)
    return builder.as_markup()