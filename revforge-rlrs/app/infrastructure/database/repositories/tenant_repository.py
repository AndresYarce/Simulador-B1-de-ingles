"""
Repository para Tenants.
"""
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.infrastructure.database.models import Tenant
from app.utils.logger import log
from typing import Optional
from uuid import UUID


class TenantRepository:
    """Repository para Tenants"""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def get_by_phone_number_id(
        self,
        phone_number_id: str
    ) -> Optional[Tenant]:
        """Buscar tenant por phone_number_id de WhatsApp"""
        stmt = select(Tenant).where(
            Tenant.whatsapp_phone_number_id == phone_number_id
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()
    
    async def get_by_id(self, tenant_id: UUID) -> Optional[Tenant]:
        """Obtener tenant por ID"""
        stmt = select(Tenant).where(Tenant.id == tenant_id)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()
    
    async def create(self, tenant_data: dict) -> Tenant:
        """Crear nuevo tenant"""
        tenant = Tenant(**tenant_data)
        self.db.add(tenant)
        await self.db.commit()
        await self.db.refresh(tenant)
        
        log.success(f"✅ Tenant creado: {tenant.id} - {tenant.name}")
        return tenant
    
    async def get_default(self) -> Tenant:
        """
        Obtener tenant por defecto.
        Para MVP, retornamos el primer tenant activo.
        """
        stmt = select(Tenant).where(Tenant.is_active == True).limit(1)
        result = await self.db.execute(stmt)
        tenant = result.scalar_one_or_none()
        
        if not tenant:
            # Crear tenant por defecto si no existe
            tenant = Tenant(
                name="Default Tenant - RevForge",
                whatsapp_phone_number_id="991011050758091",  # Tu phone ID
                whatsapp_display_number="+14155238886"  # Twilio number
            )
            self.db.add(tenant)
            await self.db.commit()
            await self.db.refresh(tenant)
            log.warning("⚠️  Tenant por defecto creado")
        
        return tenant
    
    async def list_all(self) -> list[Tenant]:
        """Listar todos los tenants"""
        stmt = select(Tenant)
        result = await self.db.execute(stmt)
        return list(result.scalars().all())
