"""
Script para aplicar migración manual: añadir columna 'city' a la tabla 'leads'.
"""
import asyncio
import sys
sys.path.insert(0, "/home/poderoso/Escritorio/RevForge Ops Bot/revforge-rlrs")

from sqlalchemy import text
from app.infrastructure.database.database import engine
from app.utils.logger import log

async def migrate():
    log.info("🚀 Iniciando migración manual...")
    
    async with engine.begin() as conn:
        try:
            # Intentar añadir la columna
            log.info("🔨 Añadiendo columna 'city' a la tabla 'leads'...")
            await conn.execute(text("ALTER TABLE leads ADD COLUMN IF NOT EXISTS city VARCHAR(100)"))
            log.success("✅ Columna 'city' verificada/añadida exitosamente")
            
        except Exception as e:
            log.error(f"❌ Error en la migración: {e}")

if __name__ == "__main__":
    asyncio.run(migrate())
