"""
Script para probar búsquedas en Qdrant.
"""
import asyncio
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.core.dependencies_vector import get_vector_store_service, get_embeddings_service
from app.application.use_cases.search_documents import SearchDocumentsUseCase
from app.infrastructure.database.repositories.tenant_repository import TenantRepository
from app.infrastructure.database.database import AsyncSessionLocal
from app.utils.logger import log


async def test_search():
    """Prueba búsquedas semánticas"""
    
    log.info("🔍 Probando búsquedas en Qdrant...\n")
    
    # Obtener servicios
    vector_store = get_vector_store_service()
    embeddings = get_embeddings_service()
    
    # Crear sesión
    async with AsyncSessionLocal() as db:
        tenant_repo = TenantRepository(db)
        tenant = await tenant_repo.get_default()
        
        if not tenant:
            log.error("❌ Tenant no encontrado")
            return
        
        # Use case
        use_case = SearchDocumentsUseCase(
            vector_store=vector_store,
            embeddings=embeddings
        )
        
        # Queries de prueba
        test_queries = [
            {
                "query": "Apartamento de 3 habitaciones con precio de 250 millones",
                "collection": "properties"
            },
            {
                "query": "Propiedades en el centro de Pereira",
                "collection": "properties"
            },
            {
                "query": "Penthouse de lujo con terraza",
                "collection": "properties"
            },
            {
                "query": "¿Cuánto debo tener de cuota inicial?",
                "collection": "faq"
            },
            {
                "query": "¿Qué bancos ofrecen crédito hipotecario?",
                "collection": "faq"
            },
            {
                "query": "Apartamento barato para estudiantes",
                "collection": "properties"
            }
        ]
        
        for i, test in enumerate(test_queries, 1):
            log.info(f"\n{'='*60}")
            log.info(f"🔍 BÚSQUEDA {i}: {test['query']}")
            log.info(f"📦 Colección: {test['collection']}")
            log.info(f"{'='*60}\n")
            
            results = await use_case.execute(
                tenant_id=tenant.id,
                query=test["query"],
                collection_type=test["collection"],
                limit=3,
                score_threshold=0.5
            )
            
            if results:
                log.success(f"✅ {len(results)} resultados encontrados:\n")
                
                for j, result in enumerate(results, 1):
                    log.info(f"📄 Resultado {j}:")
                    log.info(f"   Score: {result['score']:.3f}")
                    log.info(f"   Texto: {result['text'][:200]}...")
                    
                    if result.get('metadata'):
                        log.info(f"   Metadata:")
                        for key, value in result['metadata'].items():
                            if key not in ['text', 'chunk_index']:
                                log.info(f"      - {key}: {value}")
                    log.info("")
            else:
                log.warning("⚠️  No se encontraron resultados")
        
        log.success("\n✅ Pruebas de búsqueda completadas!")


if __name__ == "__main__":
    asyncio.run(test_search())
