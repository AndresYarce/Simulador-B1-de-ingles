"""
Documents API - Endpoints para gestión de documentos RAG.
"""
from fastapi import APIRouter, File, UploadFile, Depends, Form, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import UUID

from app.infrastructure.database.database import get_db
from app.core.dependencies_vector import get_vector_store_service, get_embeddings_service
from app.domain.interfaces.vector_store_service import VectorStoreServiceInterface
from app.infrastructure.ai.openai_embeddings_adapter import OpenAIEmbeddingsAdapter
from app.application.use_cases.index_documents import IndexDocumentsUseCase
from app.application.use_cases.search_documents import SearchDocumentsUseCase
from app.utils.logger import log


router = APIRouter(prefix="/documents", tags=["documents"])


@router.post("/upload")
async def upload_document(
    file: UploadFile = File(...),
    tenant_id: str = Form(...),
    collection_type: str = Form("properties"),
    db: AsyncSession = Depends(get_db),
    vector_store: VectorStoreServiceInterface = Depends(get_vector_store_service),
    embeddings: OpenAIEmbeddingsAdapter = Depends(get_embeddings_service)
):
    """
    Sube y indexa un documento para RAG.
    
    Args:
        file: Archivo (txt, md, pdf, docx, json, csv)
        tenant_id: UUID del tenant
        collection_type: Tipo de colección (properties, documents, faq)
    
    Returns:
        Resultado de la indexación
    """
    try:
        log.info(f"📤 Upload recibido: {file.filename}")
        
        # Leer contenido
        content = await file.read()
        
        # Ejecutar use case
        use_case = IndexDocumentsUseCase(
            db=db,
            vector_store=vector_store,
            embeddings=embeddings
        )
        
        result = await use_case.execute(
            tenant_id=UUID(tenant_id),
            file_content=content,
            filename=file.filename,
            collection_type=collection_type
        )
        
        if not result["success"]:
            raise HTTPException(status_code=400, detail=result.get("error"))
        
        return result
    
    except Exception as e:
        log.error(f"❌ Error en upload: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/search")
async def search_documents(
    tenant_id: str = Form(...),
    query: str = Form(...),
    collection_type: str = Form("properties"),
    limit: int = Form(5),
    vector_store: VectorStoreServiceInterface = Depends(get_vector_store_service),
    embeddings: OpenAIEmbeddingsAdapter = Depends(get_embeddings_service)
):
    """
    Búsqueda semántica en documentos.
    
    Args:
        tenant_id: UUID del tenant
        query: Consulta en lenguaje natural
        collection_type: Tipo de colección
        limit: Máximo de resultados
    
    Returns:
        Resultados de búsqueda
    """
    try:
        use_case = SearchDocumentsUseCase(
            vector_store=vector_store,
            embeddings=embeddings
        )
        
        results = await use_case.execute(
            tenant_id=UUID(tenant_id),
            query=query,
            collection_type=collection_type,
            limit=limit
        )
        
        return {
            "query": query,
            "results_count": len(results),
            "results": results
        }
    
    except Exception as e:
        log.error(f"❌ Error en búsqueda: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/collections/{tenant_id}")
async def get_collection_info(
    tenant_id: str,
    collection_type: str = "properties",
    vector_store: VectorStoreServiceInterface = Depends(get_vector_store_service)
):
    """Obtiene información de la colección de un tenant"""
    try:
        collection_name = f"tenant_{tenant_id}_{collection_type}"
        info = await vector_store.get_collection_info(collection_name)
        
        return {
            "tenant_id": tenant_id,
            "collection_type": collection_type,
            "info": info
        }
    
    except Exception as e:
        log.error(f"❌ Error obteniendo info: {e}")
        raise HTTPException(status_code=500, detail=str(e))
