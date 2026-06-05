"""
Retrieval Node - Búsqueda RAG usando Qdrant.
"""
from app.application.workflows.state import ConversationState
from app.core.dependencies_vector import get_vector_store_service, get_embeddings_service
from app.utils.logger import log
from uuid import UUID


async def retrieve_context(state: ConversationState) -> ConversationState:
    """
    Búsqueda en RAG usando Qdrant.
    Busca información relevante según la intención y datos del lead.
    """
    log.info("🔍 Retrieval Node - Buscando en RAG...")
    
    # =====================================================
    # SKIP RAG: Si la ciudad no está confirmada, no buscar
    # =====================================================
    if state.get("skip_rag", False):
        log.info("⏭️ Saltando RAG - Ciudad no confirmada")
        return {
            **state,
            "rag_context": [],
            "no_results": True
        }
    
    # Obtener servicios
    vector_store = get_vector_store_service()
    embeddings = get_embeddings_service()
    
    # Extraer info del state
    tenant_id = UUID(state.get("tenant_id"))
    intent = state.get("intent", "consulta_general")
    messages = state.get("messages", [])
    
    # Obtener último mensaje del usuario
    user_message = ""
    for msg in reversed(messages):
        if isinstance(msg, dict) and msg.get("role") == "user":
            user_message = msg.get("content", "")
            break
        elif hasattr(msg, "type") and msg.type == "human":
            user_message = msg.content
            break
    
    # Construir query SIMPLE con contexto del lead
    query_parts = [user_message]
    
    # FILTRO ESTRICTO por ciudad (CRÍTICO)
    if state.get("city"):
        query_parts.append(f"ciudad {state['city']}")
    
    if state.get("budget_min"):
        # Convertir a millones para búsqueda más natural
        budget_millions = int(state['budget_min'] / 1_000_000)
        query_parts.append(f"{budget_millions} millones")
    
    if state.get("preferred_zone"):
        query_parts.append(f"zona {state['preferred_zone']}")
    
    if state.get("bedrooms"):
        query_parts.append(f"{state['bedrooms']} habitaciones")
    
    if state.get("operation_type"):
        query_parts.append(state['operation_type'])
    
    query = " ".join(query_parts)
    
    log.info(f"🔎 Query: {query[:80]}...")
    
    # SIEMPRE buscar en properties para inmuebles
    collection_type = "properties"
    
    try:
        # Generar embedding
        query_vector = await embeddings.generate_embedding(query)
        
        # Búsqueda en Qdrant
        collection_name = f"tenant_{tenant_id}_{collection_type}"
        
        # Construir filtros de metadata si hay ciudad
        city = state.get("city")
        metadata_filters = None
        if city:
            metadata_filters = {"city": city}
            log.info(f"🏙️ Filtrando por ciudad: {city}")
        
        results = await vector_store.search(
            collection_name=collection_name,
            query_vector=query_vector,
            limit=5,
            score_threshold=0.3,
            filters=metadata_filters
        )
        
        # Formatear contexto
        rag_context = [result["text"] for result in results]
        
        # =====================================================
        # FALLBACK: Si hay ciudad pero 0 resultados con filtro,
        # puede ser que los datos no tengan metadata de ciudad.
        # Reintentar SIN filtro y usar filtrado semántico.
        # =====================================================
        if city and len(rag_context) == 0:
            log.warning(f"⚠️ Sin resultados con filtro ciudad={city}, reintentando sin filtro...")
            
            results = await vector_store.search(
                collection_name=collection_name,
                query_vector=query_vector,
                limit=5,
                score_threshold=0.3,
                filters=None  # Sin filtro
            )
            rag_context = [result["text"] for result in results]
            
            # Filtrar semánticamente por ciudad en el texto
            filtered_context = []
            for ctx in rag_context:
                ctx_lower = ctx.lower()
                # Si el texto menciona la ciudad, incluirlo
                if city.lower() in ctx_lower:
                    filtered_context.append(ctx)
            
            # Si encontramos resultados filtrados, usarlos
            if filtered_context:
                log.info(f"✅ Filtro semántico encontró {len(filtered_context)} resultados en {city}")
                rag_context = filtered_context
            else:
                # No hay nada para esa ciudad
                log.warning(f"⚠️ No hay propiedades en {city}")
                rag_context = []
        
        # Detectar si no hay resultados para la ciudad específica
        no_results_for_city = (city and len(rag_context) == 0)
        
        if no_results_for_city:
            log.warning(f"⚠️ No hay propiedades en {city}")
        else:
            log.success(f"✅ Encontrados {len(rag_context)} resultados RAG")
        
        return {
            **state,
            "rag_context": rag_context,
            "no_results_for_city": no_results_for_city
        }
    
    except Exception as e:
        error_str = str(e)
        
        # Si es error de índice, reintentar sin filtro
        if "Index required" in error_str and state.get("city"):
            log.warning("⚠️ Índice de ciudad no existe, buscando sin filtro...")
            try:
                results = await vector_store.search(
                    collection_name=f"tenant_{tenant_id}_{collection_type}",
                    query_vector=query_vector,
                    limit=5,
                    score_threshold=0.3,
                    filters=None
                )
                rag_context = [result["text"] for result in results]
                return {
                    **state,
                    "rag_context": rag_context,
                    "no_results_for_city": False
                }
            except Exception as e2:
                log.error(f"❌ Error en fallback: {e2}")
        
        log.warning(f"⚠️  Error en RAG: {e}")
        return {
            **state,
            "rag_context": [],
            "no_results_for_city": state.get("city") is not None
        }


