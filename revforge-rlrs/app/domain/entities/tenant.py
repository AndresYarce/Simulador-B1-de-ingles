"""
Entidad Tenant (Cliente/Inmobiliaria).
Representa un cliente del sistema SaaS multi-tenant.
"""
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Optional
from uuid import UUID, uuid4


@dataclass
class Tenant:
    """
    Entidad de dominio: Tenant.
    Representa una inmobiliaria/cliente del sistema.
    
    Multi-tenant: Cada tenant tiene su propio número de WhatsApp
    y su propio knowledge base en Qdrant.
    """
    id: UUID = field(default_factory=uuid4)
    name: str = ""
    
    # WhatsApp (Meta Business API)
    whatsapp_phone_number_id: str = ""  # ID único de Meta
    whatsapp_display_number: str = ""   # +573001234567
    
    # Configuración de negocio
    business_hours_start: str = "08:00"
    business_hours_end: str = "18:00"
    timezone: str = "America/Bogota"
    language: str = "es"  # es, en
    
    # Configuración de IA
    enable_auto_response: bool = True
    escalate_after_messages: int = 10  # Escalar después de N mensajes sin resolver
    
    # Billing
    is_active: bool = True
    plan: str = "free"  # free, starter, pro, enterprise
    monthly_message_limit: int = 1000
    
    # Metadata
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    
    def is_within_business_hours(self, current_time: datetime) -> bool:
        """
        Verifica si está dentro del horario laboral.
        TODO: Implementar lógica con timezone
        """
        # Por ahora, siempre retorna True (24/7)
        return True
    
    def should_escalate(self, message_count: int) -> bool:
        """Verifica si debe escalar a humano"""
        return message_count >= self.escalate_after_messages
    
    def can_send_message(self, messages_sent_this_month: int) -> bool:
        """Verifica si puede enviar más mensajes según su plan"""
        return messages_sent_this_month < self.monthly_message_limit
    
    def __repr__(self) -> str:
        return f"<Tenant id={self.id} name='{self.name}' phone={self.whatsapp_display_number}>"
    
    def __str__(self) -> str:
        return f"Tenant({self.name})"
