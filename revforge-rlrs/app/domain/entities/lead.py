"""
Entidad Lead (Prospecto inmobiliario).
Representa un cliente potencial que interactúa vía WhatsApp.
"""
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Optional
from uuid import UUID, uuid4
from enum import Enum


class LeadStatus(str, Enum):
    """Estados posibles de un lead en el pipeline"""
    NEW = "new"                          # Recién llegado
    IN_CONVERSATION = "in_conversation"  # En conversación con IA
    QUALIFIED_HOT = "qualified_hot"      # Caliente (score 80-100)
    QUALIFIED_WARM = "qualified_warm"    # Tibio (score 50-79)
    QUALIFIED_COLD = "qualified_cold"    # Frío (score 0-49)
    ESCALATED = "escalated"              # Escalado a humano
    CLOSED_WON = "closed_won"            # Venta cerrada
    CLOSED_LOST = "closed_lost"          # Perdido
    INACTIVE = "inactive"                # Inactivo (>7 días sin responder)


class OperationType(str, Enum):
    """Tipo de operación inmobiliaria"""
    VENTA = "venta"
    ARRIENDO = "arriendo"
    AMBOS = "ambos"
    UNKNOWN = "unknown"


@dataclass
class Lead:
    """
    Entidad de dominio: Lead.
    Representa un prospecto inmobiliario.
    """
    id: UUID = field(default_factory=uuid4)
    tenant_id: UUID = field(default_factory=uuid4)
    
    # Identificación
    whatsapp_phone: str = ""  # 573001234567 (sin +)
    name: Optional[str] = None
    email: Optional[str] = None
    
    # Estado
    status: LeadStatus = LeadStatus.NEW
    score: int = 0  # 0-100
    
    # Información comercial (capturada por IA)
    operation_type: OperationType = OperationType.UNKNOWN
    budget_min: Optional[float] = None
    budget_max: Optional[float] = None
    preferred_zone: Optional[str] = None
    bedrooms: Optional[int] = None
    bathrooms: Optional[int] = None
    property_type: Optional[str] = None  # apartamento, casa, lote
    urgency: Optional[str] = None  # inmediata, 1-3_meses, 3-6_meses, explorando
    
    # Metadata
    source: str = "whatsapp"
    notes: Optional[str] = None
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    last_interaction_at: Optional[datetime] = None
    
    def classify_by_score(self) -> LeadStatus:
        """Clasifica temperatura según score"""
        if self.score >= 80:
            return LeadStatus.QUALIFIED_HOT
        elif self.score >= 50:
            return LeadStatus.QUALIFIED_WARM
        else:
            return LeadStatus.QUALIFIED_COLD
    
    def update_score(self, new_score: int):
        """
        Actualiza score y reclasifica.
        Score se mantiene en rango 0-100.
        """
        self.score = max(0, min(100, new_score))  # Clamp entre 0-100
        self.status = self.classify_by_score()
        self.updated_at = datetime.now(timezone.utc)
    
    def increment_score(self, points: int):
        """Incrementa score (usado cuando lead da información valiosa)"""
        self.update_score(self.score + points)
    
    def decrement_score(self, points: int):
        """Decrementa score (usado cuando lead es evasivo o da info negativa)"""
        self.update_score(self.score - points)
    
    def has_complete_info(self) -> bool:
        """Verifica si tiene toda la información necesaria para calificar"""
        required_fields = [
            self.operation_type != OperationType.UNKNOWN,
            self.budget_min is not None,
            self.preferred_zone is not None,
            self.urgency is not None
        ]
        return all(required_fields)
    
    def get_missing_info(self) -> list[str]:
        """Retorna lista de información faltante"""
        missing = []
        if self.operation_type == OperationType.UNKNOWN:
            missing.append("operation_type")
        if self.budget_min is None:
            missing.append("budget")
        if self.preferred_zone is None:
            missing.append("zone")
        if self.urgency is None:
            missing.append("urgency")
        return missing
    
    def mark_interaction(self):
        """Marca que hubo una interacción (resetea inactividad)"""
        self.last_interaction_at = datetime.now(timezone.utc)
        self.updated_at = datetime.now(timezone.utc)
    
    def is_inactive(self, days_threshold: int = 7) -> bool:
        """Verifica si está inactivo (sin interacciones por X días)"""
        if not self.last_interaction_at:
            return False
        
        days_since_last = (datetime.now(timezone.utc) - self.last_interaction_at).days
        return days_since_last >= days_threshold
    
    def __repr__(self) -> str:
        return f"<Lead id={self.id} phone={self.whatsapp_phone} score={self.score} status={self.status.value}>"
    
    def __str__(self) -> str:
        name = self.name or self.whatsapp_phone
        return f"Lead({name}, score={self.score})"
