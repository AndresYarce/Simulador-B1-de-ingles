"""
Repository para Leads.
"""
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
from app.infrastructure.database.models import Lead
from app.utils.logger import log
from typing import Optional
from uuid import UUID
from datetime import datetime, timezone


class LeadRepository:
    """Repository para operaciones CRUD de Leads"""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def get_by_phone_and_tenant(
        self,
        phone: str,
        tenant_id: UUID
    ) -> Optional[Lead]:
        """Buscar lead por teléfono y tenant"""
        stmt = select(Lead).where(
            Lead.whatsapp_phone == phone,
            Lead.tenant_id == tenant_id
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()
    
    async def create(self, lead_data: dict) -> Lead:
        """Crear nuevo lead"""
        lead = Lead(**lead_data)
        self.db.add(lead)
        await self.db.commit()
        await self.db.refresh(lead)
        
        log.success(f"✅ Lead creado: {lead.id}")
        return lead
    
    async def update(self, lead_id: UUID, update_data: dict) -> Lead:
        """Actualizar lead"""
        update_data['updated_at'] = datetime.now(timezone.utc)
        
        stmt = (
            update(Lead)
            .where(Lead.id == lead_id)
            .values(**update_data)
            .returning(Lead)
        )
        result = await self.db.execute(stmt)
        await self.db.commit()
        
        updated_lead = result.scalar_one()
        log.info(f"📝 Lead actualizado: {lead_id}")
        return updated_lead
    
    async def get_or_create(
        self,
        phone: str,
        tenant_id: UUID
    ) -> tuple[Lead, bool]:
        """Get or create lead"""
        lead = await self.get_by_phone_and_tenant(phone, tenant_id)
        
        if lead:
            # Actualizar last_interaction_at
            await self.update(lead.id, {
                "last_interaction_at": datetime.now(timezone.utc)
            })
            return lead, False
        
        new_lead = await self.create({
            "whatsapp_phone": phone,
            "tenant_id": tenant_id,
            "last_interaction_at": datetime.now(timezone.utc)
        })
        return new_lead, True
