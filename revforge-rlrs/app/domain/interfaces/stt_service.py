"""
Interfaz para STT Service (Speech-to-Text).
Cualquier proveedor de transcripción debe implementar esto.
"""
from abc import ABC, abstractmethod
from typing import Dict, Optional


class STTServiceInterface(ABC):
    """
    Contrato para servicios de transcripción de audio.
    Soporta múltiples proveedores: Whisper, Deepgram, Google STT, etc.
    """
    
    @abstractmethod
    async def transcribe(
        self,
        audio_file_path: str,
        language: Optional[str] = "es"
    ) -> Dict:
        """
        Transcribe audio a texto.
        
        Args:
            audio_file_path: Ruta local al archivo de audio
            language: Código ISO de idioma (es, en, pt, etc.)
        
        Returns:
            {
                "text": str,                    # Texto transcrito
                "confidence": float,            # 0.0-1.0 (confianza)
                "duration_seconds": float,      # Duración del audio
                "cost_usd": float,             # Costo de la transcripción
                "language_detected": str,       # Idioma detectado
                "words": List[Dict] | None     # Timestamps por palabra (opcional)
            }
        
        Raises:
            STTError: Si hay error en la transcripción
        """
        pass
    
    @abstractmethod
    def calculate_cost(self, duration_seconds: float) -> float:
        """
        Calcula costo de transcripción según duración.
        Cada proveedor tiene pricing diferente.
        
        Args:
            duration_seconds: Duración del audio
        
        Returns:
            Costo en USD
        """
        pass
    
    @abstractmethod
    def get_supported_formats(self) -> list[str]:
        """
        Retorna formatos de audio soportados.
        
        Returns:
            Lista de extensiones: ["mp3", "wav", "ogg", "m4a"]
        """
        pass
