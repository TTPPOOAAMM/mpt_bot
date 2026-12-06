from aiogram import Router, F, types
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from sqlalchemy import select
from sqlalchemy.orm import joinedload
from sqlalchemy.ext.asyncio import AsyncSession

from data.questions import QUIZ_QUESTIONS
from keyboards.quiz_kb import (
    get_question_keyboard,
    format_question_text,
    get_result_keyboard,
    get_history_keyboard,
    get_compare_keyboard,
)
from keyboards.main_kb import get_back_to_menu_keyboard
from database.models import User, Specialty, QuizResult
from database.seed import format_study_info

router = Router()

CLUSTER_NAMES = {
    "software_dev": "💻 Разработка ПО",
    "web_multimedia": "🎨 Веб и мультимедиа",
    "gamedev_xr": "🎮 Игры и 3D/VR",
    "data_ai": "📊 Данные и ИИ",
    "cybersecurity": "🛡️ Кибербезопасность",
    "sysadmin_hardware": "🛠️ Сети и железо",
    "hardware_robotics": "🚁 БПЛА и роботы",
    "law": "⚖️ Юриспруденция",
}


class QuizStates(StatesGroup):
    answering = State()


def calculate_scores(history: list[int]) -> dict[str, int]:
    """Пересчитывает баллы по истории ответов пользователя."""
    scores: dict[str, int] = {}
    for q_idx, opt_idx in enumerate(history):
        option = QUIZ_QUESTIONS[q_idx]["options"][opt_idx]
        for cluster, pts in option["scores"].items():
            scores[cluster] = scores.get(cluster, 0) + pts
    return scores


def build_compatibility_bars(scores: dict[str, int]) -> str:
    """Строит текстовые прогресс-бары по топ-3 направлениям."""
    total = sum(scores.values()) or 1
    sorted_clusters = sorted(scores.items(), key=lambda x: x[1], reverse=True)[:3]

    lines = ["📊 <b>Твой профиль интересов:</b>"]
    for cluster, pts in sorted_clusters:
        percent = round((pts / total) * 100)
        filled = max(1, round(percent / 10))
        bar = "█" * filled + "░" * (10 - filled)
        title = CLUSTER_NAMES.get(cluster, cluster)
        lines.append(f"{title}\n<code>[{bar}] {percent}%</code>")
    return "\n".join(lines)


def format_result_message(
    specialty: Specialty, scores: dict[str, int], idx: int, total: int
) -> str:
    bars_block = build_compatibility_bars(scores)
    study_info = format_study_info(specialty.code)
    study_block = f"{study_info}\n\n" if study_info else ""
    cluster_note = (
        f"\n<i>В этом направлении подходящих профилей: {total} (показан {idx + 1}-й)</i>\n"
        if total > 1
        else "\n"
    )
    return (
        f"🎯 <b>Рекомендуемая специальность:</b>\n"
        f"📌 <b>{specialty.title}</b> (Код: <code>{specialty.code}</code>)"
        f"{cluster_note}\n"
        f"{study_block}"
        f"📖 <b>Чем предстоит заниматься:</b>\n{specialty.description}\n\n"
        f"💼 <b>Кем сможешь работать:</b>\n{specialty.career_paths}\n\n"
        f"{bars_block}\n\n"
        f"📞 <i>Понравилось направление? Нажми кнопку ниже, чтобы связаться с приемной комиссией!</i>"
    )


@router.callback_query(F.data == "start_quiz")
async def start_quiz_handler(
    callback: types.CallbackQuery, state: FSMContext, session: AsyncSession
):
    user_stmt = select(User).where(User.telegram_id == callback.from_user.id)
    user = (await session.execute(user_stmt)).scalar_one_or_none()

    if not user:
        user = User(
            telegram_id=callback.from_user.id,
            username=callback.from_user.username,
            first_name=callback.from_user.first_name,
        )
        session.add(user)
        await session.commit()

    await state.set_state(QuizStates.answering)
    await state.update_data(history=[])

    first_q = QUIZ_QUESTIONS[0]
    await callback.message.edit_text(
        text=format_question_text(first_q),
        reply_markup=get_question_keyboard(
            first_q["id"], first_q["options"], can_go_back=False
        ),
        parse_mode="HTML",
    )
    await callback.answer()


@router.callback_query(QuizStates.answering, F.data == "quiz_back")
async def quiz_go_back(callback: types.CallbackQuery, state: FSMContext):
    data = await state.get_data()
    history: list[int] = data.get("history", [])

    if not history:
        await callback.answer("Это самый первый вопрос!")
        return

    history.pop()
    await state.update_data(history=history)

    prev_idx = len(history)
    question = QUIZ_QUESTIONS[prev_idx]
    await callback.message.edit_text(
        text=format_question_text(question),
        reply_markup=get_question_keyboard(
            question["id"], question["options"], can_go_back=(prev_idx > 0)
        ),
        parse_mode="HTML",
    )
    await callback.answer("Возврат к предыдущему вопросу")


@router.callback_query(QuizStates.answering, F.data.startswith("ans:"))
async def process_answer(
    callback: types.CallbackQuery, state: FSMContext, session: AsyncSession
):
    _, q_id_str, opt_idx_str = callback.data.split(":")
    q_id = int(q_id_str)
    opt_idx = int(opt_idx_str)

    data = await state.get_data()
    history: list[int] = data.get("history", [])

    if len(history) >= len(QUIZ_QUESTIONS):
        await callback.answer()
        return

    current_q = QUIZ_QUESTIONS[len(history)]
    if current_q["id"] != q_id or not (0 <= opt_idx < len(current_q["options"])):
        await callback.answer("Этот вопрос уже пройден.", show_alert=False)
        return

    history.append(opt_idx)
    next_idx = len(history)

    # Если еще остались вопросы
    if next_idx < len(QUIZ_QUESTIONS):
        await state.update_data(history=history)
        next_q = QUIZ_QUESTIONS[next_idx]
        await callback.message.edit_text(
            text=format_question_text(next_q),
            reply_markup=get_question_keyboard(
                next_q["id"], next_q["options"], can_go_back=True
            ),
            parse_mode="HTML",
        )
        await callback.answer()
        return

    # Подсчет финальных результатов
    scores = calculate_scores(history)
    best_cluster = max(scores, key=scores.get)

    spec_stmt = (
        select(Specialty)
        .where(Specialty.cluster == best_cluster)
        .order_by(Specialty.id)
    )
    specialties = list((await session.execute(spec_stmt)).scalars().all())

    user_stmt = select(User).where(User.telegram_id == callback.from_user.id)
    user = (await session.execute(user_stmt)).scalar_one()

    if specialties:
        primary_spec = specialties[0]
        result_entry = QuizResult(
            user_id=user.id,
            recommended_specialty_id=primary_spec.id,
            scores=scores,
        )
        session.add(result_entry)
        await session.commit()

        text_result = format_result_message(
            primary_spec, scores, idx=0, total=len(specialties)
        )
        kb = get_result_keyboard(
            best_cluster, 0, len(specialties), result_id=result_entry.id
        )
    else:
        text_result = "Результаты подсчитаны, но подходящих специальностей в базе не найдено."
        kb = get_back_to_menu_keyboard(include_contacts=True)

    await callback.message.edit_text(text=text_result, reply_markup=kb, parse_mode="HTML")
    await state.clear()
    await callback.answer()


@router.callback_query(F.data.startswith("cluster_nav:"))
async def navigate_cluster_specialties(
    callback: types.CallbackQuery, session: AsyncSession
):
    parts = callback.data.split(":")
    if len(parts) == 4:
        _, result_id_str, cluster, idx_str = parts
        result_id = int(result_id_str)
    else:
        _, cluster, idx_str = parts
        result_id = 0
    idx = int(idx_str)

    # Получаем все специальности выбранного кластера
    spec_stmt = (
        select(Specialty).where(Specialty.cluster == cluster).order_by(Specialty.id)
    )
    specialties = list((await session.execute(spec_stmt)).scalars().all())

    if not specialties:
        await callback.answer("Специальности не найдены", show_alert=True)
        return

    # Достаем баллы конкретного прохождения (или последнего, если result_id == 0)
    if result_id > 0:
        res_stmt = (
            select(QuizResult)
            .join(User)
            .where(QuizResult.id == result_id, User.telegram_id == callback.from_user.id)
        )
    else:
        res_stmt = (
            select(QuizResult)
            .join(User)
            .where(User.telegram_id == callback.from_user.id)
            .order_by(QuizResult.created_at.desc())
            .limit(1)
        )
    target_result = (await session.execute(res_stmt)).scalar_one_or_none()
    scores = target_result.scores if target_result else {cluster: 10}

    current_spec = specialties[idx % len(specialties)]
    text_result = format_result_message(
        current_spec, scores, idx=idx % len(specialties), total=len(specialties)
    )

    await callback.message.edit_text(
        text=text_result,
        reply_markup=get_result_keyboard(
            cluster, idx % len(specialties), len(specialties), result_id=result_id
        ),
        parse_mode="HTML",
    )
    await callback.answer()


@router.callback_query(F.data.in_({"test_history", "my_result"}))
async def show_test_history(callback: types.CallbackQuery, session: AsyncSession):
    stmt = (
        select(QuizResult)
        .options(joinedload(QuizResult.specialty))
        .join(User)
        .where(User.telegram_id == callback.from_user.id)
        .order_by(QuizResult.created_at.desc())
        .limit(5)
    )
    results = list((await session.execute(stmt)).scalars().all())

    if not results:
        await callback.message.edit_text(
            "У тебя пока нет сохраненных результатов. Самое время пройти тест! 👇",
            reply_markup=get_back_to_menu_keyboard(include_contacts=False),
        )
        await callback.answer()
        return

    lines = ["📊 <b>Твоя история прохождений теста</b>\n"]
    for idx, res in enumerate(results, start=1):
        date_str = res.created_at.strftime("%d.%m.%Y %H:%M") if res.created_at else "—"
        spec_title = res.specialty.title if res.specialty else "Не определена"
        total = sum(res.scores.values()) or 1
        top_cluster, top_pts = max(res.scores.items(), key=lambda x: x[1])
        top_pct = round((top_pts / total) * 100)
        cluster_title = CLUSTER_NAMES.get(top_cluster, top_cluster)
        lines.append(
            f"<b>{idx}. {date_str}</b>\n"
            f"   🎯 {spec_title}\n"
            f"   📈 Лидер: {cluster_title} ({top_pct}%)"
        )

    if len(results) < 3:
        lines.append(
            f"\n💡 <i>Пройдено тестов: {len(results)} из 3. "
            "Пройди тест минимум 3 раза (например, с разными приоритетами), чтобы полноценно сравнить результаты!</i>"
        )
    else:
        lines.append(
            "\n💡 <i>Нажми на любой тест ниже для деталей или сравни последние 3 попытки.</i>"
        )

    await callback.message.edit_text(
        text="\n".join(lines),
        reply_markup=get_history_keyboard(results),
        parse_mode="HTML",
    )
    await callback.answer()


@router.callback_query(F.data.startswith("result_view:"))
async def view_saved_result(callback: types.CallbackQuery, session: AsyncSession):
    result_id = int(callback.data.split(":")[1])
    stmt = (
        select(QuizResult)
        .options(joinedload(QuizResult.specialty))
        .join(User)
        .where(QuizResult.id == result_id, User.telegram_id == callback.from_user.id)
    )
    saved_result = (await session.execute(stmt)).scalar_one_or_none()

    if not saved_result:
        await callback.answer("Результат не найден.", show_alert=True)
        return

    best_cluster = max(saved_result.scores, key=saved_result.scores.get)
    spec_stmt = (
        select(Specialty)
        .where(Specialty.cluster == best_cluster)
        .order_by(Specialty.id)
    )
    specialties = list((await session.execute(spec_stmt)).scalars().all())

    if not specialties and saved_result.specialty:
        specialties = [saved_result.specialty]
        best_cluster = saved_result.specialty.cluster

    if not specialties:
        await callback.answer("Подходящие специальности не найдены.", show_alert=True)
        return

    text_result = format_result_message(
        specialties[0], saved_result.scores, idx=0, total=len(specialties)
    )
    await callback.message.edit_text(
        text=text_result,
        reply_markup=get_result_keyboard(
            best_cluster, 0, len(specialties), result_id=saved_result.id
        ),
        parse_mode="HTML",
    )
    await callback.answer()


@router.callback_query(F.data == "compare_results")
async def compare_recent_results(callback: types.CallbackQuery, session: AsyncSession):
    stmt = (
        select(QuizResult)
        .options(joinedload(QuizResult.specialty))
        .join(User)
        .where(User.telegram_id == callback.from_user.id)
        .order_by(QuizResult.created_at.desc())
        .limit(3)
    )
    results = list((await session.execute(stmt)).scalars().all())

    if len(results) < 2:
        await callback.answer(
            "Для сравнения нужно пройти тест хотя бы 2 раза!", show_alert=True
        )
        return

    lines = [f"⚖️ <b>Сравнение последних {len(results)} тестов</b>\n"]
    aggregated: dict[str, list[float]] = {}
    top_clusters: list[str] = []

    for idx, res in enumerate(results, start=1):
        date_str = res.created_at.strftime("%d.%m %H:%M") if res.created_at else "—"
        spec_title = res.specialty.title if res.specialty else "—"
        total = sum(res.scores.values()) or 1
        sorted_clusters = sorted(res.scores.items(), key=lambda x: x[1], reverse=True)
        top_clusters.append(sorted_clusters[0][0])

        top2_parts = []
        for cl, pts in sorted_clusters[:2]:
            pct = round((pts / total) * 100)
            cl_name = CLUSTER_NAMES.get(cl, cl)
            top2_parts.append(f"{cl_name} — {pct}%")

        for cl, pts in res.scores.items():
            aggregated.setdefault(cl, []).append((pts / total) * 100)

        lines.append(
            f"<b>Попытка #{idx} ({date_str}):</b>\n"
            f"📌 {spec_title}\n"
            f"• Топ-2: {' | '.join(top2_parts)}\n"
        )

    # Сводный рейтинг по среднему проценту за все сравниваемые попытки
    avg_ranking = sorted(
        ((cl, round(sum(pcts) / len(results))) for cl, pcts in aggregated.items()),
        key=lambda x: x[1],
        reverse=True,
    )[:3]

    lines.append("🏆 <b>Итоговый рейтинг по всем попыткам (среднее):</b>")
    for rank, (cl, avg_pct) in enumerate(avg_ranking, start=1):
        cl_name = CLUSTER_NAMES.get(cl, cl)
        lines.append(f"{rank}. {cl_name} — <b>{avg_pct}%</b>")

    if len(set(top_clusters)) == 1:
        lines.append(
            "\n✅ <b>Вывод:</b> твой выбор стабилен — во всех попытках лидирует одно направление!"
        )
    else:
        lines.append(
            "\n🔄 <b>Вывод:</b> интересы менялись между попытками — присмотрись к топ-2 направлениям из итогового рейтинга."
        )

    await callback.message.edit_text(
        text="\n".join(lines),
        reply_markup=get_compare_keyboard(),
        parse_mode="HTML",
    )
    await callback.answer()