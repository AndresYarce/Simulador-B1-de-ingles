"""
Repository para Conversations.
"""
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
from app.infrastructure.database.models import Conversation, Message
from app.utils.logger import log
from typing import Optional
from uuid import UUID
from datetime import datetime, timezone


class ConversationRepository:
    """Repository para Conversaciones"""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def get_active_by_lead(self, lead_id: UUID) -> Optional[Conversation]:
        """Obtener conversación activa del lead"""
        stmt = select(Conversation).where(
            Conversation.lead_id == lead_id,
            Conversation.is_active == True
        ).order_by(Conversation.started_at.desc())
        
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()
    
    async def create(self, conversation_data: dict) -> Conversation:
        """Crear nueva conversación"""
        conversation = Conversation(**conversation_data)
        self.db.add(conversation)
        await self.db.commit()
        await self.db.refresh(conversation)
        
        log.success(f"✅ Conversación creada: {conversation.id}")
        return conversation
    
    async def add_message(
        self,
        conversation_id: UUID,
        message_data: dict
    ) -> Message:
        """Agregar mensaje a conversación"""
        message = Message(
            conversation_id=conversation_id,
            **message_data
        )
        self.db.add(message)
        
        # Actualizar métricas de conversación
        stmt = select(Conversation).where(Conversation.id == conversation_id)
        result = await self.db.execute(stmt)
        conversation = result.scalar_one()
        
        conversation.total_messages += 1
        if message_data.get('role') == 'user':
            conversation.total_user_messages += 1
        elif message_data.get('role') == 'assistant':
            conversation.total_assistant_messages += 1
        
        if message_data.get('tokens_used'):
            conversation.total_tokens_used += message_data['tokens_used']
        
        if message_data.get('cost_usd'):
            conversation.total_cost_usd += message_data['cost_usd']
        
        conversation.last_message_at = datetime.now(timezone.utc)
        
        await self.db.commit()
        await self.db.refresh(message)
        
        return message
    
    async def get_recent_messages(
        self,
        conversation_id: UUID,
        limit: int = 10
    ) -> list[dict]:
        """Obtener últimos N mensajes en formato LLM (role/content)"""
        stmt = (
            select(Message)
            .where(Message.conversation_id == conversation_id)
            .order_by(Message.created_at.asc())
            .limit(limit)
        )
        result = await self.db.execute(stmt)
        messages = result.scalars().all()
        
        return [
            {"role": msg.role, "content": msg.content}
            for msg in messages
        ]
    
    async def get_or_create_for_lead(
        self,
        lead_id: UUID,
        tenant_id: UUID
    ) -> tuple[Conversation, bool]:
        """Get or create conversación activa"""
        conversation = await self.get_active_by_lead(lead_id)
        
        if conversation:
            return conversation, False
        
        new_conversation = await self.create({
            "lead_id": lead_id,
            "tenant_id": tenant_id
        })
        return new_conversation, True
