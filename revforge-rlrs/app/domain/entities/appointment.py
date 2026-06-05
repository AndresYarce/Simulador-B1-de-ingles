"""
Entidad Appointment (Cita/Visita inmobiliaria).
Representa una cita agendada entre un lead y un asesor.
"""
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Optional
from uuid import UUID, uuid4


@dataclass
class Appointment:
    """
    Entidad de dominio: Appointment.
    Representa una cita agendada para visitar una propiedad.
    """
    id: UUID = field(default_factory=uuid4)
    lead_id: UUID = field(default_factory=uuid4)
    tenant_id: UUID = field(default_factory=uuid4)
    conversation_id: Optional[UUID] = None
    
    # Detalles de la cita
    appointment_date: str = ""  # YYYY-MM-DD
    appointment_time: str = ""  # HH:MM
    property_reference: Optional[str] = None  # Nombre o ID de la propiedad
    
    # Estado
    status: str = "scheduled"  # scheduled, confirmed, cancelled, completed, reminded
    
    # Metadata
    notes: Optional[str] = None
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    
    def confirm(self):
        """Confirma la cita"""
        self.status = "confirmed"
        self.updated_at = datetime.now(timezone.utc)
    
    def cancel(self):
        """Cancela la cita"""
        self.status = "cancelled"
        self.updated_at = datetime.now(timezone.utc)
    
    def mark_reminded(self):
        """Marca que se envió recordatorio"""
        self.status = "reminded"
        self.updated_at = datetime.now(timezone.utc)
    
    def is_upcoming(self) -> bool:
        """Verifica si la cita está por venir"""
        if self.status in ["cancelled", "completed"]:
            return False
        try:
            appt_datetime = datetime.strptime(
                f"{self.appointment_date} {self.appointment_time}",
                "%Y-%m-%d %H:%M"
            ).replace(tzinfo=timezone.utc)
            return appt_datetime > datetime.now(timezone.utc)
        except ValueError:
            return False
    
    def __repr__(self) -> str:
        return f"<Appointment id={self.id} lead={self.lead_id} date={self.appointment_date} time={self.appointment_time} status={self.status}>"
    
    def __str__(self) -> str:
        return f"Appointment({self.appointment_date} {self.appointment_time}, status={self.status})"
