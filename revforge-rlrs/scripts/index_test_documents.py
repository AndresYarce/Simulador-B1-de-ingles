"""
Script para indexar documentos de prueba en Qdrant.
"""
import asyncio
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.infrastructure.database.database import AsyncSessionLocal
from app.core.dependencies_vector import get_vector_store_service, get_embeddings_service
from app.application.use_cases.index_documents import IndexDocumentsUseCase
from app.infrastructure.database.repositories.tenant_repository import TenantRepository
from app.utils.logger import log


async def index_all_test_documents():
    """Indexa todos los documentos de prueba"""
    
    log.info("🚀 Iniciando indexación de documentos de prueba...")
    
    # Obtener servicios
    vector_store = get_vector_store_service()
    embeddings = get_embeddings_service()
    
    # Crear sesión de DB
    async with AsyncSessionLocal() as db:
        # Obtener tenant default
        tenant_repo = TenantRepository(db)
        tenant = await tenant_repo.get_default()
        
        if not tenant:
            log.error("❌ No se encontró tenant default")
            return
        
        log.info(f"🏢 Tenant: {tenant.name} (ID: {tenant.id})")
        
        # Use case
        use_case = IndexDocumentsUseCase(
            db=db,
            vector_store=vector_store,
            embeddings=embeddings
        )
        
        # Directorio de documentos de prueba
        docs_dir = Path(__file__).parent.parent / "test_documents"
        
        if not docs_dir.exists():
            log.error(f"❌ Directorio no existe: {docs_dir}")
            return
        
        # Indexar cada archivo
        files = list(docs_dir.glob("*"))
        log.info(f"📁 Encontrados {len(files)} archivos")
        
        results = []
        
        for file_path in files:
            if file_path.is_file():
                log.info(f"\n{'='*60}")
                log.info(f"📄 Procesando: {file_path.name}")
                log.info(f"{'='*60}")
                
                # Leer archivo
                with open(file_path, 'rb') as f:
                    content = f.read()
                
                # Determinar tipo de colección según nombre
                if 'propiedad' in file_path.name.lower() or 'catalogo' in file_path.name.lower() or 'inventario' in file_path.name.lower():
                    collection_type = "properties"
                elif 'faq' in file_path.name.lower() or 'pregunta' in file_path.name.lower():
                    collection_type = "faq"
                else:
                    collection_type = "documents"
                
                # Indexar
                result = await use_case.execute(
                    tenant_id=tenant.id,
                    file_content=content,
                    filename=file_path.name,
                    collection_type=collection_type
                )
                
                results.append(result)
                
                if result["success"]:
                    log.success(f"✅ {file_path.name}: {result['documents_indexed']} docs indexados")
                else:
                    log.error(f"❌ {file_path.name}: {result.get('error')}")
        
        # Resumen
        log.info(f"\n{'='*60}")
        log.info("📊 RESUMEN DE INDEXACIÓN")
        log.info(f"{'='*60}")
        
        total_success = sum(1 for r in results if r["success"])
        total_docs = sum(r.get("documents_indexed", 0) for r in results)
        
        log.info(f"✅ Archivos exitosos: {total_success}/{len(results)}")
        log.info(f"📄 Total documentos indexados: {total_docs}")
        
        # Info de colecciones
        log.info(f"\n{'='*60}")
        log.info("📦 COLECCIONES CREADAS")
        log.info(f"{'='*60}")
        
        for collection_type in ["properties", "faq", "documents"]:
            collection_name = f"tenant_{tenant.id}_{collection_type}"
            try:
                info = await vector_store.get_collection_info(collection_name)
                if info:
                    log.info(f"📦 {collection_name}:")
                    log.info(f"   - Vectores: {info.get('vectors_count', 0)}")
                    log.info(f"   - Puntos: {info.get('points_count', 0)}")
            except:
                pass
        
        log.success("\n✅ Indexación completada!")


if __name__ == "__main__":
    asyncio.run(index_all_test_documents())
