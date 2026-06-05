"""
Webhooks API - Twilio WhatsApp.
"""
from fastapi import APIRouter, Form, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.database.database import get_db
from app.core.dependencies import get_llm_service, get_stt_service, get_whatsapp_client
from app.core.dependencies_storage import get_storage_service
from app.domain.interfaces.llm_service import LLMServiceInterface
from app.domain.interfaces.stt_service import STTServiceInterface
from app.domain.interfaces.storage_service import StorageServiceInterface
from app.infrastructure.whatsapp.twilio_client import TwilioWhatsAppClient
from app.application.use_cases.process_message import ProcessMessageUseCase
from app.application.use_cases.process_audio_message import ProcessAudioMessageUseCase
from app.core.config import settings
from app.utils.logger import log


router = APIRouter(tags=["webhooks"])  # ✅ SIN PREFIX


@router.post("/webhook/whatsapp")  # ✅ RUTA COMPLETA AQUÍ
async def twilio_webhook(
    From: str = Form(...),
    Body: str = Form(None),
    MessageSid: str = Form(...),
    NumMedia: int = Form(0),
    MediaUrl0: str = Form(None),
    MediaContentType0: str = Form(None),
    db: AsyncSession = Depends(get_db),
    llm_service: LLMServiceInterface = Depends(get_llm_service),
    stt_service: STTServiceInterface = Depends(get_stt_service),
    whatsapp_client: TwilioWhatsAppClient = Depends(get_whatsapp_client),
    storage_service: StorageServiceInterface = Depends(get_storage_service)
):
    """Webhook de Twilio para WhatsApp (texto y audio)"""
    try:
        log.info("📥 Webhook Twilio recibido")
        log.info(f"📨 Mensaje de {From[:12]}... - SID: {MessageSid[:10]}")
        
        phone = From.replace("whatsapp:", "")
        
        # Determinar tipo de mensaje
        is_audio = NumMedia > 0 and MediaContentType0 and "audio" in MediaContentType0
        
        if is_audio:
            # MENSAJE DE VOZ
            log.info(f"🎙️  Tipo: Audio ({MediaContentType0})")
            
            audio_use_case = ProcessAudioMessageUseCase(
                storage_service=storage_service,
                stt_service=stt_service,
                conversation_repo=None,
                twilio_auth=(settings.twilio_account_sid, settings.twilio_auth_token)
            )
            
            audio_result = await audio_use_case.execute(
                media_url=MediaUrl0,
                media_content_type=MediaContentType0,
                conversation_id="temp",
                message_sid=MessageSid
            )
            
            message_text = audio_result["transcription"]
            audio_url = audio_result["audio_url"]
            audio_duration = audio_result["duration"]
            transcription_confidence = audio_result["confidence"]
            
            log.info(f"💬 Transcripción: {message_text[:50]}...")
        else:
            # MENSAJE DE TEXTO
            log.info(f"💬 Contenido: {Body[:50]}...")
            message_text = Body
            audio_url = None
            audio_duration = None
            transcription_confidence = None
        
        # Procesar mensaje
        use_case = ProcessMessageUseCase(
            db=db,
            llm_service=llm_service,
            whatsapp_client=whatsapp_client
        )
        
        result = await use_case.execute(
            phone=phone,
            message=message_text,
            message_sid=MessageSid,
            audio_url=audio_url,
            audio_duration=audio_duration,
            transcription_confidence=transcription_confidence
        )
        
        log.success(f"✅ Procesamiento completo - Lead: {result['lead_id'][:8]}... - Score: {result['lead_score']}")
        
        return {"status": "ok"}
    
    except Exception as e:
        log.error(f"❌ Error procesando webhook: {e}")
        import traceback
        log.error(traceback.format_exc())
        return {"status": "ok"}
