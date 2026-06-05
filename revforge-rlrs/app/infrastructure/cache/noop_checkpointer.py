"""
No-Op Checkpointer para LangGraph.
No guarda ni recupera nada. La memoria real viene de la DB.
Esto evita problemas de serialización con LangGraph.
"""
from langgraph.checkpoint.base import BaseCheckpointSaver, Checkpoint, CheckpointTuple
from app.utils.logger import log
from typing import Optional, Dict, Any, Iterator


class NoOpCheckpointer(BaseCheckpointSaver):
    """Checkpointer que no hace nada. Útil cuando la memoria viene de otra fuente (DB)."""
    
    def __init__(self):
        log.info("🗄️ No-Op Checkpointer initialized (memory from DB only)")
    
    async def aget_tuple(self, config: Dict[str, Any]) -> Optional[CheckpointTuple]:
        return None
    
    async def aget(self, config: Dict[str, Any]) -> Optional[Checkpoint]:
        return None
    
    async def aput(
        self,
        config: Dict[str, Any],
        checkpoint: Checkpoint,
        metadata: Dict[str, Any],
        new_versions: Dict[str, Any]
    ) -> Dict[str, Any]:
        return config
    
    async def aput_writes(
        self,
        config: Dict[str, Any],
        writes: list,
        task_id: str
    ) -> None:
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
