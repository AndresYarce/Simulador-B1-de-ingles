"""
Response Node - Sistema Premium de Respuestas Conversacionales
Genera respuestas con personalidad de agente inmobiliario senior.
AHORA CON MEMORIA REAL: Incluye historial completo en el prompt al LLM.
"""
from app.domain.interfaces.llm_service import LLMServiceInterface
from app.application.workflows.state import ConversationState
from app.application.workflows.prompts import AGENT_PERSONALITY
from app.utils.logger import log


def _get_msg_content(msg):
    """Extrae contenido de un mensaje (dict o objeto LangChain)"""
    if isinstance(msg, dict):
        return msg.get("content", "")
    return msg.content if hasattr(msg, "content") else str(msg)


def _get_msg_role(msg):
    """Extrae rol de un mensaje"""
    if isinstance(msg, dict):
        return msg.get("role", "user")
    if hasattr(msg, "type"):
        return "user" if msg.type == "human" else "assistant" if msg.type == "ai" else "system"
    return "user"


async def generate_response(state: ConversationState, llm_service: LLMServiceInterface) -> ConversationState:
    log.info("💬 Response Node - Generando respuesta con MEMORIA REAL...")
    
    messages = state.get("messages", [])
    rag_context = state.get("rag_context", [])
    
    # CRÍTICO: Si no hay resultados para la ciudad, ignorar cualquier rag_context
    if state.get("no_results_for_city", False):
        rag_context = []
        log.info("🚫 No results for city - clearing rag_context")
    
    # ============================================
    # EXTRAER CONTEXTO
    # ============================================
    
    current_message = _get_msg_content(messages[-1]) if messages else ""
    current_lower = current_message.lower().strip()
    
    # Extraer nombre del cliente
    user_name = None
    for msg in messages:
        content = _get_msg_content(msg)
        if "me llamo" in content.lower() or "soy" in content.lower():
            import re
            name_match = re.search(r'(?:me llamo|soy)\s+([A-ZÁÉÍÓÚ][a-záéíóú]+)', content, re.IGNORECASE)
            if name_match:
                user_name = name_match.group(1)
                break
    
    client_name = user_name or ""
    
    # ============================================
    # DETECTAR INTENCIONES ESPECIALES
    # ============================================
    
    # DETECCIÓN DE CIERRE DE CONVERSACIÓN
    closing_phrases = [
        "ok gracias", "muchas gracias", "estaré pendiente", "me avisas", "hablamos luego",
        "nos vemos", "hasta luego", "chao", "bye", "gracias por la info",
        "quedo atento", "quedo pendiente", "me contactas", "me escribes",
        "ok perfecto", "ok listo", "perfecto gracias", "listo gracias"
    ]
    is_closing = any(phrase in current_lower for phrase in closing_phrases)
    
    # DETECCIÓN: USUARIO PREGUNTA QUÉ SE HABLÓ ANTES
    memory_questions = [
        "me recuerdas", "qué te pedí", "de qué hablamos", "qué estábamos hablando",
        "qué me dijiste", "qué te dije", "resume", "resumen", "qué llevamos",
        "qué hablamos", "cuéntame qué", "qué necesito", "qué busco",
        "qué es lo que busco", "qué es lo que quiero", "qué información tengo"
    ]
    asks_for_memory = any(q in current_lower for q in memory_questions)
    
    # DETECCIÓN: USUARIO QUIERE AGENDAR CITA/VISITA
    schedule_phrases = [
        "agendar", "cita", "visita", "ver la propiedad", "ver el apartamento",
        "ver la casa", "cuando puedo ver", "me gustaría ver", "quiero visitar",
        "ir a ver", "puedo ir a ver", "puedo visitar", "agendamos", "visitar",
        "conocer la propiedad", "ver en persona", "programar una visita",
        "coordinar una visita", "pasar a ver"
    ]
    wants_to_schedule = any(phrase in current_lower for phrase in schedule_phrases)
    
    # Saludos simples
    greetings_only = ["hola", "buenas", "buenos dias", "buenas tardes", "buenas noches", 
                      "que tal", "hey", "alo", "hi"]
    is_greeting_only = current_lower in greetings_only
    
    # Pide ver todas
    asks_all_properties = any(kw in current_lower for kw in [
        "todas las opciones", "todas las propiedades", "todo lo que tengas",
        "muéstrame todas", "muéstrame todo", "ver todas", "ver todo"
    ])
    
    # Pide recomendación
    asks_recommendation = any(kw in current_lower for kw in [
        "recomiendas", "recomendarías", "cual me recomiendas", "que me conviene",
        "cual es mejor", "cual elijo", "que me aconsejas"
    ])
    
    # Busca activamente
    is_actively_searching = any(kw in current_lower for kw in [
        "busco", "quiero", "necesito", "me interesa", "estoy buscando",
        "apartamento", "casa", "propiedad", "inmueble", "comprar", "arrendar"
    ])
    
    # ============================================
    # CONSTRUIR CONTEXTO DEL LEAD
    # ============================================
    
    lead_parts = []
    if user_name:
        lead_parts.append(f"Nombre: {user_name}")
    if state.get("city"):
        lead_parts.append(f"Ciudad: {state['city']}")
    if state.get("budget_min"):
        budget_m = int(state['budget_min'] / 1_000_000)
        lead_parts.append(f"Presupuesto: {budget_m}M")
    if state.get("bedrooms"):
        lead_parts.append(f"Habitaciones: {state['bedrooms']}")
    if state.get("preferred_zone"):
        lead_parts.append(f"Zona: {state['preferred_zone']}")
    if state.get("operation_type"):
        lead_parts.append(f"Operación: {state['operation_type']}")
    
    lead_info = " | ".join(lead_parts) if lead_parts else "Sin información del cliente aún"
    
    # ============================================
    # CONSTRUIR HISTORIAL COMPLETO PARA EL LLM
    # ============================================
    
    # Tomar hasta 15 mensajes para no exceder context window
    recent_messages = messages[-15:] if len(messages) > 15 else messages
    
    # Historial como texto para el system prompt
    history_lines = []
    for msg in recent_messages[:-1]:  # Todos excepto el último (que es el actual)
        role_label = "CLIENTE" if _get_msg_role(msg) == "user" else "SOFÍA"
        content = _get_msg_content(msg)
        if content and len(content) < 300:
            history_lines.append(f"{role_label}: {content}")
    
    history_text = "\n".join(history_lines[-10:]) if history_lines else "Primera interacción"
    
    # Ciudad
    city = state.get("city", "")
    
    # Propiedades formateadas
    if rag_context:
        properties_text = "\n\n".join([f"Propiedad {i+1}:\n{prop}" for i, prop in enumerate(rag_context[:5])])
        num_props = min(5, len(rag_context))
    else:
        properties_text = "No hay propiedades disponibles"
        num_props = 0
    
    # Flags
    no_results_for_city = state.get("no_results_for_city", False)
    skip_rag = state.get("skip_rag", False)
    is_greeting_only_state = state.get("is_greeting_only", False)
    
    # ============================================
    # SELECCIONAR PROMPT SEGÚN SITUACIÓN
    # ============================================
    
    # CASO ESPECIAL 1: Usuario pregunta qué se habló antes
    if asks_for_memory:
        system_prompt = f"""{AGENT_PERSONALITY}

SITUACIÓN: El cliente te pregunta qué se habló anteriormente o qué había pedido.

INFO DEL CLIENTE ACTUAL:
{lead_info}

HISTORIAL COMPLETO DE LA CONVERSACIÓN:
{history_text}

TAREA - SER MEMORIOSA Y CONCRETA:
1. Revisa el historial y resume BREVEMENTE lo que el cliente ha estado buscando.
2. Menciona la ciudad que dijo, presupuesto si lo mencionó, habitaciones, etc.
3. Si te pidió que le avisaras cuando tuvieras algo en una ciudad, recuérdale eso.
4. Si dijo "estaré pendiente", reconoce que quedaron en eso.

EJEMPLOS DE BUENAS RESPUESTAS:
- "Claro! Estás buscando un apartamento en Pereira con 3 habitaciones. Quedamos en que te aviso cuando tengamos opciones en Manizales. ¿Algo más en lo que pueda ayudarte?"
- "Me pediste opciones en Pereira. Viste el Apartamento Vista Panorámica ($280M) y el Penthouse ($580M). También quedaste pendiente por si llega algo en Manizales."

REGLAS:
- NO inventes cosas que no dijo.
- Sé natural, como recordando una conversación con un amigo.
- Máximo 4 líneas.
"""

    # CASO ESPECIAL 2: Agendamiento - PASO 2 primero (si ya tiene ambos datos)
    has_appt_date = state.get("appointment_date")
    has_appt_time = state.get("appointment_time")
    
    if has_appt_date and has_appt_time:
        appt_date = state['appointment_date']
        appt_time = state['appointment_time']
        
        # Si hay propiedades en el contexto, usar la primera como referencia
        propiedad_ref = ""
        if rag_context:
            first_prop = rag_context[0]
            lines = [l.strip() for l in first_prop.split('\n') if l.strip()]
            if lines:
                propiedad_ref = f" '{lines[0]}'"
        
        system_prompt = f"""{AGENT_PERSONALITY}

SITUACIÓN: Confirmar cita agendada{propiedad_ref}.

INFO DEL CLIENTE:
{lead_info}

CITA AGENDADA (datos exactos del sistema):
- Fecha: {appt_date}
- Hora: {appt_time}

HISTORIAL:
{history_text}

MENSAJE: "{current_message}"

TAREA - CONFIRMAR CITA Y CERRAR CONVERSACIÓN:
1. Confirma la cita con entusiasmo.
2. Explica que un consultor de RevForgeOps le escribirá por WhatsApp en las horas cercanas al día previsto para recordarle la cita y confirmar los últimos detalles.
3. Cierra la conversación de forma cálida. No ofrezcas más propiedades.

REGLAS CRÍTICAS:
- Usa EXACTAMENTE la fecha "{appt_date}" y la hora "{appt_time}". NO las cambies, NO las traduzcas a meses, NO las redondees.
- NO des datos de contacto externos.
- NO digas que llame a nadie.
- Tú eres Sofía de RevForgeOps; un consultor le escribirá para recordarle.
- Máximo 4 líneas.
- Despídete como Sofía.

EJEMPLO:
"Perfecto, queda agendada tu visita para el {appt_date} a las {appt_time}. Un consultor de RevForgeOps te escribirá unas horas antes para recordarte la cita. ¡Nos vemos pronto!"
"""

    # CASO ESPECIAL 2b: Agendamiento PASO 1 - El usuario quiere agendar pero falta fecha u hora
    elif wants_to_schedule:
        # Si hay propiedades en el contexto, usar la primera como referencia
        propiedad_ref = ""
        if rag_context:
            first_prop = rag_context[0]
            lines = [l.strip() for l in first_prop.split('\n') if l.strip()]
            if lines:
                propiedad_ref = f" '{lines[0]}'"
        
        # Determinar qué falta para personalizar la pregunta
        if has_appt_date and not has_appt_time:
            missing_text = f"Ya tengo que quieres el {has_appt_date}. Solo falta la hora. Pregunta a qué hora le conviene (formato 24h, ej: 15:30)."
        elif has_appt_time and not has_appt_date:
            missing_text = f"Ya tengo que quieres a las {has_appt_time}. Solo falta el día. Pregunta qué día le gustaría."
        else:
            missing_text = "Pregunta qué día le gustaría agendar la visita y a qué hora le conviene (formato 24h, ej: 15:30)."
        
        system_prompt = f"""{AGENT_PERSONALITY}

SITUACIÓN: El cliente quiere agendar una visita{propiedad_ref}.

INFO DEL CLIENTE:
{lead_info}

HISTORIAL:
{history_text}

MENSAJE: "{current_message}"

TAREA - PREGUNTAR LO QUE FALTA PARA LA VISITA:
1. Agradece el interés con entusiasmo genuino.
2. {missing_text}
3. Sé breve y directa.

REGLAS:
- NO des datos de contacto externos.
- NO digas que llame a nadie.
- Tú eres quien agenda aquí.
- Máximo 3 líneas.
- Despídete como Sofía.

EJEMPLOS:
- "Genial, me alegra que quieras verlo. ¿Qué día te queda bien para la visita? Y a qué hora prefieres?"
- "Perfecto, ¿a qué hora te queda mejor el {has_appt_date}?"
- "Listo, ¿qué día prefieres para la visita a las {has_appt_time}?"
"""

    # CASO ESPECIAL 3: Cierre de conversación
    elif is_closing:
        system_prompt = f"""{AGENT_PERSONALITY}

SITUACIÓN: El cliente está cerrando la conversación o diciendo que queda pendiente.

INFO DEL CLIENTE:
{lead_info}

HISTORIAL RECIENTE:
{history_text}

MENSAJE ACTUAL: "{current_message}"

TAREA - DESPEDIDA CÁLIDA Y PROFESIONAL:
1. Agradece amablemente.
2. Si quedó pendiente algo (ej: avisarle cuando llegue algo en una ciudad), confírmaselo.
3. Invítalo a contactarte cuando quiera.
4. Despídete como Sofía.

REGLAS:
- NO menciones propiedades nuevamente.
- NO intentes vender más.
- Sé cálida pero breve.
- Máximo 3 líneas.

EJEMPLO:
"Perfecto! Quedamos en que te aviso cuando tengamos opciones en Manizales. Gracias por escribirme, que tengas un buen día."
"""

    # CASO 3: Solo saludo
    elif is_greeting_only_state and not is_actively_searching:
        system_prompt = f"""{AGENT_PERSONALITY}
SITUACIÓN: El cliente acaba de saludar. 

HISTORIAL:
{history_text}

MENSAJE: "{current_message}"

TAREA:
- Saluda cálidamente como Sofía
- Si es una conversación que ya lleva varios mensajes, reconoce que vuelve y pregunta en qué puedes seguir ayudando
- Si es primera vez, pregunta en qué puedes ayudarle
- NO ofrezcas propiedades aún ni pidas datos técnicos
- Máximo 2 líneas
"""

    # CASO 4: Falta ciudad
    elif state.get("next_action") == "clarify_city" or skip_rag:
        greeting_instruction = "Saluda primero y luego" if is_greeting_only or "hola" in current_lower else "Reconoce lo que mencionó y"
        
        system_prompt = f"""{AGENT_PERSONALITY}

SITUACIÓN: El cliente tiene una intención de búsqueda pero falta la ciudad.

INFO DEL CLIENTE:
{lead_info}

HISTORIAL:
{history_text}

MENSAJE ACTUAL: "{current_message}"

TAREA:
1. {greeting_instruction} pregunta la ciudad de forma natural y cálida.
2. Explica que necesitas la ciudad para mostrarle las mejores opciones.

REGLAS:
- NO ofrezcas propiedades
- NO asumas ninguna ciudad
- Máximo 3 líneas
"""

    # CASO 5: Ciudad confirmada pero NO hay propiedades
    elif no_results_for_city and city:
        system_prompt = f"""{AGENT_PERSONALITY}

SITUACIÓN: El cliente busca en {city} pero NO tenemos propiedades allí.

INFO DEL CLIENTE:
{lead_info}

HISTORIAL:
{history_text}

MENSAJE: "{current_message}"

TAREA - SER HONESTA Y OFRECER ALTERNATIVAS:
1. Reconoce que entendiste que busca en {city}.
2. Dile profesionalmente que por el momento no tienes opciones allí.
3. Ofrece avisarle cuando llegue algo nuevo o buscar en ciudades cercanas si él lo desea.
4. Pregunta qué prefiere hacer.

REGLAS:
- NUNCA muestres propiedades de otra ciudad sin avisar primero.
- Sé empática, no robótica.
- Máximo 4 líneas.
"""

    # CASO 6: Busca activamente Y hay propiedades
    elif is_actively_searching and rag_context:
        system_prompt = f"""{AGENT_PERSONALITY}

SITUACIÓN: Cliente busca activamente y tenemos {num_props} opciones en {city}.

INFO DEL CLIENTE:
{lead_info}

PROPIEDADES EN {city.upper()}:
{properties_text}

HISTORIAL:
{history_text}

MENSAJE: "{current_message}"

TAREA - PRESENTAR OPCIONES:
1. Confirma ciudad y criterios brevemente
2. Muestra las propiedades de forma atractiva:
   - Formato: 🏠 **Nombre** - $PrecioM | Xhab | Zona | ✨ Característica top
3. Pregunta cuál le llama la atención

REGLAS:
- Máximo 3 propiedades inicialmente
- Destaca una característica única de cada una
- 8-10 líneas máximo
"""

    # CASO 7: Pide todas las opciones
    elif asks_all_properties and rag_context:
        system_prompt = f"""{AGENT_PERSONALITY}

SITUACIÓN: Cliente pide ver TODAS las opciones.

PROPIEDADES DISPONIBLES ({len(rag_context)}):
{properties_text}

TAREA:
1. Lista TODAS las propiedades ahora
2. Formato compacto: Nombre - Precio - Hab - Zona
3. Al final pregunta cuál le interesa

Máximo 12 líneas.
"""

    # CASO 8: Pide recomendación
    elif asks_recommendation and rag_context:
        system_prompt = f"""{AGENT_PERSONALITY}

SITUACIÓN: Cliente pide tu recomendación experta.

INFO DEL CLIENTE:
{lead_info}

PROPIEDADES:
{properties_text}

TAREA:
1. Elige UNA propiedad principal basándote en sus criterios
2. Da 2-3 razones específicas de por qué la recomiendas
3. Menciona 1 alternativa
4. Pregunta qué piensa

Máximo 6 líneas.
"""

    # CASO 9: Tiene RAG pero no busca activamente  
    elif rag_context:
        system_prompt = f"""{AGENT_PERSONALITY}

HISTORIAL:
{history_text}

MENSAJE: "{current_message}"

PROPIEDADES DISPONIBLES:
{properties_text}

TAREA:
- Responde naturalmente al mensaje
- Si parece interesado, menciona las opciones
- Si no, solo conversa amablemente

Máximo 4 líneas.
"""

    # CASO 10: Sin propiedades y sin ciudad
    else:
        system_prompt = f"""{AGENT_PERSONALITY}

SITUACIÓN: Necesitas más información del cliente.

INFO DEL CLIENTE:
{lead_info}

HISTORIAL:
{history_text}

MENSAJE: "{current_message}"

TAREA:
- Si falta ciudad, pregúntala primero
- Si falta presupuesto/habitaciones, pregunta UNO a la vez
- Sé conversacional, no interrogadora

Máximo 3 líneas.
"""
    
    # ============================================
    # GENERAR RESPUESTA CON HISTORIAL COMPLETO
    # ============================================
    
    try:
        # Construir lista de mensajes para el LLM
        # Incluir el system prompt + historial completo
        llm_messages = [{"role": "system", "content": system_prompt}]
        
        # Agregar los últimos 10 mensajes de la conversación como contexto
        for msg in recent_messages[:-1]:  # Todos excepto el último
            role = _get_msg_role(msg)
            content = _get_msg_content(msg)
            if content and len(content) < 500:
                llm_messages.append({"role": role, "content": content})
        
        # Agregar el mensaje actual del usuario
        llm_messages.append({"role": "user", "content": current_message})
        
        log.info(f"📝 Enviando {len(llm_messages)} mensajes al LLM (incluye {len(llm_messages)-2} de historial)")
        
        response = await llm_service.generate_response(
            messages=llm_messages,
            temperature=0.75,
            max_tokens=500
        )
        
        response_text = response["content"]
        tokens = state.get("tokens_used", 0) + response.get("tokens_used", 0)
        cost = state.get("cost_usd", 0.0) + response.get("cost_usd", 0.0)
        
        updated_messages = messages + [{"role": "assistant", "content": response_text}]
        
        log.success(f"✅ Respuesta con memoria ({len(response_text)} chars)")
        
        return {
            **state, 
            "messages": updated_messages, 
            "tokens_used": tokens,
            "cost_usd": cost
        }
    
    except Exception as e:
        log.error(f"❌ Error: {e}")
        fallback = "Disculpa, tuve un inconveniente técnico. ¿Podrías repetirme? 🙏"
        updated_messages = messages + [{"role": "assistant", "content": fallback}]
        return {**state, "messages": updated_messages}
