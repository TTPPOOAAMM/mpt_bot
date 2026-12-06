import html
from aiogram import Router, F, types
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from database.models import Specialty
from database.seed import format_study_info
from keyboards.main_kb import (
    get_main_menu_keyboard,
    get_catalog_keyboard,
    get_back_to_menu_keyboard,
)

router = Router()

WELCOME_TEXT = (
    "👋 <b>Привет, {name}!</b>\n\n"
    "Я цифровой помощник абитуриента <b>МПТ им. Г.В. Плеханова</b>. "
    "Помогу определить подходящую специальность по твоим интересам "
    "и отвечу на основные вопросы о поступлении.\n\n"
    "Выбери нужный раздел в меню ниже:"
)

CONTACTS_TEXT = (
    "📞 <b>Приемная комиссия МПТ им. Г.В. Плеханова</b>\n\n"
    "Остались вопросы по поступлению или подаче оригиналов документов? "
    "Свяжись с нами или приходи лично:\n\n"
    "☎️ <b>Телефоны:</b>\n"
    "• <code>8 (499) 317-04-09</code>\n"
    "• <code>8 (499) 317-09-90</code>\n"
    "📧 <b>Почта:</b> <code>pk@mpt.ru</code>, <code>mpt@rea.ru</code>\n"
    "📍 <b>Адрес:</b> г. Москва, Нахимовский проспект, д. 21"
)

FAQ_TEXT = (
    "ℹ️ <b>Памятка абитуриенту (FAQ)</b>\n\n"
    "📄 <b>Какие документы нужны для поступления?</b>\n"
    "• Паспорт (оригинал и копия);\n"
    "• Аттестат об образовании (оригинал или копия);\n"
    "• 4 фотографии 3×4 см;\n"
    "• СНИЛС и медицинская справка 086/у.\n\n"
    "📅 <b>Сроки приема документов:</b>\n"
    "• <b>Основной набор:</b> с 20 июня по 15 августа "
    "(для специальности <b>55.02.02 «Анимация и анимационное кино»</b> — <b>до 10 августа</b>).\n"
    "• <b>Донабор:</b> после основного набора при наличии свободных мест — "
    "<b>до 25 ноября</b>, но зачисление в период донабора возможно <b>только на внебюджет</b> (платное обучение).\n\n"
    "📲 <b>Как подать заявление через Госуслуги?</b>\n"
    "1. Зайди на портал <b>Госуслуги</b> (подтверждённая учётная запись) и открой услугу "
    "<i>«Приём на обучение по программам СПО»</i> (в разделе «Образование Дети»).\n"
    "2. Проверь личные данные (паспорт, СНИЛС) и укажи сведения об аттестате "
    "(при необходимости прикрепи сканы или фото документов).\n"
    "3. Выбери регион (г. Москва), найди <b>МПТ РЭУ им. Г.В. Плеханова</b> и отметь нужные специальности и форму обучения (бюджет / внебюджет).\n"
    "4. Отправь заявление и отслеживай его статус в личном кабинете.\n"
    "5. Для зачисления в установленные сроки не забудь принести оригинал аттестата или подтвердить согласие на зачисление.\n\n"
    "🎓 <b>Как происходит зачисление?</b>\n"
    "По конкурсу среднего балла аттестата (для <b>55.02.02 «Анимация и анимационное кино»</b> — вступительное испытание: творческое задание, приём только на базе 9 классов)."
)


@router.message(CommandStart())
async def cmd_start(message: types.Message, state: FSMContext):
    await state.clear()
    safe_name = html.escape(message.from_user.first_name or "абитуриент")
    await message.answer(
        WELCOME_TEXT.format(name=safe_name),
        reply_markup=get_main_menu_keyboard(),
        parse_mode="HTML",
    )


@router.callback_query(F.data == "main_menu")
async def back_to_main_menu(callback: types.CallbackQuery, state: FSMContext):
    await state.clear()
    safe_name = html.escape(callback.from_user.first_name or "абитуриент")
    await callback.message.edit_text(
        WELCOME_TEXT.format(name=safe_name),
        reply_markup=get_main_menu_keyboard(),
        parse_mode="HTML",
    )
    await callback.answer()


@router.callback_query(F.data == "contacts_info")
async def show_contacts(callback: types.CallbackQuery):
    await callback.message.edit_text(
        CONTACTS_TEXT,
        reply_markup=get_back_to_menu_keyboard(include_contacts=False),
        parse_mode="HTML",
    )
    await callback.answer()


@router.callback_query(F.data == "faq_info")
async def show_faq(callback: types.CallbackQuery):
    await callback.message.edit_text(
        FAQ_TEXT,
        reply_markup=get_back_to_menu_keyboard(include_contacts=True),
        parse_mode="HTML",
    )
    await callback.answer()


@router.callback_query(F.data.startswith("catalog:"))
async def browse_catalog(callback: types.CallbackQuery, session: AsyncSession):
    idx = int(callback.data.split(":")[1])

    stmt = select(Specialty).order_by(Specialty.id)
    specialties = list((await session.execute(stmt)).scalars().all())
    specialties.sort(key=lambda s: (s.code.startswith("40."), s.id))

    if not specialties:
        await callback.answer("Список специальностей пока пуст.", show_alert=True)
        return

    spec = specialties[idx % len(specialties)]
    study_info = format_study_info(spec.code)
    study_block = f"{study_info}\n\n" if study_info else ""
    text = (
        f"📚 <b>Каталог специальностей колледжа</b>\n\n"
        f"📌 <b>{spec.title}</b>\n"
        f"🔢 Код направления: <code>{spec.code}</code>\n\n"
        f"{study_block}"
        f"📖 <b>Описание:</b>\n{spec.description}\n\n"
        f"💼 <b>Кем работают выпускники:</b>\n{spec.career_paths}"
    )

    await callback.message.edit_text(
        text=text,
        reply_markup=get_catalog_keyboard(idx % len(specialties), len(specialties)),
        parse_mode="HTML",
    )
    await callback.answer()


@router.callback_query(F.data == "noop")
async def noop_callback(callback: types.CallbackQuery):
    await callback.answer()