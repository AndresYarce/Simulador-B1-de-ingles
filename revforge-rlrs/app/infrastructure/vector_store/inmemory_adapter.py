"""
In-Memory Vector Store con OpenAI Embeddings.
Alternativa local a Qdrant para desarrollo y testing.
Usa numpy + cosine similarity. No requiere servicios externos.
"""
from typing import List, Dict, Optional
import numpy as np
from app.domain.interfaces.vector_store_service import VectorStoreServiceInterface
from app.core.exceptions import VectorStoreError
from app.utils.logger import log


class InMemoryVectorStore(VectorStoreServiceInterface):
    """Vector Store en memoria usando numpy + cosine similarity."""
    
    def __init__(self):
        self.collections: Dict[str, Dict] = {}  # name -> {ids, vectors, texts, metadata}
        log.info("🧠 InMemory Vector Store initialized")
    
    async def create_collection(self, collection_name: str, vector_size: int = None) -> bool:
        """Crea colección en memoria."""
        if collection_name not in self.collections:
            self.collections[collection_name] = {
                "ids": [],
                "vectors": [],
                "texts": [],
                "metadata": []
            }
            log.info(f"📦 Colección creada en memoria: {collection_name}")
        return True
    
    async def upsert_documents(self, collection_name: str, documents: List[Dict]) -> int:
        """Inserta documentos en la colección en memoria."""
        if collection_name not in self.collections:
            await self.create_collection(collection_name)
        
        coll = self.collections[collection_name]
        count = 0
        
        for doc in documents:
            coll["ids"].append(doc["id"])
            coll["vectors"].append(np.array(doc["vector"], dtype=np.float32))
            coll["texts"].append(doc["text"])
            coll["metadata"].append(doc.get("metadata", {}))
            count += 1
        
        log.success(f"✅ {count} documentos insertados en memoria ({collection_name})")
        return count
    
    async def search(
        self,
        collection_name: str,
        query_vector: List[float],
        limit: int = 5,
        score_threshold: float = 0.7,
        filters: Optional[Dict] = None
    ) -> List[Dict]:
        """Búsqueda por similitud de coseno en memoria."""
        if collection_name not in self.collections:
            log.warning(f"⚠️ Colección no existe: {collection_name}")
            return []
        
        coll = self.collections[collection_name]
        if not coll["vectors"]:
            return []
        
        # Convertir query a numpy
        query = np.array(query_vector, dtype=np.float32)
        
        # Calcular similitud de coseno con todos los vectores
        vectors = np.array(coll["vectors"])
        
        # Cosine similarity = dot(A, B) / (||A|| * ||B||)
        query_norm = np.linalg.norm(query)
        if query_norm == 0:
            return []
        
        vector_norms = np.linalg.norm(vectors, axis=1)
        # Evitar división por cero
        vector_norms[vector_norms == 0] = 1e-10
        
        similarities = np.dot(vectors, query) / (vector_norms * query_norm)
        
        # Aplicar filtros si existen
        indices = list(range(len(similarities)))
        if filters:
            filtered_indices = []
            for idx in indices:
                meta = coll["metadata"][idx]
                match = True
                for key, value in filters.items():
                    if meta.get(key) != value:
                        match = False
                        break
                if match:
                    filtered_indices.append(idx)
            indices = filtered_indices
        
        # Filtrar por threshold y ordenar
        results = []
        for idx in indices:
            score = float(similarities[idx])
            if score >= score_threshold:
                results.append({
                    "id": coll["ids"][idx],
                    "text": coll["texts"][idx],
                    "score": score,
                    "metadata": coll["metadata"][idx]
                })
        
        # Ordenar por score descendente y limitar
        results.sort(key=lambda x: x["score"], reverse=True)
        results = results[:limit]
        
        log.info(f"🔍 Encontrados {len(results)} resultados en memoria ({collection_name})")
        return results
    
    async def delete_documents(self, collection_name: str, document_ids: List[str]) -> bool:
        if collection_name not in self.collections:
            return False
        coll = self.collections[collection_name]
        indices_to_remove = [i for i, doc_id in enumerate(coll["ids"]) if doc_id in document_ids]
        for idx in reversed(indices_to_remove):
            coll["ids"].pop(idx)
            coll["vectors"].pop(idx)
            coll["texts"].pop(idx)
            coll["metadata"].pop(idx)
        return True
    
    async def delete_collection(self, collection_name: str) -> bool:
        if collection_name in self.collections:
            del self.collections[collection_name]
            log.success(f"🗑️ Colección eliminada: {collection_name}")
            return True
        return False
    
    async def get_collection_info(self, collection_name: str) -> Dict:
        if collection_name not in self.collections:
            return {}
        coll = self.collections[collection_name]
        return {
            "name": collection_name,
            "vectors_count": len(coll["vectors"]),
            "points_count": len(coll["vectors"]),
            "status": "green"
        }
