from aiogram import Router, F, types
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from data.questions import QUIZ_QUESTIONS
from keyboards.quiz_kb import get_question_keyboard
from database.models import User, Specialty, QuizResult

router = Router()

class QuizStates(StatesGroup):
    answering = State()

@router.callback_query(F.data == "start_quiz")
async def start_quiz_handler(callback: types.CallbackQuery, state: FSMContext, session: AsyncSession):
    # Регистрируем/обновляем пользователя в БД
    user_stmt = select(User).where(User.telegram_id == callback.from_user.id)
    user_res = await session.execute(user_stmt)
    user = user_res.scalar_one_or_none()

    if not user:
        user = User(
            telegram_id=callback.from_user.id,
            username=callback.from_user.username,
            first_name=callback.from_user.first_name
        )
        session.add(user)
        await session.commit()

    # Сбрасывает счетчик и начинает с первого вопроса
    await state.set_state(QuizStates.answering)
    await state.update_data(current_idx=0, scores={})

    first_q = QUIZ_QUESTIONS[0]
    await callback.message.edit_text(
        text=first_q["text"],
        reply_markup=get_question_keyboard(first_q["id"], first_q["options"])
    )
    await callback.answer()

@router.callback_query(QuizStates.answering, F.data.startswith("ans:"))
async def process_answer(callback: types.CallbackQuery, state: FSMContext, session: AsyncSession):
    _, q_id, opt_idx = callback.data.split(":")
    opt_idx = int(opt_idx)

    data = await state.get_data()
    current_idx = data["current_idx"]
    scores = data.get("scores", {})

    # Суммируем баллы за выбранный ответ
    selected_option = QUIZ_QUESTIONS[current_idx]["options"][opt_idx]
    for cluster, points in selected_option["scores"].items():
        scores[cluster] = scores.get(cluster, 0) + points

    next_idx = current_idx + 1

    # Если есть еще вопросы — задаем следующий
    if next_idx < len(QUIZ_QUESTIONS):
        await state.update_data(current_idx=next_idx, scores=scores)
        next_q = QUIZ_QUESTIONS[next_idx]
        await callback.message.edit_text(
            text=next_q["text"],
            reply_markup=get_question_keyboard(next_q["id"], next_q["options"])
        )
        await callback.answer()
        return

    # Если тест завершен — определяем выигравший кластер
    best_cluster = max(scores, key=scores.get)

    # Ищем специальность по кластеру в базе
    spec_stmt = select(Specialty).where(Specialty.cluster == best_cluster).limit(1)
    spec_res = await session.execute(spec_stmt)
    specialty = spec_res.scalar_one_or_none()

    # Получаем профиль пользователя
    user_stmt = select(User).where(User.telegram_id == callback.from_user.id)
    user = (await session.execute(user_stmt)).scalar_one()

    # Сохраняем результат в историю quiz_results
    if specialty:
        result_entry = QuizResult(
            user_id=user.id,
            recommended_specialty_id=specialty.id,
            scores=scores
        )
        session.add(result_entry)
        await session.commit()

        text_result = (
            f"🎯 <b>Тест завершен! Твой результат:</b>\n\n"
            f"📌 <b>{specialty.title}</b> (Код: <code>{specialty.code}</code>)\n\n"
            f"📖 <b>О специальности:</b>\n{specialty.description}\n\n"
            f"💼 <b>Кем сможешь работать:</b>\n{specialty.career_paths}"
        )
    else:
        text_result = "Результаты подсчитаны, но точных совпадений не найдено."

    await callback.message.edit_text(text=text_result, parse_mode="HTML")
    await state.clear()
    await callback.answer()