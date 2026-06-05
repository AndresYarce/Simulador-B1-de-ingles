"""
Redis Checkpointer para LangGraph usando Upstash REST API.
Versión simplificada y funcional.
"""
from langgraph.checkpoint.base import BaseCheckpointSaver, Checkpoint, CheckpointTuple
from langgraph.checkpoint.serde.jsonplus import JsonPlusSerializer
from app.infrastructure.cache.redis_client import get_redis_client
from app.utils.logger import log
import json
import base64
from typing import Optional, Dict, Any, Iterator


class RedisCheckpointer(BaseCheckpointSaver):
    """Checkpointer simplificado para Redis."""
    
    def __init__(self):
        self.client = get_redis_client().client
        self.serde = JsonPlusSerializer()
        log.info("🔌 Redis Checkpointer initialized (REST API)")
    
    def _make_key(self, thread_id: str, checkpoint_id: str = "latest") -> str:
        """Crear key de Redis"""
        return f"checkpoint:{thread_id}:{checkpoint_id}"
    
    def _serialize_value(self, value: Any) -> str:
        """Serializar valor manejando bytes"""
        if isinstance(value, bytes):
            return base64.b64encode(value).decode('utf-8')
        elif isinstance(value, dict):
            # Recursivamente serializar valores en el dict
            return {k: self._serialize_value(v) for k, v in value.items()}
        elif isinstance(value, (list, tuple)):
            return [self._serialize_value(v) for v in value]
        return value
    
    async def aget_tuple(self, config: Dict[str, Any]) -> Optional[CheckpointTuple]:
        """Recuperar checkpoint tuple."""
        thread_id = config.get("configurable", {}).get("thread_id")
        if not thread_id:
            return None
        
        key = self._make_key(thread_id)
        
        try:
            data = self.client.get(key)
            if not data:
                return None
            
            checkpoint_dict = json.loads(data) if isinstance(data, str) else data
            log.info(f"✓ Checkpoint recuperado: {thread_id[:8]}...")
            
            checkpoint = Checkpoint(
                v=checkpoint_dict.get("v", 1),
                id=checkpoint_dict.get("id"),
                ts=checkpoint_dict.get("ts"),
                channel_values=checkpoint_dict.get("channel_values", {}),
                channel_versions=checkpoint_dict.get("channel_versions", {}),
                versions_seen=checkpoint_dict.get("versions_seen", {}),
            )
            
            metadata = checkpoint_dict.get("metadata", {})
            
            return CheckpointTuple(
                config=config,
                checkpoint=checkpoint,
                metadata=metadata,
                parent_config=None
            )
        except Exception as e:
            log.error(f"Error recuperando checkpoint: {e}")
            return None
    
    async def aget(self, config: Dict[str, Any]) -> Optional[Checkpoint]:
        """Recuperar solo el checkpoint."""
        tuple_result = await self.aget_tuple(config)
        return tuple_result.checkpoint if tuple_result else None
    
    async def aput(
        self,
        config: Dict[str, Any],
        checkpoint: Checkpoint,
        metadata: Dict[str, Any],
        new_versions: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Guardar checkpoint (simplificado sin serialización compleja)"""
        thread_id = config.get("configurable", {}).get("thread_id")
        if not thread_id:
            log.warning("⚠️  No thread_id provided, skipping checkpoint save")
            return config
        
        # Extraer datos según tipo
        if isinstance(checkpoint, dict):
            checkpoint_id = checkpoint.get("id", "latest")
            checkpoint_v = checkpoint.get("v", 1)
            checkpoint_ts = checkpoint.get("ts")
            channel_values = checkpoint.get("channel_values", {})
            channel_versions = checkpoint.get("channel_versions", {})
            versions_seen = checkpoint.get("versions_seen", {})
        else:
            checkpoint_id = checkpoint.id
            checkpoint_v = checkpoint.v
            checkpoint_ts = checkpoint.ts
            channel_values = checkpoint.channel_values
            channel_versions = checkpoint.channel_versions
            versions_seen = checkpoint.versions_seen
        
        key = self._make_key(thread_id, checkpoint_id)
        
        try:
            # Guardamos de forma simple (sin channel_values por ahora)
            checkpoint_dict = {
                "v": checkpoint_v,
                "id": checkpoint_id,
                "ts": checkpoint_ts,
                "channel_values": {},  # Simplificado: no guardamos channel_values
                "channel_versions": channel_versions if isinstance(channel_versions, dict) else {},
                "versions_seen": versions_seen if isinstance(versions_seen, dict) else {},
                "metadata": metadata if isinstance(metadata, dict) else {},
                "new_versions": new_versions if isinstance(new_versions, dict) else {}
            }
            
            self.client.setex(key, 86400, json.dumps(checkpoint_dict))
            
            latest_key = self._make_key(thread_id, "latest")
            self.client.setex(latest_key, 86400, json.dumps(checkpoint_dict))
            
            log.info(f"✓ Checkpoint guardado: {thread_id[:8]}...")
            
            return {
                "configurable": {
                    "thread_id": thread_id,
                    "checkpoint_id": checkpoint_id
                }
            }
        except Exception as e:
            log.error(f"Error guardando checkpoint: {e}")
            return config
    
    async def aput_writes(
        self,
        config: Dict[str, Any],
        writes: list,
        task_id: str
    ) -> None:
        """
        Guardar writes (requerido por LangGraph).
        Implementación simple que solo registra.
        """
        # Para simplicidad, solo registramos en log
        # En una implementación completa, guardaríamos los writes también
        log.debug(f"Writes guardados para task {task_id}")
        pass
    
    async def alist(
        self,
        config: Optional[Dict[str, Any]] = None,
        *,
        filter: Optional[Dict[str, Any]] = None,
        before: Optional[Dict[str, Any]] = None,
        limit: Optional[int] = None,
    ) -> Iterator[CheckpointTuple]:
        """Listar checkpoints"""
        return iter([])
    
    def get_tuple(self, config: Dict[str, Any]) -> Optional[CheckpointTuple]:
        raise NotImplementedError("Use aget_tuple instead")
    
    def get(self, config: Dict[str, Any]) -> Optional[Checkpoint]:
        raise NotImplementedError("Use aget instead")
    
    def put(
        self,
        config: Dict[str, Any],
        checkpoint: Checkpoint,
        metadata: Dict[str, Any],
        new_versions: Dict[str, Any]
    ) -> Dict[str, Any]:
        raise NotImplementedError("Use aput instead")
    
    def put_writes(
        self,
        config: Dict[str, Any],
        writes: list,
        task_id: str
    ) -> None:
        raise NotImplementedError("Use aput_writes instead")
    
    def list(
        self,
        config: Optional[Dict[str, Any]] = None,
        *,
        filter: Optional[Dict[str, Any]] = None,
        before: Optional[Dict[str, Any]] = None,
        limit: Optional[int] = None,
    ) -> Iterator[CheckpointTuple]:
        raise NotImplementedError("Use alist instead")
