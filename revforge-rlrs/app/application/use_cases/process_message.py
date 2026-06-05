"""
Use Case: Procesar mensaje de WhatsApp.
Ahora con memoria conversacional usando Redis y soporte para audio.
"""
from sqlalchemy.ext.asyncio import AsyncSession
from app.infrastructure.database.repositories.tenant_repository import TenantRepository
from app.infrastructure.database.repositories.lead_repository import LeadRepository
from app.infrastructure.database.repositories.conversation_repository import ConversationRepository
from app.infrastructure.database.repositories.appointment_repository import AppointmentRepository
from app.application.workflows.graph import run_conversation_workflow
from app.domain.interfaces.llm_service import LLMServiceInterface
from app.infrastructure.whatsapp.twilio_client import TwilioWhatsAppClient
from app.utils.logger import log
from datetime import datetime, timezone
from typing import Dict, Optional


class ProcessMessageUseCase:
    """
    Use Case para procesar mensaje de WhatsApp.
    Con memoria conversacional persistente y soporte para audio.
    """
    
    def __init__(
        self,
        db: AsyncSession,
        llm_service: LLMServiceInterface,
        whatsapp_client: TwilioWhatsAppClient
    ):
        self.db = db
        self.llm_service = llm_service
        self.whatsapp_client = whatsapp_client
        
        self.tenant_repo = TenantRepository(db)
        self.lead_repo = LeadRepository(db)
        self.conversation_repo = ConversationRepository(db)
        self.appointment_repo = AppointmentRepository(db)
    
    async def execute(
        self,
        phone: str,
        message: str,
        message_sid: str,
        audio_url: Optional[str] = None,
        audio_duration: Optional[float] = None,
        transcription_confidence: Optional[float] = None
    ) -> Dict:
        """
        Ejecutar el use case completo con memoria.
        """
        
        log.info(f"▶️  Procesando mensaje de {phone[:10]}...")
        
        # Determinar tipo de mensaje
        message_type = "audio" if audio_url else "text"
        
        # 1. Obtener tenant
        tenant = await self.tenant_repo.get_default()
        log.info(f"🏢 Tenant: {tenant.name}")
        
        # 2. Obtener o crear lead
        lead, lead_created = await self.lead_repo.get_or_create(
            phone=phone,
            tenant_id=tenant.id
        )
        
        if lead_created:
            log.success(f"👤 Nuevo lead creado: {lead.id}")
        else:
            log.info(f"👤 Lead existente: {lead.id}")
        
        # 3. Obtener o crear conversación activa
        conversation, conv_created = await self.conversation_repo.get_or_create_for_lead(
            lead_id=lead.id,
            tenant_id=tenant.id
        )
        
        if conv_created:
            log.success(f"💬 Nueva conversación creada: {conversation.id}")
        else:
            log.info(f"💬 Conversación activa: {conversation.id} (con memoria)")
        
        # 4. Guardar mensaje del usuario
        user_message_data = {
            "role": "user",
            "content": message,
            "message_type": message_type
        }
        
        # Agregar datos de audio si existen
        if audio_url:
            user_message_data["audio_url"] = audio_url
            user_message_data["audio_duration_seconds"] = audio_duration
            user_message_data["transcription_confidence"] = transcription_confidence
        
        user_message = await self.conversation_repo.add_message(
            conversation_id=conversation.id,
            message_data=user_message_data
        )
        log.info(f"💾 Mensaje usuario guardado: {user_message.id}")
        
        # =====================================================
        # 5. CONSTRUIR ESTADO INICIAL CON MEMORIA REAL
        # =====================================================
        # 5a. Cargar últimos 20 mensajes desde la DB como memoria
        recent_db_messages = await self.conversation_repo.get_recent_messages(
            conversation_id=conversation.id,
            limit=20
        )
        log.info(f"🧠 Memoria cargada: {len(recent_db_messages)} mensajes previos")
        
        # 5b. Cargar datos del lead desde la DB para mantener contexto
        log.info(f"📝 Datos lead cargados: city={lead.city}, budget={lead.budget_min}, bedrooms={lead.bedrooms}")
        
        initial_state = {
            "tenant_id": str(tenant.id),
            "lead_id": str(lead.id),
            "conversation_id": str(conversation.id),
            "phone": phone,
            "messages": recent_db_messages + [{"role": "user", "content": message}],
            "intent": None,
            "lead_score": lead.score or 0,
            # ✅ CARGAR datos del lead desde DB para mantener contexto
            "operation_type": lead.operation_type or None,
            "city": lead.city or None,
            "city_confirmed": bool(lead.city),
            "budget_min": lead.budget_min or None,
            "budget_max": lead.budget_max or None,
            "preferred_zone": lead.preferred_zone or None,
            "bedrooms": lead.bedrooms or None,
            "bathrooms": lead.bathrooms or None,
            "urgency": lead.urgency or None,
            "missing_info": [],
            "is_qualified": False,
            "should_escalate": False,
            "total_messages_count": conversation.total_messages,
            "tokens_used": 0,
            "cost_usd": 0.0,
            "language": tenant.language,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            # ✅ NO cargar citas previas - evita contaminar el estado con citas viejas
            "appointment_date": None,
            "appointment_time": None,
            "appointment_property": None,
            "appointment_confirmed": False
        }
        
        # 6. Ejecutar workflow CON MEMORIA (usando conversation_id como thread_id)
        log.info("🔄 Ejecutando workflow con memoria conversacional...")
        final_state = await run_conversation_workflow(
            initial_state,
            self.llm_service,
            thread_id=str(conversation.id)
        )
        
        # 7. Extraer respuesta
        assistant_messages = [
            msg for msg in final_state["messages"]
            if (hasattr(msg, "type") and msg.type == "ai") or 
               (isinstance(msg, dict) and msg.get("role") == "assistant")
        ]
        
        if not assistant_messages:
            log.warning("⚠️  No se generó respuesta del asistente")
            return {"success": False, "error": "No assistant response generated"}
        
        last_assistant_msg = assistant_messages[-1]
        if hasattr(last_assistant_msg, "content"):
            response_text = last_assistant_msg.content
        else:
            response_text = last_assistant_msg.get("content", "")
        
        # 8. Guardar respuesta
        assistant_message = await self.conversation_repo.add_message(
            conversation_id=conversation.id,
            message_data={
                "role": "assistant",
                "content": response_text,
                "message_type": "text",
                "tokens_used": final_state.get("tokens_used", 0),
                "cost_usd": final_state.get("cost_usd", 0.0),
                "model_used": "gpt-4o-mini",
                "intent_detected": final_state.get("intent")
            }
        )
        log.info(f"💾 Respuesta asistente guardada: {assistant_message.id}")
        
        # 9. Actualizar lead SOLO con info nueva del workflow
        update_data = {}
        
        if final_state.get("operation_type"):
            update_data["operation_type"] = final_state["operation_type"]
        if final_state.get("city"):
            update_data["city"] = final_state["city"]
        if final_state.get("budget_min"):
            update_data["budget_min"] = final_state["budget_min"]
        if final_state.get("budget_max"):
            update_data["budget_max"] = final_state["budget_max"]
        if final_state.get("preferred_zone"):
            update_data["preferred_zone"] = final_state["preferred_zone"]
        if final_state.get("bedrooms"):
            update_data["bedrooms"] = final_state["bedrooms"]
        if final_state.get("bathrooms"):
            update_data["bathrooms"] = final_state["bathrooms"]
        if final_state.get("urgency"):
            update_data["urgency"] = final_state["urgency"]
        if final_state.get("lead_score") is not None:
            update_data["score"] = final_state["lead_score"]
        
        if final_state.get("is_qualified"):
            score = final_state.get("lead_score", 0)
            if score >= 80:
                update_data["status"] = "qualified_hot"
            elif score >= 50:
                update_data["status"] = "qualified_warm"
            elif score >= 30:
                update_data["status"] = "qualified_cold"
            else:
                update_data["status"] = "in_conversation"
        
        if update_data:
            await self.lead_repo.update(lead.id, update_data)
            log.success(f"✅ Lead actualizado: {list(update_data.keys())}")
        
        # 10. Guardar cita en DB si el workflow generó fecha y hora nuevas
        appt_date = final_state.get("appointment_date")
        appt_time = final_state.get("appointment_time")
        if appt_date and appt_time:
            # Verificar si ya existe una cita idéntica para evitar duplicados
            existing = await self.appointment_repo.get_latest_by_lead(lead.id)
            if not existing or existing.appointment_date != appt_date or existing.appointment_time != appt_time:
                await self.appointment_repo.create({
                    "lead_id": str(lead.id),
                    "tenant_id": str(tenant.id),
                    "conversation_id": str(conversation.id),
                    "appointment_date": appt_date,
                    "appointment_time": appt_time,
                    "property_reference": final_state.get("appointment_property") or lead.city or "",
                    "status": "scheduled"
                })
                log.success(f"📅 Cita guardada: {appt_date} {appt_time}")
            else:
                log.info(f"📅 Cita ya existente: {appt_date} {appt_time}")
        
        # 11. Enviar respuesta
        await self.whatsapp_client.send_text_message(to=phone, message=response_text)
        
        log.success(
            f"✅ Mensaje procesado - "
            f"Tokens: {final_state.get('tokens_used', 0)} - "
            f"Costo: ${final_state.get('cost_usd', 0):.6f}"
        )
        
        return {
            "success": True,
            "lead_id": str(lead.id),
            "conversation_id": str(conversation.id),
            "response": response_text,
            "tokens_used": final_state.get("tokens_used", 0),
            "cost_usd": final_state.get("cost_usd", 0.0),
            "lead_score": final_state.get("lead_score", 0)
        }
