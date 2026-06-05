"""
Script directo para indexar propiedades en Qdrant.
No depende del servidor web.
"""
import asyncio
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import json
from uuid import uuid4

from app.core.dependencies_vector import get_vector_store_service, get_embeddings_service
from app.utils.logger import log


async def index_properties():
    log.info("🚀 Indexando propiedades de prueba en Qdrant...")
    
    # Servicios
    vector_store = get_vector_store_service()
    embeddings = get_embeddings_service()
    
    # Tenant ID (de la DB local)
    tenant_id = "cb2134ce-92fd-46ba-afb9-1f0e950c0f7f"
    collection_name = f"tenant_{tenant_id}_properties"
    
    # Leer propiedades
    with open("test_documents/propiedades_disponibles.json", "r", encoding="utf-8") as f:
        properties = json.load(f)
    
    log.info(f"📄 {len(properties)} propiedades encontradas")
    
    # Crear colección
    await vector_store.create_collection(collection_name)
    
    # Preparar documentos
    documents = []
    texts = []
    
    for prop in properties:
        # Texto enriquecido para embeddings
        text = f"""
Propiedad: {prop['nombre']}
Tipo: {prop['tipo']}
Ubicación: {prop['ubicacion']}, {prop['direccion']}
Ciudad: {prop['ubicacion']}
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
Administración mensual: {prop['administracion_mensual']}
""".strip()
        
        texts.append(text)
        
        documents.append({
            "id": str(uuid4()),
            "text": text,
            "metadata": {
                "property_id": prop["id"],
                "nombre": prop["nombre"],
                "ciudad": prop["ubicacion"],
                "city": prop["ubicacion"],  # Para filtro RAG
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
    
    # Preparar para Qdrant
    for doc, vector in zip(documents, vectors):
        doc["vector"] = vector
    
    # Insertar
    log.info(f"💾 Insertando {len(documents)} documentos en {collection_name}...")
    count = await vector_store.upsert_documents(collection_name, documents)
    
    log.success(f"✅ {count} propiedades indexadas en Qdrant!")
    
    # Verificar
    info = await vector_store.get_collection_info(collection_name)
    log.info(f"📊 Colección: {info}")
    
    # Test de búsqueda
    log.info("🔍 Probando búsqueda...")
    query = "apartamento 3 habitaciones Pereira"
    query_vector = await embeddings.generate_embedding(query)
    
    results = await vector_store.search(
        collection_name=collection_name,
        query_vector=query_vector,
        limit=3,
        score_threshold=0.3,
        filters=None
    )
    
    log.info(f"🔍 Resultados para '{query}': {len(results)}")
    for i, r in enumerate(results, 1):
        log.info(f"  {i}. {r['text'][:80]}... (score: {r['score']:.3f})")


if __name__ == "__main__":
    asyncio.run(index_properties())
