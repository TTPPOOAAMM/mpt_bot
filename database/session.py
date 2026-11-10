from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from config import settings
from database.models import Base
from database.seed import seed_specialties

engine = create_async_engine(settings.database_url, echo=False)
async_session_maker = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

async def init_db() -> None:
    async with engine.begin() as conn:
        # Создает таблицы, если они еще не существуют
        await conn.run_sync(Base.metadata.create_all)
    
    # Заполнение таблицы специальностями
    async with async_session_maker() as session:
        await seed_specialties(session)