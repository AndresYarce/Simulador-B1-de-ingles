"""
Search Documents Use Case.
Búsqueda semántica en Qdrant.
"""
from typing import List, Dict, Optional
from uuid import UUID

from app.domain.interfaces.vector_store_service import VectorStoreServiceInterface
from app.infrastructure.ai.openai_embeddings_adapter import OpenAIEmbeddingsAdapter
from app.utils.logger import log


class SearchDocumentsUseCase:
    """
    Búsqueda semántica en documentos indexados.
    """
    
    def __init__(
        self,
        vector_store: VectorStoreServiceInterface,
        embeddings: OpenAIEmbeddingsAdapter
    ):
        self.vector_store = vector_store
        self.embeddings = embeddings
    
    async def execute(
        self,
        tenant_id: UUID,
        query: str,
        collection_type: str = "properties",
        limit: int = 5,
        score_threshold: float = 0.7,
        filters: Optional[Dict] = None
    ) -> List[Dict]:
        """
        Búsqueda semántica.
        
        Args:
            tenant_id: ID del tenant
            query: Consulta en lenguaje natural
            collection_type: Tipo de colección
            limit: Máximo de resultados
            score_threshold: Umbral de similitud
            filters: Filtros adicionales (ej: precio, zona)
        
        Returns:
            Lista de resultados con texto, score y metadata
        """
        try:
            log.info(f"🔍 Buscando: '{query}' en tenant {tenant_id}")
            
            # Nombre de colección
            collection_name = f"tenant_{tenant_id}_{collection_type}"
            
            # Generar embedding de la query
            query_embedding = await self.embeddings.generate_embedding(query)
            
            # Búsqueda en Qdrant
            results = await self.vector_store.search(
                collection_name=collection_name,
                query_vector=query_embedding,
                limit=limit,
                score_threshold=score_threshold,
                filters=filters
            )
            
            log.success(f"✅ {len(results)} resultados encontrados")
            
            return results
        
        except Exception as e:
            log.error(f"❌ Error en búsqueda: {e}")
            return []
