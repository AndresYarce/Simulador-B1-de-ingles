"""
Estado del grafo de conversación (LangGraph State).
Define qué información se comparte entre nodos del workflow.
"""
from typing import TypedDict, Annotated, Optional, List, Dict
from uuid import UUID
from langgraph.graph import add_messages


class ConversationState(TypedDict):
    """
    Estado compartido del grafo de conversación.
    
    Este estado se pasa entre todos los nodos y persiste
    en Redis (checkpoints) para memoria conversacional.
    """
    # Identificadores
    tenant_id: str
    lead_id: str
    conversation_id: str
    phone: str
    
    # Mensajes (con add_messages para append automático)
    messages: Annotated[List[Dict[str, str]], add_messages]
    
    # Intención detectada
    intent: Optional[str]  # "venta", "arriendo", "consulta_general", "queja"
    confidence: Optional[float]  # 0.0-1.0 confianza de la clasificación
    
    # Información del lead (extraída de conversación)
    operation_type: Optional[str]  # venta, arriendo
    budget_min: Optional[float]
    budget_max: Optional[float]
    preferred_zone: Optional[str]
    city: Optional[str]  # Ciudad explícita (Pereira, Manizales, Armenia, etc.)
    city_confirmed: bool  # True cuando el usuario confirmó la ciudad
    bedrooms: Optional[int]
    urgency: Optional[str]  # inmediata, 1-3_meses, explorando
    
    # Contexto RAG
    rag_results: Optional[List[Dict]]  # Resultados de búsqueda vectorial
    rag_context: Optional[List[str]]  # Textos de propiedades encontradas
    no_results_for_city: bool  # True cuando no hay propiedades en la ciudad solicitada
    
    # Calificación
    lead_score: int  # 0-100
    missing_info: List[str]  # Campos faltantes
    is_qualified: bool
    
    # Control de flujo
    should_escalate: bool
    escalation_reason: Optional[str]
    next_action: Optional[str]  # "respond", "ask_question", "search_inventory", "escalate"
    skip_rag: bool  # True para saltar búsqueda RAG
    is_greeting_only: bool  # True cuando el mensaje es solo un saludo
    wants_to_schedule: bool  # True cuando el usuario quiere agendar una visita
    
    # Agendamiento de cita
    appointment_date: Optional[str]  # YYYY-MM-DD
    appointment_time: Optional[str]  # HH:MM
    appointment_property: Optional[str]  # Nombre de propiedad referenciada
    appointment_confirmed: bool  # True cuando la cita ya fue confirmada al usuario
    
    # Métricas
    total_messages_count: int
    tokens_used: int
    cost_usd: float
    
    # Metadata
    language: str  # "es", "en"
    timestamp: str
