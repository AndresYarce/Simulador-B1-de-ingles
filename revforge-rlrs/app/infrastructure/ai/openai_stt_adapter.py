"""
Adaptador OpenAI Whisper para STT Service.
Implementación concreta de STTServiceInterface usando Whisper API.
"""
from typing import Dict, Optional
from pathlib import Path
from openai import AsyncOpenAI

from app.domain.interfaces.stt_service import STTServiceInterface
from app.core.exceptions import STTError
from app.utils.logger import log


class OpenAISTTAdapter(STTServiceInterface):
    """
    Implementación de STTServiceInterface usando OpenAI Whisper.
    
    Modelo: whisper-1
    Pricing: $0.006 / minuto
    """
    
    # Pricing de Whisper
    PRICE_PER_MINUTE = 0.006  # USD
    
    # Formatos soportados por Whisper
    SUPPORTED_FORMATS = [
        "mp3", "mp4", "mpeg", "mpga", "m4a",
        "wav", "webm", "ogg", "flac"
    ]
    
    def __init__(self, api_key: str, model: str = "whisper-1"):
        """
        Inicializa adaptador Whisper.
        
        Args:
            api_key: OpenAI API key
            model: Modelo Whisper (solo "whisper-1" disponible)
        """
        self.client = AsyncOpenAI(api_key=api_key)
        self.model = model
        
        log.info(f"🎤 OpenAI STT Adapter initialized - Model: {model}")
    
    async def transcribe(
        self,
        audio_file_path: str,
        language: Optional[str] = "es"
    ) -> Dict:
        """
        Transcribe audio usando Whisper API.
        
        Implementa: STTServiceInterface.transcribe()
        """
        try:
            # Validar que el archivo existe
            audio_path = Path(audio_file_path)
            if not audio_path.exists():
                raise STTError(f"Audio file not found: {audio_file_path}")
            
            # Validar formato
            extension = audio_path.suffix.lower().replace(".", "")
            if extension not in self.SUPPORTED_FORMATS:
                raise STTError(
                    f"Unsupported audio format: {extension}. "
                    f"Supported: {', '.join(self.SUPPORTED_FORMATS)}"
                )
            
            # Obtener duración aproximada del archivo (en segundos)
            file_size_mb = audio_path.stat().st_size / (1024 * 1024)
            estimated_duration = file_size_mb * 60  # Aproximación: 1MB ≈ 1min
            
            # Transcribir con Whisper
            with open(audio_file_path, "rb") as audio_file:
                response = await self.client.audio.transcriptions.create(
                    model=self.model,
                    file=audio_file,
                    language=language,
                    response_format="verbose_json"  # Para obtener metadata
                )
            
            # Extraer datos
            text = response.text
            duration_seconds = response.duration if hasattr(response, 'duration') else estimated_duration
            detected_language = response.language if hasattr(response, 'language') else language
            
            # Calcular costo
            cost = self.calculate_cost(duration_seconds)
            
            # Calcular confianza (Whisper no da confianza directa, asumimos alta)
            confidence = 0.95 if len(text) > 0 else 0.0
            
            # Log
            log.debug(
                f"Whisper transcription - "
                f"Duration: {duration_seconds:.2f}s | "
                f"Language: {detected_language} | "
                f"Cost: ${cost:.6f}"
            )
            
            return {
                "text": text,
                "confidence": confidence,
                "duration_seconds": duration_seconds,
                "cost_usd": cost,
                "language_detected": detected_language,
                "words": None  # Whisper API básica no retorna timestamps
            }
        
        except Exception as e:
            log.error(f"Whisper STT error: {str(e)}")
            raise STTError(
                message=str(e),
                audio_duration=None
            )
    
    def calculate_cost(self, duration_seconds: float) -> float:
        """
        Calcula costo de transcripción.
        
        Implementa: STTServiceInterface.calculate_cost()
        """
        duration_minutes = duration_seconds / 60
        return duration_minutes * self.PRICE_PER_MINUTE
    
    def get_supported_formats(self) -> list[str]:
        """
        Retorna formatos soportados.
        
        Implementa: STTServiceInterface.get_supported_formats()
        """
        return self.SUPPORTED_FORMATS
