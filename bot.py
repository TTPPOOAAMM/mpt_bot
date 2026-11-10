import asyncio
import logging
from aiogram import Bot, Dispatcher
from config import settings
from database.session import init_db
from middlewares.db_session import DbSessionMiddleware
from handlers.start import router as start_router
from handlers.quiz import router as quiz_router

logging.basicConfig(level=logging.INFO)

async def main():
    # 1. Инициализация базы данных и сидинг
    await init_db()

    # 2. Инициализация бота и диспетчера
    bot = Bot(token=settings.BOT_TOKEN)
    dp = Dispatcher()

    # 3. Подключение Middleware
    dp.update.middleware(DbSessionMiddleware())

    # 4. Регистрация роутеров
    dp.include_router(start_router)
    dp.include_router(quiz_router)

    logging.info("Бот успешно запущен и готов к работе...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())