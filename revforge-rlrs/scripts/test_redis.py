"""
Test de conexión a Redis usando REST API.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.infrastructure.cache.redis_client import get_redis_client
from app.utils.logger import log


def main():
    log.info("🧪 TEST: Conexión a Upstash Redis (REST API)")
    
    try:
        client = get_redis_client()
        
        # Test SET
        client.set("test_key", "Hello Redis!")
        log.success("✅ SET ejecutado")
        
        # Test GET
        value = client.get("test_key")
        log.success(f"✅ GET ejecutado: {value}")
        
        # Test DELETE
        client.delete("test_key")
        log.success("✅ DELETE ejecutado")
        
        log.success("✅ Redis funciona correctamente con REST API")
        
    except Exception as e:
        log.error(f"❌ Error: {e}")
        import traceback
        log.error(traceback.format_exc())


if __name__ == "__main__":
    main()
