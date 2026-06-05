"""
Script para inicializar y testear la base de datos.
"""
import asyncio
import sys
from pathlib import Path

# Agregar proyecto al path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.infrastructure.database.database import init_db, test_connection, AsyncSessionLocal
from app.infrastructure.database.repositories.tenant_repository import TenantRepository
from app.utils.logger import log


async def main():
    """Inicializar y testear base de datos"""
    
    log.info("="*60)
    log.info("🚀 INICIANDO BASE DE DATOS")
    log.info("="*60)
    
    # Test 1: Conexión
    log.info("\n📡 Test 1: Probando conexión...")
    if not await test_connection():
        log.error("❌ No se pudo conectar a la base de datos")
        log.error("Verifica SUPABASE_URL y SUPABASE_DB_PASSWORD en .env")
        return
    
    # Test 2: Crear tablas
    log.info("\n🏗️  Test 2: Creando tablas...")
    await init_db()
    
    # Test 3: Operaciones CRUD básicas
    log.info("\n🧪 Test 3: Probando repositorio de Tenants...")
    async with AsyncSessionLocal() as db:
        tenant_repo = TenantRepository(db)
        
        # Obtener o crear tenant por defecto
        tenant = await tenant_repo.get_default()
        log.info(f"✅ Tenant obtenido: {tenant.name} (ID: {tenant.id})")
        
        # Listar todos los tenants
        all_tenants = await tenant_repo.list_all()
        log.info(f"📊 Total tenants en DB: {len(all_tenants)}")
        
        for t in all_tenants:
            log.info(f"   - {t.name} | Phone: {t.whatsapp_display_number} | Plan: {t.plan}")
    
    log.info("\n" + "="*60)
    log.success("🎉 BASE DE DATOS INICIALIZADA CORRECTAMENTE")
    log.info("="*60)
    log.info("\n📋 Próximos pasos:")
    log.info("1. Ir a Supabase Dashboard")
    log.info("2. Table Editor → Ver tablas creadas")
    log.info("3. Verificar datos del tenant por defecto")
    log.info("\n🌐 Supabase Dashboard:")
    log.info("   https://supabase.com/dashboard/project/fblfxvhveoijkvjydbrr")


if __name__ == "__main__":
    asyncio.run(main())
