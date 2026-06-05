"""
Database configuration - SQLite para desarrollo local
"""
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from app.utils.logger import log

log.info("🔌 Usando SQLite local")

DATABASE_URL = "sqlite+aiosqlite:///./revforge_local.db"

engine = create_async_engine(
    DATABASE_URL,
    echo=False,
    future=True
)

async_session_maker = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False
)

# Importar Base desde models para que los modelos estén registrados
from app.infrastructure.database.models import Base

async def get_db():
    """Dependency para obtener sesión de DB"""
    async with async_session_maker() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()

async def init_db():
    """Inicializa tablas en SQLite"""
    log.info("📦 Inicializando base de datos SQLite...")
    
    from app.infrastructure.database.models import (
        Tenant, Lead, Conversation, Message, MeteringLog, Appointment
    )
    
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    log.success("✅ Database SQLite lista")
