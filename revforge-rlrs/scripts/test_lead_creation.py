"""
Test de creación de lead.
"""
import asyncio
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.infrastructure.database.database import AsyncSessionLocal
from app.infrastructure.database.repositories.tenant_repository import TenantRepository
from app.infrastructure.database.models import Lead
from app.utils.logger import log


async def main():
    log.info("🧪 TEST: Creación de Lead")
    
    async with AsyncSessionLocal() as db:
        # Obtener tenant
        tenant_repo = TenantRepository(db)
        tenant = await tenant_repo.get_default()
        
        # Crear lead de prueba
        lead = Lead(
            tenant_id=tenant.id,
            whatsapp_phone="573215878772",
            name="Juan Pérez Test",
            operation_type="venta",
            budget_min=200000000,
            budget_max=250000000,
            preferred_zone="Pereira Centro",
            urgency="inmediata",
            score=100,
            status="qualified_hot"
        )
        
        db.add(lead)
        await db.commit()
        await db.refresh(lead)
        
        log.success(f"✅ Lead creado: {lead.name} (ID: {lead.id})")
        log.info(f"   - Score: {lead.score}")
        log.info(f"   - Status: {lead.status}")
        log.info(f"   - Presupuesto: ${lead.budget_min:,.0f} - ${lead.budget_max:,.0f}")
        
        log.info("\n📋 Verifica en Supabase:")
        log.info("   Table Editor → leads → Deberías ver este lead")


if __name__ == "__main__":
    asyncio.run(main())
