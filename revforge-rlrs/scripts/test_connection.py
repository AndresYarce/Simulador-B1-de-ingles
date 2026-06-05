"""
Test simple de conexión a Supabase.
"""
import asyncio
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.core.config import settings
from app.utils.logger import log
import asyncpg


async def test_direct():
    """Test con conexión directa"""
    log.info("🧪 Test 1: Conexión DIRECTA")
    
    try:
        conn = await asyncpg.connect(
            host="db.fblfxvhveoijkvjydbrr.supabase.co",
            port=5432,
            user="postgres",
            password=settings.supabase_db_password,
            database="postgres"
        )
        
        result = await conn.fetchval("SELECT 1")
        log.success(f"✅ Conexión directa OK - Result: {result}")
        await conn.close()
        return True
    except Exception as e:
        log.error(f"❌ Conexión directa falló: {e}")
        return False


async def test_pooler():
    """Test con pooler"""
    log.info("\n🧪 Test 2: Conexión POOLER")
    
    try:
        conn = await asyncpg.connect(
            host="aws-0-us-east-1.pooler.supabase.com",
            port=6543,
            user="postgres.fblfxvhveoijkvjydbrr",
            password=settings.supabase_db_password,
            database="postgres"
        )
        
        result = await conn.fetchval("SELECT 1")
        log.success(f"✅ Conexión pooler OK - Result: {result}")
        await conn.close()
        return True
    except Exception as e:
        log.error(f"❌ Conexión pooler falló: {e}")
        return False


async def main():
    log.info("="*60)
    log.info("🔍 DIAGNÓSTICO DE CONEXIÓN SUPABASE")
    log.info("="*60)
    
    log.info(f"\nPassword (primeros 10 chars): {settings.supabase_db_password[:10]}...")
    log.info(f"Password length: {len(settings.supabase_db_password)} caracteres")
    
    direct_ok = await test_direct()
    pooler_ok = await test_pooler()
    
    log.info("\n" + "="*60)
    if direct_ok or pooler_ok:
        log.success("✅ AL MENOS UNA CONEXIÓN FUNCIONA")
        if direct_ok:
            log.info("   → Usar: Direct connection")
        if pooler_ok:
            log.info("   → Usar: Pooler connection")
    else:
        log.error("❌ AMBAS CONEXIONES FALLARON")
        log.error("\n📋 Pasos a seguir:")
        log.error("   1. Verificar password en Supabase Dashboard")
        log.error("   2. Resetear password si es necesario")
        log.error("   3. Actualizar .env con password completo")
        log.error("   4. Verificar que DB no está pausada")
        log.error("   5. Verificar IP allowlist (debe ser 0.0.0.0/0)")
    log.info("="*60)


if __name__ == "__main__":
    asyncio.run(main())
