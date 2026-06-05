"""
Index Documents Use Case.
Procesa y sube documentos a Qdrant para RAG.
"""
from typing import List, Dict
from uuid import UUID, uuid4
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.interfaces.vector_store_service import VectorStoreServiceInterface
from app.infrastructure.ai.openai_embeddings_adapter import OpenAIEmbeddingsAdapter
from app.infrastructure.vector_store.document_processor import DocumentProcessor
from app.infrastructure.database.repositories.tenant_repository import TenantRepository
from app.utils.logger import log


class IndexDocumentsUseCase:
    """Indexa documentos en Qdrant para un tenant específico."""
    
    def __init__(
        self,
        db: AsyncSession,
        vector_store: VectorStoreServiceInterface,
        embeddings: OpenAIEmbeddingsAdapter
    ):
        self.db = db
        self.vector_store = vector_store
        self.embeddings = embeddings
        self.tenant_repo = TenantRepository(db)
    
    async def execute(
        self,
        tenant_id: UUID,
        file_content: bytes,
        filename: str,
        collection_type: str = "properties",
        extra_metadata: Dict = None
    ) -> Dict:
        """Procesa y indexa un documento."""
        try:
            log.info(f"📄 Indexando documento: {filename} para tenant {tenant_id}")
            
            # Verificar tenant
            tenant = await self.tenant_repo.get_by_id(tenant_id)
            if not tenant:
                raise ValueError(f"Tenant {tenant_id} not found")
            
            # Verificar extensión soportada
            if not DocumentProcessor.is_supported(filename):
                raise ValueError(f"File type not supported: {filename}")
            
            # Nombre de colección
            collection_name = f"tenant_{tenant_id}_{collection_type}"
            
            # Crear colección si no existe
            await self.vector_store.create_collection(
                collection_name=collection_name,
                vector_size=self.embeddings.get_dimension()
            )
            
            # Procesar documento
            log.info(f"📋 Procesando documento: {filename}")
            metadata = extra_metadata or {}
            metadata["filename"] = filename
            metadata["tenant_id"] = str(tenant_id)
            metadata["collection_type"] = collection_type
            
            chunks = await DocumentProcessor.process_file(
                file_content=file_content,
                filename=filename,
                metadata=metadata
            )
            
            log.info(f"✂️  Documento dividido en {len(chunks)} chunks")
            
            # Generar embeddings
            log.info(f"🔤 Generando embeddings...")
            texts = [chunk["text"] for chunk in chunks]
            embeddings = await self.embeddings.generate_embeddings_batch(texts)
            
            # Preparar documentos para Qdrant con UUIDs
            documents = []
            for i, (chunk, embedding) in enumerate(zip(chunks, embeddings)):
                # ✅ USAR UUID EN LUGAR DE STRING
                doc_id = str(uuid4())
                documents.append({
                    "id": doc_id,
                    "text": chunk["text"],
                    "vector": embedding,
                    "metadata": chunk["metadata"]
                })
            
            # Insertar en Qdrant
            log.info(f"💾 Insertando {len(documents)} documentos en Qdrant...")
            count = await self.vector_store.upsert_documents(
                collection_name=collection_name,
                documents=documents
            )
            
            log.success(f"✅ {count} documentos indexados en {collection_name}")
            
            return {
                "success": True,
                "collection_name": collection_name,
                "documents_indexed": count,
                "chunks": len(chunks),
                "message": f"Successfully indexed {filename}"
            }
        
        except Exception as e:
            log.error(f"❌ Error indexando documento: {e}")
            return {
                "success": False,
                "error": str(e),
                "message": f"Failed to index {filename}"
            }
