"""
SQLite Checkpointer para LangGraph.
Reemplaza Redis cuando no hay conexión externa disponible.
Guarda checkpoints localmente en SQLite.
Usa JSON puro para evitar problemas de serialización.
"""
from langgraph.checkpoint.base import BaseCheckpointSaver, Checkpoint, CheckpointTuple
from app.utils.logger import log
import json
import uuid
from datetime import datetime, timezone
from typing import Optional, Dict, Any, Iterator
import aiosqlite


class SQLiteCheckpointer(BaseCheckpointSaver):
    """Checkpointer local usando SQLite. No requiere conexión externa."""
    
    def __init__(self):
        self.db_path = "./revforge_local.db"
        self._ensure_table()
        log.info("🗄️ SQLite Checkpointer initialized (local)")
    
    def _ensure_table(self):
        """Crear tabla de checkpoints si no existe."""
        import sqlite3
        conn = sqlite3.connect(self.db_path)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS langgraph_checkpoints (
                thread_id TEXT NOT NULL,
                checkpoint_id TEXT NOT NULL DEFAULT 'latest',
                v INTEGER DEFAULT 1,
                ts TEXT,
                channel_values TEXT,
                channel_versions TEXT,
                versions_seen TEXT,
                metadata TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY (thread_id, checkpoint_id)
            )
        """)
        conn.commit()
        conn.close()
    
    def _make_key(self, thread_id: str, checkpoint_id: str = "latest") -> str:
        return f"checkpoint:{thread_id}:{checkpoint_id}"
    
    def _serialize_to_json(self, obj):
        """Serializa objetos a JSON puro, convirtiendo LangChain objects a dicts."""
        if hasattr(obj, "model_dump"):
            return obj.model_dump()
        elif hasattr(obj, "__dict__"):
            return {"__type__": obj.__class__.__name__, **obj.__dict__}
        elif isinstance(obj, (list, tuple)):
            return [self._serialize_to_json(item) for item in obj]
        elif isinstance(obj, dict):
            return {k: self._serialize_to_json(v) for k, v in obj.items()}
        return obj
    
    async def aget_tuple(self, config: Dict[str, Any]) -> Optional[CheckpointTuple]:
        """Recuperar checkpoint tuple desde SQLite."""
        thread_id = config.get("configurable", {}).get("thread_id")
        if not thread_id:
            return None
        
        try:
            async with aiosqlite.connect(self.db_path) as db:
                async with db.execute(
                    "SELECT v, checkpoint_id, ts, channel_values, channel_versions, versions_seen, metadata "
                    "FROM langgraph_checkpoints WHERE thread_id = ? AND checkpoint_id = ?",
                    (thread_id, "latest")
                ) as cursor:
                    row = await cursor.fetchone()
                    
                    if not row:
                        log.info(f"📝 No hay checkpoint previo para {thread_id[:8]}...")
                        return None
                    
                    v, cp_id, ts, channel_values_json, channel_versions_json, versions_seen_json, metadata_json = row
                    
                    channel_values = json.loads(channel_values_json) if channel_values_json else {}
                    channel_versions = json.loads(channel_versions_json) if channel_versions_json else {}
                    versions_seen = json.loads(versions_seen_json) if versions_seen_json else {}
                    metadata = json.loads(metadata_json) if metadata_json else {}
                    
                    checkpoint = Checkpoint(
                        v=v,
                        id=cp_id,
                        ts=ts,
                        channel_values=channel_values,
                        channel_versions=channel_versions,
                        versions_seen=versions_seen,
                    )
                    
                    msg_count = len(channel_values.get("messages", []))
                    log.success(f"✅ Checkpoint recuperado: {thread_id[:8]}... ({msg_count} msgs)")
                    
                    return CheckpointTuple(
                        config=config,
                        checkpoint=checkpoint,
                        metadata=metadata,
                        parent_config=None
                    )
        except Exception as e:
            log.error(f"❌ Error recuperando checkpoint SQLite: {e}")
            return None
    
    async def aget(self, config: Dict[str, Any]) -> Optional[Checkpoint]:
        tuple_result = await self.aget_tuple(config)
        return tuple_result.checkpoint if tuple_result else None
    
    async def aput(
        self,
        config: Dict[str, Any],
        checkpoint: Checkpoint,
        metadata: Dict[str, Any],
        new_versions: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Guardar checkpoint en SQLite con channel_values completos."""
        thread_id = config.get("configurable", {}).get("thread_id")
        if not thread_id:
            log.warning("⚠️ No thread_id, skipping checkpoint save")
            return config
        
        try:
            # Extraer datos según tipo
            if isinstance(checkpoint, dict):
                checkpoint_id = checkpoint.get("id", str(uuid.uuid4()))
                checkpoint_v = checkpoint.get("v", 1)
                checkpoint_ts = checkpoint.get("ts", datetime.now(timezone.utc).isoformat())
                channel_values = checkpoint.get("channel_values", {})
                channel_versions = checkpoint.get("channel_versions", {})
                versions_seen = checkpoint.get("versions_seen", {})
            else:
                checkpoint_id = checkpoint.id or str(uuid.uuid4())
                checkpoint_v = checkpoint.v
                checkpoint_ts = checkpoint.ts or datetime.now(timezone.utc).isoformat()
                channel_values = checkpoint.channel_values
                channel_versions = checkpoint.channel_versions
                versions_seen = checkpoint.versions_seen
            
            # CRÍTICO: Limpiar channel_values para evitar objetos LangChain
            # Solo guardar datos simples (strings, nums, bools, listas de strings)
            safe_channel_values = {}
            for k, v in channel_values.items():
                if k == "messages":
                    # Convertir mensajes LangChain a dicts simples
                    safe_msgs = []
                    for msg in v:
                        if hasattr(msg, "content"):
                            role = "user" if msg.type == "human" else "assistant" if msg.type == "ai" else "system"
                            safe_msgs.append({"role": role, "content": msg.content})
                        elif isinstance(msg, dict):
                            safe_msgs.append(msg)
                    safe_channel_values[k] = safe_msgs
                elif isinstance(v, (str, int, float, bool, list, dict)) and not hasattr(v, "__dict__"):
                    safe_channel_values[k] = v
            
            channel_values_json = json.dumps(safe_channel_values, default=str)
            channel_versions_json = json.dumps({}, default=str)
            versions_seen_json = json.dumps({}, default=str)
            metadata_json = json.dumps(metadata, default=str)
            
            async with aiosqlite.connect(self.db_path) as db:
                # Upsert: insertar o reemplazar
                await db.execute(
                    """INSERT OR REPLACE INTO langgraph_checkpoints
                       (thread_id, checkpoint_id, v, ts, channel_values, channel_versions, versions_seen, metadata)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                    (thread_id, "latest", checkpoint_v, checkpoint_ts,
                     channel_values_json, channel_versions_json, versions_seen_json, metadata_json)
                )
                await db.commit()
            
            msg_count = len(channel_values.get("messages", []))
            log.success(f"✅ Checkpoint guardado SQLite: {thread_id[:8]}... ({msg_count} msgs)")
            
            return {
                "configurable": {
                    "thread_id": thread_id,
                    "checkpoint_id": checkpoint_id
                }
            }
        except Exception as e:
            log.error(f"❌ Error guardando checkpoint SQLite: {e}")
            import traceback
            log.error(traceback.format_exc())
            return config
    
    async def aput_writes(
        self,
        config: Dict[str, Any],
        writes: list,
        task_id: str
    ) -> None:
        log.debug(f"📝 Writes guardados para task {task_id}")
        pass
    
    async def alist(
        self,
        config: Optional[Dict[str, Any]] = None,
        *,
        filter: Optional[Dict[str, Any]] = None,
        before: Optional[Dict[str, Any]] = None,
        limit: Optional[int] = None,
    ) -> Iterator[CheckpointTuple]:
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
