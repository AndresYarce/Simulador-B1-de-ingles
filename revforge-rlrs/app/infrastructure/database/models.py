"""
Modelos SQLAlchemy para Supabase (PostgreSQL).
Multi-tenant con aislamiento por tenant_id.
"""
from sqlalchemy import Column, String, Integer, Float, Boolean, DateTime, Text, ForeignKey, JSON
from sqlalchemy.ext.declarative import declarative_base
from datetime import datetime, timezone
import uuid

Base = declarative_base()


class Tenant(Base):
    """Tenant (Inmobiliaria/Cliente)"""
    __tablename__ = "tenants"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column(String(255), nullable=False)
    
    # WhatsApp
    whatsapp_phone_number_id = Column(String(50), unique=True, nullable=False, index=True)
    whatsapp_display_number = Column(String(20))
    
    # Business config
    business_hours_start = Column(String(5), default="08:00")
    business_hours_end = Column(String(5), default="18:00")
    timezone = Column(String(50), default="America/Bogota")
    language = Column(String(2), default="es")
    
    # AI config
    enable_auto_response = Column(Boolean, default=True)
    escalate_after_messages = Column(Integer, default=10)
    
    # Billing
    is_active = Column(Boolean, default=True)
    plan = Column(String(20), default="free")
    monthly_message_limit = Column(Integer, default=1000)
    
    # Metadata
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))


class Lead(Base):
    """Lead (Prospecto inmobiliario)"""
    __tablename__ = "leads"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String(36), ForeignKey("tenants.id"), nullable=False, index=True)
    
    # Identificación
    whatsapp_phone = Column(String(20), nullable=False, index=True)
    name = Column(String(255))
    email = Column(String(255))
    
    # Estado
    status = Column(String(20), default="new")
    score = Column(Integer, default=0)
    
    # Información comercial
    operation_type = Column(String(20))
    city = Column(String(100))  # ✨ NUEVO: Persistencia de ciudad
    budget_min = Column(Float)
    budget_max = Column(Float)
    preferred_zone = Column(String(255))
    bedrooms = Column(Integer)
    bathrooms = Column(Integer)
    property_type = Column(String(50))
    urgency = Column(String(20))
    
    # Metadata
    source = Column(String(50), default="whatsapp")
    notes = Column(Text)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
    last_interaction_at = Column(DateTime(timezone=True))


class Conversation(Base):
    """Conversación con un lead"""
    __tablename__ = "conversations"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    lead_id = Column(String(36), ForeignKey("leads.id"), nullable=False, index=True)
    tenant_id = Column(String(36), ForeignKey("tenants.id"), nullable=False, index=True)
    
    # Estado
    is_active = Column(Boolean, default=True)
    escalated_to_human = Column(Boolean, default=False)
    escalation_reason = Column(Text)
    
    # Métricas
    total_messages = Column(Integer, default=0)
    total_user_messages = Column(Integer, default=0)
    total_assistant_messages = Column(Integer, default=0)
    total_tokens_used = Column(Integer, default=0)
    total_cost_usd = Column(Float, default=0.0)
    
    # Timestamps
    started_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    last_message_at = Column(DateTime(timezone=True))
    ended_at = Column(DateTime(timezone=True))


class Message(Base):
    """Mensaje individual"""
    __tablename__ = "messages"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    conversation_id = Column(String(36), ForeignKey("conversations.id"), nullable=False, index=True)
    
    # Contenido
    role = Column(String(20), nullable=False)
    content = Column(Text, nullable=False)
    message_type = Column(String(20), default="text")
    
    # Audio
    audio_url = Column(String(500))
    audio_duration_seconds = Column(Float)
    transcription_confidence = Column(Float)
    
    # Metadata de IA
    tokens_used = Column(Integer)
    cost_usd = Column(Float)
    model_used = Column(String(50))
    intent_detected = Column(String(50))
    
    # Timestamp
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))


class Appointment(Base):
    """Cita/Visita inmobiliaria agendada"""
    __tablename__ = "appointments"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    lead_id = Column(String(36), ForeignKey("leads.id"), nullable=False, index=True)
    tenant_id = Column(String(36), ForeignKey("tenants.id"), nullable=False, index=True)
    conversation_id = Column(String(36), ForeignKey("conversations.id"), nullable=True)
    
    # Detalles de la cita
    appointment_date = Column(String(10), nullable=False)  # YYYY-MM-DD
    appointment_time = Column(String(5), nullable=False)   # HH:MM
    property_reference = Column(String(255))
    
    # Estado
    status = Column(String(20), default="scheduled")  # scheduled, confirmed, cancelled, completed, reminded
    
    # Metadata
    notes = Column(Text)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))


class MeteringLog(Base):
    """Log de metering para facturación"""
    __tablename__ = "metering_logs"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String(36), ForeignKey("tenants.id"), nullable=False, index=True)
    
    # Tipo de uso
    service_type = Column(String(20), nullable=False)  # llm, stt, storage
    
    # Detalles
    tokens_input = Column(Integer)
    tokens_output = Column(Integer)
    audio_seconds = Column(Float)
    storage_mb = Column(Float)
    
    # Costo
    cost_usd = Column(Float, nullable=False)
    
    # Metadata
    model_used = Column(String(50))
    extra_metadata = Column(JSON)  # ✅ CAMBIADO de "metadata" a "extra_metadata"
    
    # Timestamp
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True)
