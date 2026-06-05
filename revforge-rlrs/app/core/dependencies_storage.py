"""
Dependencies para Storage Service.
"""
from functools import lru_cache
from app.domain.interfaces.storage_service import StorageServiceInterface
from app.infrastructure.storage.cloudflare_r2_adapter import CloudflareR2Adapter
from app.core.config import settings
from app.utils.logger import log


@lru_cache()
def get_storage_service() -> StorageServiceInterface:
    """
    Retorna Storage Service (Cloudflare R2).
    Singleton - se crea una sola vez.
    """
    log.info("🔌 Initializing Storage Service (Cloudflare R2)")
    
    return CloudflareR2Adapter(
        access_key_id=settings.r2_access_key_id,
        secret_access_key=settings.r2_secret_access_key,
        endpoint_url=settings.r2_endpoint,
        bucket_name=settings.r2_bucket_name,
        account_id=settings.r2_account_id,
        public_url=None  # Cambiar si haces el bucket público
    )
