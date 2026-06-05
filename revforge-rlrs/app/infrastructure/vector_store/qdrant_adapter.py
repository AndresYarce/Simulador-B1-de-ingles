"""
Qdrant Vector Store Adapter.
Implementa VectorStoreServiceInterface usando Qdrant Cloud.
"""
from typing import List, Dict, Optional
from uuid import UUID
from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance,
    VectorParams,
    PointStruct,
    Filter,
    FieldCondition,
    MatchValue
)

from app.domain.interfaces.vector_store_service import VectorStoreServiceInterface
from app.core.exceptions import VectorStoreError
from app.utils.logger import log


class QdrantAdapter(VectorStoreServiceInterface):
    """Implementación de Vector Store usando Qdrant"""
    
    def __init__(
        self,
        url: str,
        api_key: str,
        default_vector_size: int = 1536
    ):
        """
        Inicializa cliente Qdrant.
        
        Args:
            url: Qdrant Cloud URL
            api_key: API Key
            default_vector_size: Tamaño del vector (1536 para OpenAI embeddings)
        """
        self.client = QdrantClient(url=url, api_key=api_key)
        self.default_vector_size = default_vector_size
        
        log.info(f"🔍 Qdrant Vector Store initialized - URL: {url[:30]}...")
    
    async def create_collection(
        self,
        collection_name: str,
        vector_size: int = None
    ) -> bool:
        """Crea colección en Qdrant"""
        try:
            vector_size = vector_size or self.default_vector_size
            
            # Verificar si existe
            collections = self.client.get_collections().collections
            if any(c.name == collection_name for c in collections):
                log.info(f"📦 Colección ya existe: {collection_name}")
                return True
            
            # Crear colección
            self.client.create_collection(
                collection_name=collection_name,
                vectors_config=VectorParams(
                    size=vector_size,
                    distance=Distance.COSINE
                )
            )
            
            log.success(f"✅ Colección creada: {collection_name}")
            return True
        
        except Exception as e:
            log.error(f"❌ Error creando colección {collection_name}: {e}")
            raise VectorStoreError(
                message=f"Failed to create collection: {str(e)}",
                provider="qdrant"
            )
    
    async def upsert_documents(
        self,
        collection_name: str,
        documents: List[Dict]
    ) -> int:
        """
        Inserta documentos en Qdrant.
        
        Expected document format:
        {
            "id": "prop_123",
            "text": "Apartamento 3 habitaciones...",
            "vector": [0.1, 0.2, ...],  # 1536 dims
            "metadata": {
                "property_id": "123",
                "price": 250000000,
                "zone": "Centro",
                ...
            }
        }
        """
        try:
            points = []
            
            for doc in documents:
                point = PointStruct(
                    id=doc["id"],
                    vector=doc["vector"],
                    payload={
                        "text": doc["text"],
                        **doc.get("metadata", {})
                    }
                )
                points.append(point)
            
            # Upsert en batch
            self.client.upsert(
                collection_name=collection_name,
                points=points
            )
            
            log.success(f"✅ {len(points)} documentos insertados en {collection_name}")
            return len(points)
        
        except Exception as e:
            log.error(f"❌ Error insertando documentos: {e}")
            raise VectorStoreError(
                message=f"Failed to upsert documents: {str(e)}",
                provider="qdrant"
            )
    
    async def search(
        self,
        collection_name: str,
        query_vector: List[float],
        limit: int = 5,
        score_threshold: float = 0.7,
        filters: Optional[Dict] = None
    ) -> List[Dict]:
        """
        Búsqueda semántica en Qdrant.
        
        Args:
            filters: Dict con filtros, ej: {"zone": "Centro", "price_max": 300000000}
        """
        try:
            # Construir filtros de Qdrant
            qdrant_filter = None
            if filters:
                conditions = []
                for key, value in filters.items():
                    conditions.append(
                        FieldCondition(
                            key=key,
                            match=MatchValue(value=value)
                        )
                    )
                if conditions:
                    qdrant_filter = Filter(must=conditions)
            
            # Búsqueda
            results = self.client.search(
                collection_name=collection_name,
                query_vector=query_vector,
                limit=limit,
                score_threshold=score_threshold,
                query_filter=qdrant_filter
            )
            
            # Formatear resultados
            formatted_results = []
            for hit in results:
                formatted_results.append({
                    "id": hit.id,
                    "text": hit.payload.get("text", ""),
                    "score": hit.score,
                    "metadata": {
                        k: v for k, v in hit.payload.items()
                        if k != "text"
                    }
                })
            
            log.info(f"🔍 Encontrados {len(formatted_results)} resultados en {collection_name}")
            return formatted_results
        
        except Exception as e:
            log.error(f"❌ Error en búsqueda: {e}")
            raise VectorStoreError(
                message=f"Search failed: {str(e)}",
                provider="qdrant"
            )
    
    async def delete_documents(
        self,
        collection_name: str,
        document_ids: List[str]
    ) -> bool:
        """Elimina documentos por ID"""
        try:
            self.client.delete(
                collection_name=collection_name,
                points_selector=document_ids
            )
            
            log.success(f"🗑️  {len(document_ids)} documentos eliminados de {collection_name}")
            return True
        
        except Exception as e:
            log.error(f"❌ Error eliminando documentos: {e}")
            return False
    
    async def delete_collection(
        self,
        collection_name: str
    ) -> bool:
        """Elimina colección completa"""
        try:
            self.client.delete_collection(collection_name=collection_name)
            log.success(f"🗑️  Colección eliminada: {collection_name}")
            return True
        
        except Exception as e:
            log.error(f"❌ Error eliminando colección: {e}")
            return False
    
    async def get_collection_info(
        self,
        collection_name: str
    ) -> Dict:
        """Obtiene info de la colección"""
        try:
            info = self.client.get_collection(collection_name=collection_name)
            
            return {
                "name": collection_name,
                "vectors_count": info.vectors_count,
                "points_count": info.points_count,
                "status": info.status
            }
        
        except Exception as e:
            log.error(f"❌ Error obteniendo info: {e}")
            return {}
