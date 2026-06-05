"""
Repository para Appointments (Citas).
"""
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.infrastructure.database.models import Appointment
from app.utils.logger import log
from typing import Optional
from uuid import UUID


class AppointmentRepository:
    """Repository para operaciones CRUD de Appointments"""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def create(self, appointment_data: dict) -> Appointment:
        """Crear nueva cita"""
        appointment = Appointment(**appointment_data)
        self.db.add(appointment)
        await self.db.commit()
        await self.db.refresh(appointment)
        
        log.success(f"✅ Cita agendada: {appointment.id} para {appointment.appointment_date} {appointment.appointment_time}")
        return appointment
    
    async def get_by_lead(self, lead_id: UUID) -> list[Appointment]:
        """Obtener todas las citas de un lead"""
        stmt = (
            select(Appointment)
            .where(Appointment.lead_id == lead_id)
            .order_by(Appointment.created_at.desc())
        )
        result = await self.db.execute(stmt)
        return result.scalars().all()
    
    async def get_latest_by_lead(self, lead_id: UUID) -> Optional[Appointment]:
        """Obtener la cita más reciente de un lead"""
        stmt = (
            select(Appointment)
            .where(Appointment.lead_id == lead_id)
            .order_by(Appointment.created_at.desc())
            .limit(1)
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()
    
    async def get_upcoming_by_lead(self, lead_id: UUID) -> list[Appointment]:
        """Obtener citas próximas no canceladas de un lead"""
        stmt = (
            select(Appointment)
            .where(
                Appointment.lead_id == lead_id,
                Appointment.status.in_(["scheduled", "confirmed"])
            )
            .order_by(Appointment.appointment_date.asc(), Appointment.appointment_time.asc())
        )
        result = await self.db.execute(stmt)
        return result.scalars().all()
