from aiogram import Router, types
from aiogram.filters import CommandStart
from keyboards.quiz_kb import get_start_quiz_keyboard

router = Router()

@router.message(CommandStart())
async def cmd_start(message: types.Message):
    welcome_text = (
        f"Привет, {message.from_user.first_name}! 👋\n\n"
        "Я бот-помощник для абитуриентов. Я помогу тебе выбрать специальность в колледже, "
        "которая лучше всего подходит под твои интересы и сильные стороны.\n\n"
        "Тест состоит из 7 простых вопросов и займет около двух минут."
    )
    await message.answer(welcome_text, reply_markup=get_start_quiz_keyboard())