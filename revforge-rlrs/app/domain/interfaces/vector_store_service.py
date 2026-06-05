"""
Vector Store Service Interface.
Define contrato para servicios de almacenamiento vectorial (Qdrant, Pinecone, etc.)
"""
from abc import ABC, abstractmethod
from typing import List, Dict, Optional
from uuid import UUID


class VectorStoreServiceInterface(ABC):
    """Interface para Vector Stores"""
    
    @abstractmethod
    async def create_collection(
        self,
        collection_name: str,
        vector_size: int = 1536
    ) -> bool:
        """Crea una colección nueva"""
        pass
    
    @abstractmethod
    async def upsert_documents(
        self,
        collection_name: str,
        documents: List[Dict]
    ) -> int:
        """
        Inserta/actualiza documentos en la colección.
        
        Args:
            collection_name: Nombre de la colección
            documents: Lista de docs con {id, text, metadata, vector}
        
        Returns:
            Cantidad de documentos insertados
        """
        pass
    
    @abstractmethod
    async def search(
        self,
        collection_name: str,
        query_vector: List[float],
        limit: int = 5,
        score_threshold: float = 0.7,
        filters: Optional[Dict] = None
    ) -> List[Dict]:
        """
        Búsqueda semántica.
        
        Returns:
            Lista de {id, text, metadata, score}
        """
        pass
    
    @abstractmethod
    async def delete_documents(
        self,
        collection_name: str,
        document_ids: List[str]
    ) -> bool:
        """Elimina documentos por ID"""
        pass
    
    @abstractmethod
    async def delete_collection(
        self,
        collection_name: str
    ) -> bool:
        """Elimina colección completa"""
        pass
    
    @abstractmethod
    async def get_collection_info(
        self,
        collection_name: str
    ) -> Dict:
        """Obtiene info de la colección (count, etc.)"""
        pass
