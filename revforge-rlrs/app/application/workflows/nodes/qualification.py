"""
Qualification Node - Valida información del lead.
Determina qué datos faltan y si el lead está calificado.
"""
from typing import Dict, List
from app.application.workflows.state import ConversationState
from app.utils.logger import log


def qualify_lead(state: ConversationState) -> Dict:
    """
    Califica al lead y determina información faltante.
    """
    log.info("📊 Qualification Node - Calificando lead...")
    
    intent = state.get("intent")
    city = state.get("city")
    city_confirmed = state.get("city_confirmed", False)
    
    # =====================================================
    # LÓGICA DE SALUDO (ANTI-MOLESTIA)
    # Si el usuario solo saluda, NO pedir ciudad aún.
    # =====================================================
    messages = state.get("messages", [])
    last_msg_content = ""
    if messages:
        last_msg = messages[-1]
        last_msg_content = getattr(last_msg, "content", str(last_msg)).lower().strip()
    
    is_greeting = last_msg_content in ["hola", "buenas", "buenos dias", "buenas tardes", "hey", "saludos"]
    
    # Si es solo un saludo, IR DIRECTO A RESPUESTA (sin pedir ciudad)
    if is_greeting and intent == "consulta_general":
        log.info("👋 Es un saludo - saltando validaciones agresivas")
        return {
            "next_action": "respond",
            "is_greeting_only": True,
            "skip_rag": True,
            "lead_score": state.get("lead_score", 0),
            "is_qualified": False
        }

    # =====================================================
    # PRE-RAG GATE: Ciudad DEBE estar confirmada antes de RAG
    # SOLO si la intención es de negocio (venta/arriendo)
    # =====================================================
    if intent in ["venta", "arriendo"]:
        if not city or not city_confirmed:
            log.warning(f"⚠️ PRE-RAG GATE: Ciudad requerida para intención '{intent}'")
            return {
                "next_action": "clarify_city",
                "missing_info": ["city"],
                "skip_rag": True,
                "lead_score": state.get("lead_score", 0),
                "is_qualified": False
            }
    
    # Si no es venta/arriendo y no hay ciudad, no forzamos aclaración
    if not city and intent not in ["venta", "arriendo"]:
        return {
            "next_action": "respond",
            "skip_rag": True,
            "lead_score": state.get("lead_score", 0),
            "is_qualified": False
        }

    # Campos requeridos (si llegamos aquí es porque ya hay ciudad o no es crítico)
    required_fields = {
        "operation_type": state.get("operation_type"),
        "budget_min": state.get("budget_min"),
        "preferred_zone": state.get("preferred_zone"),
        "urgency": state.get("urgency")
    }
    
    # Determinar qué falta
    missing_info: List[str] = []
    for field, value in required_fields.items():
        if value is None:
            missing_info.append(field)
    
    # Calcular score
    base_score = state.get("lead_score", 0)
    info_score = (4 - len(missing_info)) * 20
    
    intent_score = 0
    if intent in ["venta", "arriendo"]:
        intent_score = 20
    
    lead_score = min(100, base_score + info_score + intent_score)
    is_qualified = len(missing_info) == 0
    
    # Determinar próxima acción
    if is_qualified:
        next_action = "respond"
    elif intent in ["venta", "arriendo"] and len(missing_info) > 0:
        next_action = "ask_question"
    else:
        next_action = "respond"
    
    return {
        "lead_score": lead_score,
        "missing_info": missing_info,
        "is_qualified": is_qualified,
        "next_action": next_action,
        "skip_rag": not city_confirmed
    }

