"""
Dependencies para Vector Store y Embeddings.
"""
from functools import lru_cache
from app.domain.interfaces.vector_store_service import VectorStoreServiceInterface
from app.infrastructure.vector_store.inmemory_adapter import InMemoryVectorStore
from app.infrastructure.ai.openai_embeddings_adapter import OpenAIEmbeddingsAdapter
from app.core.config import settings
from app.utils.logger import log


# Instancia global del vector store en memoria
_inmemory_vector_store = None

@lru_cache()
def get_vector_store_service() -> VectorStoreServiceInterface:
    """Retorna Vector Store Service (In-Memory para desarrollo local)"""
    global _inmemory_vector_store
    if _inmemory_vector_store is None:
        log.info("🔌 Initializing Vector Store Service (In-Memory)")
        _inmemory_vector_store = InMemoryVectorStore()
    return _inmemory_vector_store


@lru_cache()
def get_embeddings_service() -> OpenAIEmbeddingsAdapter:
    """Retorna Embeddings Service (OpenAI)"""
    log.info("🔌 Initializing Embeddings Service (OpenAI)")
    
    return OpenAIEmbeddingsAdapter(
        api_key=settings.openai_api_key,
        model="text-embedding-3-small"
    )


async def init_vector_store(tenant_id: str):
    """
    Precarga propiedades de prueba en el vector store en memoria.
    Se llama al iniciar el servidor.
    """
    import json
    from uuid import uuid4
    from pathlib import Path
    
    log.info("🚀 Precargando propiedades en vector store...")
    
    vector_store = get_vector_store_service()
    embeddings = get_embeddings_service()
    
    collection_name = f"tenant_{tenant_id}_properties"
    
    # Verificar si ya está cargado
    info = await vector_store.get_collection_info(collection_name)
    if info.get("points_count", 0) > 0:
        log.info(f"📦 Colección {collection_name} ya tiene datos, saltando precarga")
        return
    
    # Leer propiedades
    props_file = Path("test_documents/propiedades_disponibles.json")
    if not props_file.exists():
        log.warning(f"⚠️ Archivo no encontrado: {props_file}")
        return
    
    with open(props_file, "r", encoding="utf-8") as f:
        properties = json.load(f)
    
    log.info(f"📄 {len(properties)} propiedades encontradas")
    
    # Crear colección
    await vector_store.create_collection(collection_name)
    
    # Preparar documentos
    documents = []
    texts = []
    
    for prop in properties:
        text = f"""Propiedad: {prop['nombre']}
Tipo: {prop['tipo']}
Ciudad: {prop['ubicacion']}
Zona: {prop['ubicacion']}
Precio: {prop['precio']} {prop['moneda']}
Habitaciones: {prop['habitaciones']}
Baños: {prop['banos']}
Área: {prop['area_m2']} m²
Parqueaderos: {prop['parqueaderos']}
Piso: {prop['piso']}
Estrato: {prop['estrato']}
Estado: {prop['estado']}
Descripción: {prop['descripcion']}
Características: {', '.join(prop['caracteristicas'])}
Administración mensual: {prop['administracion_mensual']}"""
        
        texts.append(text)
        documents.append({
            "id": str(uuid4()),
            "text": text,
            "metadata": {
                "property_id": prop["id"],
                "nombre": prop["nombre"],
                "ciudad": prop["ubicacion"],
                "city": prop["ubicacion"],
                "precio": prop["precio"],
                "habitaciones": prop["habitaciones"],
                "banos": prop["banos"],
                "area_m2": prop["area_m2"],
                "tipo": prop["tipo"],
                "zona": prop["ubicacion"]
            }
        })
    
    # Generar embeddings
    log.info("🔤 Generando embeddings...")
    vectors = await embeddings.generate_embeddings_batch(texts)
    
    for doc, vector in zip(documents, vectors):
        doc["vector"] = vector
    
    # Insertar
    count = await vector_store.upsert_documents(collection_name, documents)
    log.success(f"✅ {count} propiedades precargadas en memoria!")
    
    # Test de búsqueda
    test_query = "apartamento 3 habitaciones Pereira"
    query_vector = await embeddings.generate_embedding(test_query)
    results = await vector_store.search(
        collection_name=collection_name,
        query_vector=query_vector,
        limit=3,
        score_threshold=0.3
    )
    log.info(f"🔍 Test RAG: '{test_query}' → {len(results)} resultados")
