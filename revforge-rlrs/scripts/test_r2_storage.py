"""
Test de Cloudflare R2 Storage.
"""
import asyncio
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.core.dependencies_storage import get_storage_service
from app.utils.logger import log


async def main():
    log.info("🧪 TEST: Cloudflare R2 Storage")
    
    storage = get_storage_service()
    
    # Test 1: Upload archivo de prueba
    log.info("\n📤 Test 1: Subir archivo")
    test_content = b"Este es un audio de prueba para R-LRS"
    
    file_url = await storage.upload_file(
        file_data=test_content,
        file_name="test_audio.txt",
        content_type="text/plain",
        folder="audios/test"
    )
    
    log.success(f"✅ Archivo subido: {file_url}")
    
    # Test 2: Download archivo
    log.info("\n📥 Test 2: Descargar archivo")
    downloaded = await storage.download_file(file_url)
    log.success(f"✅ Archivo descargado: {len(downloaded)} bytes")
    log.success(f"✅ Contenido: {downloaded.decode()}")
    
    # Test 3: URL firmada
    log.info("\n🔐 Test 3: Generar URL firmada")
    file_key = file_url.split(f"{storage.bucket_name}/")[-1]
    signed_url = await storage.get_file_url(file_key, expires_in=3600)
    log.success(f"✅ URL firmada generada (válida 1 hora)")
    log.success(f"   {signed_url[:80]}...")
    
    # Test 4: Delete archivo
    log.info("\n🗑️  Test 4: Eliminar archivo")
    deleted = await storage.delete_file(file_url)
    log.success(f"✅ Archivo eliminado: {deleted}")
    
    # Info del bucket
    log.info("\n📊 Info del Bucket:")
    info = storage.get_bucket_info()
    for key, value in info.items():
        log.info(f"   {key}: {value}")
    
    log.success("\n✅ Todos los tests pasaron correctamente")


if __name__ == "__main__":
    asyncio.run(main())
