"""
Entidad Conversation (Conversación con un lead).
Incluye entidad Message para mensajes individuales.
"""
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import List, Optional, Literal
from uuid import UUID, uuid4


@dataclass
class Message:
    """
    Mensaje individual dentro de una conversación.
    Puede ser de usuario, asistente o sistema.
    """
    id: UUID = field(default_factory=uuid4)
    conversation_id: UUID = field(default_factory=uuid4)
    
    # Contenido
    role: Literal["user", "assistant", "system"] = "user"
    content: str = ""
    message_type: Literal["text", "audio", "image"] = "text"
    
    # Audio (si aplica)
    audio_url: Optional[str] = None
    audio_duration_seconds: Optional[float] = None
    transcription_confidence: Optional[float] = None
    
    # Metadata de IA (si es respuesta de asistente)
    tokens_used: Optional[int] = None
    cost_usd: Optional[float] = None
    model_used: Optional[str] = None
    intent_detected: Optional[str] = None  # venta, arriendo, consulta, queja
    
    # Timestamps
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    
    def is_from_user(self) -> bool:
        """Verifica si el mensaje es del usuario"""
        return self.role == "user"
    
    def is_from_assistant(self) -> bool:
        """Verifica si el mensaje es del asistente"""
        return self.role == "assistant"
    
    def is_audio(self) -> bool:
        """Verifica si es un mensaje de audio"""
        return self.message_type == "audio"
    
    def to_llm_format(self) -> dict:
        """
        Convierte a formato para LLM (OpenAI/Anthropic).
        Formato: {"role": "user", "content": "..."}
        """
        return {
            "role": self.role,
            "content": self.content
        }
    
    def __repr__(self) -> str:
        content_preview = self.content[:50] + "..." if len(self.content) > 50 else self.content
        return f"<Message id={self.id} role={self.role} content='{content_preview}'>"


@dataclass
class Conversation:
    """
    Entidad de dominio: Conversation.
    Representa una conversación completa con un lead.
    """
    id: UUID = field(default_factory=uuid4)
    lead_id: UUID = field(default_factory=uuid4)
    tenant_id: UUID = field(default_factory=uuid4)
    
    # Estado
    is_active: bool = True
    escalated_to_human: bool = False
    escalation_reason: Optional[str] = None
    
    # Mensajes
    messages: List[Message] = field(default_factory=list)
    
    # Métricas
    total_messages: int = 0
    total_user_messages: int = 0
    total_assistant_messages: int = 0
    total_tokens_used: int = 0
    total_cost_usd: float = 0.0
    
    # Timestamps
    started_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    last_message_at: Optional[datetime] = None
    ended_at: Optional[datetime] = None
    
    def add_message(self, message: Message):
        """
        Agrega un mensaje y actualiza métricas.
        """
        self.messages.append(message)
        self.total_messages += 1
        
        if message.is_from_user():
            self.total_user_messages += 1
        elif message.is_from_assistant():
            self.total_assistant_messages += 1
        
        if message.tokens_used:
            self.total_tokens_used += message.tokens_used
        
        if message.cost_usd:
            self.total_cost_usd += message.cost_usd
        
        self.last_message_at = datetime.now(timezone.utc)
    
    def get_recent_messages(self, last_n: int = 10) -> List[Message]:
        """
        Obtiene los últimos N mensajes para contexto.
        Usado para construir el contexto del LLM.
        """
        return self.messages[-last_n:] if len(self.messages) > last_n else self.messages
    
    def get_messages_for_llm(self, last_n: int = 10) -> List[dict]:
        """
        Obtiene mensajes en formato LLM.
        Retorna: [{"role": "user", "content": "..."}, ...]
        """
        recent = self.get_recent_messages(last_n)
        return [msg.to_llm_format() for msg in recent]
    
    def escalate(self, reason: str):
        """Escala conversación a humano"""
        self.escalated_to_human = True
        self.escalation_reason = reason
        self.is_active = False  # Pausar IA hasta que humano tome control
    
    def should_escalate(self, threshold_messages: int = 10) -> bool:
        """
        Verifica si debe escalar a humano.
        Criterios: Muchos mensajes sin resolver, baja confianza, etc.
        """
        # Criterio 1: Demasiados mensajes sin cerrar
        if self.total_messages >= threshold_messages and self.is_active:
            return True
        
        # Criterio 2: Ya fue escalada manualmente
        if self.escalated_to_human:
            return True
        
        return False
    
    def end_conversation(self):
        """Finaliza conversación"""
        self.is_active = False
        self.ended_at = datetime.now(timezone.utc)
    
    def get_duration_minutes(self) -> Optional[float]:
        """Calcula duración de la conversación en minutos"""
        if not self.last_message_at:
            return None
        
        duration = (self.last_message_at - self.started_at).total_seconds() / 60
        return round(duration, 2)
    
    def __repr__(self) -> str:
        return (
            f"<Conversation id={self.id} lead_id={self.lead_id} "
            f"messages={self.total_messages} active={self.is_active}>"
        )
    
    def __str__(self) -> str:
        return f"Conversation({self.total_messages} messages, ${self.total_cost_usd:.4f})"
