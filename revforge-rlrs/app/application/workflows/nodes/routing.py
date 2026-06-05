"""
Router Node - Clasifica intención del mensaje.
Primer nodo del grafo que decide qué camino tomar.
"""
from typing import Dict
from app.domain.interfaces.llm_service import LLMServiceInterface
from app.application.workflows.state import ConversationState
from app.utils.logger import log


def _extract_message_content(message) -> str:
    """Helper: Extrae contenido de mensaje (dict o objeto LangChain)"""
    if isinstance(message, dict):
        return message.get("content", "")
    # Si es objeto LangChain (HumanMessage, AIMessage)
    return getattr(message, "content", str(message))


async def route_message(
    state: ConversationState,
    llm_service: LLMServiceInterface
) -> Dict:
    """
    Clasifica la intención del mensaje del usuario.
    
    Intenciones posibles:
    - venta: Quiere comprar
    - arriendo: Quiere arrendar
    - consulta_general: Pregunta sobre servicios
    - queja: Tiene problema/queja
    
    Args:
        state: Estado actual del grafo
        llm_service: Servicio LLM (inyectado)
    
    Returns:
        Dict con actualizaciones al estado
    """
    log.info("🔀 Router Node - Clasificando intención...")
    
    # Obtener último mensaje del usuario (maneja dict y objetos)
    last_message = _extract_message_content(state["messages"][-1])
    
    # Prompt para clasificación
    classification_prompt = """
Eres un clasificador de intenciones para una inmobiliaria. Tu trabajo es identificar qué quiere hacer el usuario AHORA MISMO con este mensaje.

REGLAS ESTRICTAS:
- "venta": Solo cuando el usuario quiere COMPRAR una propiedad (ej: "quiero comprar", "busco para comprar")
- "arriendo": Solo cuando el usuario quiere ARRENDAR/ALQUILAR (ej: "quiero arrendar", "busco en arriendo")
- "consulta_general": Cuando el usuario busca opciones, pide ver propiedades, pregunta precios, pregunta por ciudades, o cualquier consulta que NO sea agendar ni queja (ej: "quiero ver opciones", "tienes apartamentos en Pereira?", "cuánto cuesta?")
- "agendar_cita": Solo cuando el usuario quiere AGENDAR UNA VISITA específica a una propiedad. Esto requiere que el usuario ya haya visto propiedades y ahora quiera ir a ver una en persona. NO clasifiques como agendar_cita si solo está pidiendo ver opciones o buscando propiedades. Ejemplos válidos: "quiero agendar una visita", "puedo ir a ver el apartamento?", "coordinemos una cita para verlo", "me gustaría visitar la propiedad"
- "queja": Tiene un problema o queja

Responde SOLO con la categoría, nada más.

Mensaje: "{message}"

Categoría:""".format(message=last_message)
    
    try:
        # Llamar al LLM para clasificar
        response = await llm_service.generate_response(
            messages=[{"role": "user", "content": classification_prompt}],
            max_tokens=10,
            temperature=0.1  # Baja temperatura para clasificación
        )
        
        intent = response["content"].strip().lower()
        
        # Validar que sea una intención válida
        valid_intents = ["venta", "arriendo", "consulta_general", "agendar_cita", "queja"]
        if intent not in valid_intents:
            log.warning(f"Intención desconocida: {intent}, usando 'consulta_general'")
            intent = "consulta_general"
        
        # Calcular confianza (simplificado por ahora)
        confidence = 0.9 if len(response["content"].split()) == 1 else 0.7
        
        log.success(f"✅ Intención clasificada: {intent} (confianza: {confidence:.2f})")
        
        # Actualizar métricas
        tokens_used = state.get("tokens_used", 0) + response["tokens_used"]
        cost_usd = state.get("cost_usd", 0.0) + response["cost_usd"]
        
        return {
            "intent": intent,
            "confidence": confidence,
            "tokens_used": tokens_used,
            "cost_usd": cost_usd
        }
    
    except Exception as e:
        log.error(f"❌ Error en Router Node: {e}")
        # Fallback: asumir consulta general
        return {
            "intent": "consulta_general",
            "confidence": 0.5
        }
