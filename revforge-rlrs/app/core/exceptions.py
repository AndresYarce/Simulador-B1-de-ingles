"""
Sistema de excepciones personalizado para R-LRS.
Jerarquía clara para manejo de errores por capa.
"""


class RLRSException(Exception):
    """
    Excepción base del sistema.
    Todas las excepciones custom heredan de aquí.
    """
    def __init__(self, message: str, code: str = "RLRS_ERROR", details: dict = None):
        self.message = message
        self.code = code
        self.details = details or {}
        super().__init__(self.message)
    
    def to_dict(self) -> dict:
        """Serializa excepción para logs o respuestas API"""
        return {
            "error": self.code,
            "message": self.message,
            "details": self.details
        }


# ============================================
# DOMAIN EXCEPTIONS
# ============================================

class DomainException(RLRSException):
    """Excepciones de lógica de dominio"""
    pass


class InvalidLeadDataException(DomainException):
    """Datos de lead inválidos"""
    def __init__(self, field: str, message: str):
        super().__init__(
            message=f"Invalid lead data in field '{field}': {message}",
            code="INVALID_LEAD_DATA",
            details={"field": field}
        )


class TenantNotFoundException(DomainException):
    """Tenant no encontrado"""
    def __init__(self, identifier: str, identifier_type: str = "id"):
        super().__init__(
            message=f"Tenant not found: {identifier_type}={identifier}",
            code="TENANT_NOT_FOUND",
            details={"identifier": identifier, "type": identifier_type}
        )


class LeadNotFoundException(DomainException):
    """Lead no encontrado"""
    def __init__(self, lead_id: str):
        super().__init__(
            message=f"Lead not found: {lead_id}",
            code="LEAD_NOT_FOUND",
            details={"lead_id": lead_id}
        )


class ConversationNotFoundException(DomainException):
    """Conversación no encontrada"""
    def __init__(self, conversation_id: str):
        super().__init__(
            message=f"Conversation not found: {conversation_id}",
            code="CONVERSATION_NOT_FOUND",
            details={"conversation_id": conversation_id}
        )


# ============================================
# INFRASTRUCTURE EXCEPTIONS
# ============================================

class InfrastructureException(RLRSException):
    """Excepciones de capa de infraestructura"""
    pass


class WhatsAppAPIError(InfrastructureException):
    """Error al comunicarse con WhatsApp API"""
    def __init__(self, message: str, status_code: int = None):
        super().__init__(
            message=f"WhatsApp API error: {message}",
            code="WHATSAPP_API_ERROR",
            details={"status_code": status_code} if status_code else {}
        )


class STTError(InfrastructureException):
    """Error en transcripción de audio"""
    def __init__(self, message: str, audio_duration: float = None):
        super().__init__(
            message=f"STT error: {message}",
            code="STT_ERROR",
            details={"audio_duration": audio_duration} if audio_duration else {}
        )


class RAGError(InfrastructureException):
    """Error en sistema RAG (Qdrant)"""
    def __init__(self, message: str, query: str = None):
        super().__init__(
            message=f"RAG error: {message}",
            code="RAG_ERROR",
            details={"query": query} if query else {}
        )


class LLMError(InfrastructureException):
    """Error en generación LLM"""
    def __init__(self, message: str, provider: str = "unknown", model: str = None):
        super().__init__(
            message=f"LLM error [{provider}]: {message}",
            code="LLM_ERROR",
            details={"provider": provider, "model": model}
        )


class DatabaseError(InfrastructureException):
    """Error en base de datos"""
    def __init__(self, message: str, operation: str = None):
        super().__init__(
            message=f"Database error: {message}",
            code="DATABASE_ERROR",
            details={"operation": operation} if operation else {}
        )


class StorageError(InfrastructureException):
    """Error en almacenamiento (R2)"""
    def __init__(self, message: str, file_key: str = None):
        super().__init__(
            message=f"Storage error: {message}",
            code="STORAGE_ERROR",
            details={"file_key": file_key} if file_key else {}
        )


class CacheError(InfrastructureException):
    """Error en cache (Redis)"""
    def __init__(self, message: str, key: str = None):
        super().__init__(
            message=f"Cache error: {message}",
            code="CACHE_ERROR",
            details={"key": key} if key else {}
        )


# ============================================
# APPLICATION EXCEPTIONS
# ============================================

class ApplicationException(RLRSException):
    """Excepciones de capa de aplicación"""
    pass


class WorkflowExecutionError(ApplicationException):
    """Error en ejecución de workflow (LangGraph)"""
    def __init__(self, message: str, node: str = None):
        super().__init__(
            message=f"Workflow execution error: {message}",
            code="WORKFLOW_ERROR",
            details={"node": node} if node else {}
        )


class ValidationException(ApplicationException):
    """Error de validación de datos"""
    def __init__(self, field: str, message: str):
        super().__init__(
            message=f"Validation error in '{field}': {message}",
            code="VALIDATION_ERROR",
            details={"field": field}
        )


class MeteringException(ApplicationException):
    """Error en sistema de metering"""
    def __init__(self, message: str, tenant_id: str = None):
        super().__init__(
            message=f"Metering error: {message}",
            code="METERING_ERROR",
            details={"tenant_id": tenant_id} if tenant_id else {}
        )


# ============================================
# PRESENTATION EXCEPTIONS
# ============================================

class PresentationException(RLRSException):
    """Excepciones de capa de presentación"""
    pass


class WebhookValidationError(PresentationException):
    """Error validando webhook de WhatsApp"""
    def __init__(self, message: str):
        super().__init__(
            message=f"Webhook validation error: {message}",
            code="WEBHOOK_VALIDATION_ERROR"
        )


class UnauthorizedError(PresentationException):
    """Error de autenticación"""
    def __init__(self, message: str = "Unauthorized"):
        super().__init__(
            message=message,
            code="UNAUTHORIZED"
        )


class VectorStoreError(Exception):
    """Error relacionado con Vector Store (Qdrant, etc.)"""
    def __init__(self, message: str, provider: str = "unknown"):
        self.message = message
        self.provider = provider
        super().__init__(self.message)
