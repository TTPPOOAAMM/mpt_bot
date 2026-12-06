from aiogram.types import InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder


def format_question_text(question: dict) -> str:
    lines = [f"<b>{question['text']}</b>\n"]
    for idx, opt in enumerate(question["options"], start=1):
        lines.append(f"{idx}. {opt['text']}")
    return "\n".join(lines)


def get_question_keyboard(
    question_id: int, options: list[dict], can_go_back: bool = False
) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for index, option in enumerate(options):
        btn_text = f"{index + 1}. {option.get('short', option['text'])}"
        builder.button(text=btn_text, callback_data=f"ans:{question_id}:{index}")

    if can_go_back:
        builder.button(text="⬅️ Назад к прошлому вопросу", callback_data="quiz_back")
    builder.button(text="🏠 Выйти в меню", callback_data="main_menu")

    builder.adjust(1)
    return builder.as_markup()


def get_result_keyboard(
    cluster: str,
    current_idx: int,
    total_in_cluster: int,
    result_id: int = 0,
    show_history_btn: bool = True,
) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()

    if total_in_cluster > 1:
        prev_idx = (current_idx - 1) % total_in_cluster
        next_idx = (current_idx + 1) % total_in_cluster
        builder.button(
            text="⬅️ Пред.",
            callback_data=f"cluster_nav:{result_id}:{cluster}:{prev_idx}",
        )
        builder.button(text=f"Профиль {current_idx + 1}/{total_in_cluster}", callback_data="noop")
        builder.button(
            text="След. ➡️",
            callback_data=f"cluster_nav:{result_id}:{cluster}:{next_idx}",
        )

    if show_history_btn:
        builder.button(text="📊 История и сравнение тестов", callback_data="test_history")
    builder.button(text="📞 Позвонить в приемную комиссию", callback_data="contacts_info")
    builder.button(text="🔄 Пройти тест заново", callback_data="start_quiz")
    builder.button(text="🏠 В главное меню", callback_data="main_menu")

    rows = []
    if total_in_cluster > 1:
        rows.append(3)
    if show_history_btn:
        rows.append(1)
    rows.extend([1, 1, 1])
    builder.adjust(*rows)

    return builder.as_markup()


def get_history_keyboard(results: list) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for idx, res in enumerate(results, start=1):
        date_str = res.created_at.strftime("%d.%m %H:%M") if res.created_at else ""
        spec_title = res.specialty.title if res.specialty else "Результат"
        if len(spec_title) > 26:
            spec_title = spec_title[:25] + "…"
        builder.button(
            text=f"#{idx} ({date_str}) — {spec_title}",
            callback_data=f"result_view:{res.id}",
        )

    if len(results) >= 2:
        builder.button(
            text="⚖️ Сравнить последние тесты (до 3)",
            callback_data="compare_results",
        )

    builder.button(text="🚀 Пройти тест еще раз", callback_data="start_quiz")
    builder.button(text="🏠 В главное меню", callback_data="main_menu")
    builder.adjust(1)
    return builder.as_markup()


def get_compare_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="⬅️ К истории тестов", callback_data="test_history")
    builder.button(text="🚀 Пройти тест еще раз", callback_data="start_quiz")
    builder.button(text="🏠 В главное меню", callback_data="main_menu")
    builder.adjust(1)
    return builder.as_markup()