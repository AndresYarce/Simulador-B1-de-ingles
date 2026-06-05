"""
Process Audio Message Use Case.
Maneja mensajes de voz: descarga desde Twilio, sube a R2, transcribe con Whisper.
"""
from typing import Dict, Optional
import httpx
import tempfile
import os

from app.domain.interfaces.storage_service import StorageServiceInterface
from app.domain.interfaces.stt_service import STTServiceInterface
from app.infrastructure.database.repositories.conversation_repository import ConversationRepository
from app.utils.logger import log


class ProcessAudioMessageUseCase:
    """
    Procesa mensajes de audio de WhatsApp:
    1. Descarga audio desde Twilio
    2. Sube a Cloudflare R2
    3. Transcribe con Whisper (STT)
    4. Guarda en DB con URL de R2
    """
    
    def __init__(
        self,
        storage_service: StorageServiceInterface,
        stt_service: STTServiceInterface,
        conversation_repo: ConversationRepository,
        twilio_auth: tuple
    ):
        self.storage = storage_service
        self.stt = stt_service
        self.conversation_repo = conversation_repo
        self.twilio_auth = twilio_auth
    
    async def execute(
        self,
        media_url: str,
        media_content_type: str,
        conversation_id: str,
        message_sid: str
    ) -> Dict:
        """Ejecuta el procesamiento de audio."""
        temp_file_path = None
        
        try:
            log.info(f"🎙️  Procesando audio: {message_sid}")
            
            # 1. Descargar audio desde Twilio
            log.info("📥 Descargando audio desde Twilio...")
            audio_data = await self._download_from_twilio(media_url)
            log.success(f"✅ Audio descargado: {len(audio_data)} bytes")
            
            # 2. Subir a R2
            log.info("📤 Subiendo audio a R2...")
            file_extension = self._get_extension(media_content_type)
            file_name = f"{message_sid}{file_extension}"
            
            r2_url = await self.storage.upload_file(
                file_data=audio_data,
                file_name=file_name,
                content_type=media_content_type,
                folder="audios/whatsapp"
            )
            log.success(f"✅ Audio en R2: {r2_url}")
            
            # 3. Guardar temporalmente para Whisper
            with tempfile.NamedTemporaryFile(
                delete=False,
                suffix=file_extension
            ) as temp_file:
                temp_file.write(audio_data)
                temp_file_path = temp_file.name
            
            # 4. Transcribir con Whisper
            log.info("🎤 Transcribiendo audio...")
            transcription_result = await self.stt.transcribe(
                audio_file_path=temp_file_path,
                language="es"
            )
            
            transcription = transcription_result["text"]
            confidence = transcription_result.get("confidence", 1.0)
            duration = transcription_result.get("duration", 0)
            
            log.success(f"✅ Transcripción: '{transcription[:50]}...'")
            
            return {
                "transcription": transcription,
                "audio_url": r2_url,
                "confidence": confidence,
                "duration": duration,
                "content_type": media_content_type,
                "tokens_used": transcription_result.get("tokens_used", 0),
                "cost_usd": transcription_result.get("cost_usd", 0.0)
            }
        
        except Exception as e:
            log.error(f"❌ Error procesando audio: {e}")
            raise
        
        finally:
            # Limpiar archivo temporal
            if temp_file_path and os.path.exists(temp_file_path):
                os.remove(temp_file_path)
                log.debug(f"🗑️  Archivo temporal eliminado: {temp_file_path}")
    
    async def _download_from_twilio(self, media_url: str) -> bytes:
        """Descarga audio desde Twilio siguiendo redirects."""
        async with httpx.AsyncClient(follow_redirects=True) as client:
            response = await client.get(
                media_url,
                auth=self.twilio_auth,
                timeout=30.0
            )
            response.raise_for_status()
            return response.content
    
    def _get_extension(self, content_type: str) -> str:
        """Obtiene extensión según content type"""
        extensions = {
            "audio/ogg": ".ogg",
            "audio/mpeg": ".mp3",
            "audio/mp4": ".m4a",
            "audio/amr": ".amr",
            "audio/wav": ".wav"
        }
        return extensions.get(content_type, ".audio")
