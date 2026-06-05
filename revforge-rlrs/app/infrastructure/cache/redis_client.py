"""
Redis client usando Upstash REST API.
Más confiable que TCP para Upstash.
"""
from upstash_redis import Redis
from app.core.config import settings
from app.utils.logger import log
from typing import Optional
import json


class RedisClient:
    """Cliente Redis usando Upstash REST API"""
    
    def __init__(self):
        # Usar REST API (más confiable con Upstash)
        self.client = Redis(
            url=settings.upstash_redis_url.replace("rediss://", "https://").replace("redis://", "https://"),
            token=settings.upstash_redis_token
        )
        log.info("🔌 Redis Client initialized (REST API)")
    
    def get(self, key: str) -> Optional[str]:
        """Get value from Redis"""
        return self.client.get(key)
    
    def set(self, key: str, value: str, ex: int = None):
        """Set value in Redis with optional expiration"""
        if ex:
            self.client.setex(key, ex, value)
        else:
            self.client.set(key, value)
    
    def delete(self, key: str):
        """Delete key from Redis"""
        self.client.delete(key)
    
    def get_json(self, key: str) -> Optional[dict]:
        """Get JSON value"""
        data = self.get(key)
        return json.loads(data) if data else None
    
    def set_json(self, key: str, value: dict, ex: int = None):
        """Set JSON value"""
        self.set(key, json.dumps(value), ex=ex)


# Singleton
_redis_client = None

def get_redis_client() -> RedisClient:
    """Get Redis client singleton"""
    global _redis_client
    if _redis_client is None:
        _redis_client = RedisClient()
    return _redis_client
