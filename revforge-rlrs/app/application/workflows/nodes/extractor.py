"""
Extractor Node - Extrae información del lead usando LLM.
Actualiza campos del estado según lo que el usuario menciona.
"""
from typing import Dict
from datetime import datetime, timezone, timedelta
from app.domain.interfaces.llm_service import LLMServiceInterface
from app.application.workflows.state import ConversationState
from app.utils.logger import log
import json


async def extract_lead_info(
    state: ConversationState,
    llm_service: LLMServiceInterface
) -> Dict:
    """
    Extrae información del lead del último mensaje.
    PRESERVA datos existentes del state.
    """
    log.info("🔍 Extractor Node - Extrayendo información del lead...")
    
    # Obtener último mensaje del usuario
    messages = state.get("messages", [])
    user_messages = [
        msg for msg in messages
        if (hasattr(msg, "type") and msg.type == "human") or
           (isinstance(msg, dict) and msg.get("role") == "user")
    ]
    
    if not user_messages:
        return {}
    
    last_user_msg = user_messages[-1]
    if hasattr(last_user_msg, "content"):
        content = last_user_msg.content
    else:
        content = last_user_msg.get("content", "")
    
    # Fecha actual para conversiones
    today = datetime.now(timezone.utc)
    today_str = today.strftime("%Y-%m-%d")
    tomorrow_str = (today + timedelta(days=1)).strftime("%Y-%m-%d")
    day_after_str = (today + timedelta(days=2)).strftime("%Y-%m-%d")
    
    # Prompt de extracción
    extraction_prompt = f"""
Eres un asistente que extrae información de leads inmobiliarios.

Del siguiente mensaje del usuario, extrae SOLO la información que mencione explícitamente:

Mensaje: "{content}"

Responde ÚNICAMENTE con un JSON válido con estos campos (si el usuario los menciona):
{{
  "operation_type": "venta" o "arriendo" o null,
  "budget_min": número en millones (solo número, sin texto) o null,
  "budget_max": número en millones o null,
  "city": "ciudad mencionada (Pereira, Manizales, Armenia, Chinchiná, etc.)" o null,
  "preferred_zone": "zona o barrio dentro de la ciudad" o null,
  "bedrooms": número o null,
  "bathrooms": número o null,
  "urgency": "inmediata" o "1-3_meses" o "3-6_meses" o "explorando" o null,
  "appointment_date": "YYYY-MM-DD si menciona fecha de visita (ej: 2024-05-25)" o null,
  "appointment_time": "HH:MM en formato 24h si menciona hora (ej: 15:30)" o null
}}

REGLAS CRÍTICAS DE FECHA Y HORA:
- Hoy es {today_str}.
- Si el usuario dice "mañana", la fecha es "{tomorrow_str}".
- Si el usuario dice "pasado mañana", la fecha es "{day_after_str}".
- Si el usuario dice "hoy", la fecha es "{today_str}".
- Si el usuario dice un día de la semana (ej: "el lunes"), calcula la fecha exacta a partir de hoy ({today_str}).
- Si dice "a las 3 PM" o "3 de la tarde", la hora es "15:00".
- Si dice "a las 10 AM" o "10 de la mañana", la hora es "10:00".
- Siempre convierte AM/PM a formato 24h.
- Si no menciona fecha ni hora, pon null en ambos.

OTRAS REGLAS:
- Si el usuario dice "comprar", operation_type es "venta"
- Si dice "200 millones" o "200M", budget_min es 200
- Si dice "200 a 250 millones", budget_min es 200 y budget_max es 250
- Si menciona mes específico (ej: "febrero"), urgency es "inmediata"
- Responde SOLO el JSON, sin texto adicional
"""
    
    try:
        # Llamar al LLM
        response = await llm_service.generate_response(
            messages=[{"role": "user", "content": extraction_prompt}],
            max_tokens=200,
            temperature=0.1
        )
        
        # Parsear JSON
        content_response = response["content"].strip()
        if content_response.startswith("```"):
            content_response = content_response.split("```")[1]
            if content_response.startswith("json"):
                content_response = content_response[4:]
        
        extracted = json.loads(content_response)
        
        # =====================================================
        # PRESERVAR VALORES EXISTENTES - CRÍTICO
        # =====================================================
        result = {}
        
        # Campos string - usar nuevo SI existe, sino mantener existente
        for field in ["operation_type", "city", "preferred_zone", "urgency"]:
            if extracted.get(field):
                result[field] = extracted[field]
            elif state.get(field):
                result[field] = state[field]
        
        # Budget
        if extracted.get("budget_min") is not None:
            result["budget_min"] = float(extracted["budget_min"]) * 1_000_000
        elif state.get("budget_min"):
            result["budget_min"] = state["budget_min"]
        
        if extracted.get("budget_max") is not None:
            result["budget_max"] = float(extracted["budget_max"]) * 1_000_000
        elif state.get("budget_max"):
            result["budget_max"] = state["budget_max"]
        
        # Habitaciones
        if extracted.get("bedrooms") is not None:
            result["bedrooms"] = int(extracted["bedrooms"])
        elif state.get("bedrooms"):
            result["bedrooms"] = state["bedrooms"]
        
        if extracted.get("bathrooms") is not None:
            result["bathrooms"] = int(extracted["bathrooms"])
        elif state.get("bathrooms"):
            result["bathrooms"] = state["bathrooms"]
        
        # Fecha y hora de cita
        if extracted.get("appointment_date") is not None:
            result["appointment_date"] = str(extracted["appointment_date"])
        elif state.get("appointment_date"):
            result["appointment_date"] = state["appointment_date"]
        
        if extracted.get("appointment_time") is not None:
            result["appointment_time"] = str(extracted["appointment_time"])
        elif state.get("appointment_time"):
            result["appointment_time"] = state["appointment_time"]
        
        # Ciudad confirmada
        if result.get("city"):
            result["city_confirmed"] = True
        elif state.get("city"):
            result["city"] = state["city"]
            result["city_confirmed"] = state.get("city_confirmed", True)
        
        # Métricas
        result["tokens_used"] = state.get("tokens_used", 0) + response["tokens_used"]
        result["cost_usd"] = state.get("cost_usd", 0.0) + response["cost_usd"]
        
        # Log detallado
        new_fields = [k for k in result if extracted.get(k)]
        preserved_fields = [k for k in result if k not in new_fields and k not in ["tokens_used", "cost_usd"]]
        
        log.info(f"  📝 Extraído NUEVO: {new_fields}")
        log.info(f"  💾 PRESERVADO: {preserved_fields}")
        log.success(f"✅ Total campos en result: {len(result)}")
        
        return result
    
    except Exception as e:
        log.error(f"❌ Error extrayendo información: {e}")
        # Preservar estado existente completo en caso de error
        return {
            "city": state.get("city"),
            "city_confirmed": state.get("city_confirmed", False),
            "bedrooms": state.get("bedrooms"),
            "budget_min": state.get("budget_min"),
            "preferred_zone": state.get("preferred_zone"),
            "operation_type": state.get("operation_type"),
            "urgency": state.get("urgency"),
        }
