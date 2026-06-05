"""
WhatsApp Client Interface.
Define contrato para clientes de WhatsApp.
"""
from abc import ABC, abstractmethod
from typing import Optional


class WhatsAppClientInterface(ABC):
    """Interface para clientes de WhatsApp (Twilio, Meta, etc.)"""
    
    @abstractmethod
    async def send_text_message(
        self,
        to: str,
        message: str
    ) -> dict:
        """
        Envía mensaje de texto.
        
        Args:
            to: Número destino
            message: Texto del mensaje
        
        Returns:
            Dict con sid, status, etc.
        """
        pass
    
    @abstractmethod
    async def send_media_message(
        self,
        to: str,
        media_url: str,
        caption: Optional[str] = None
    ) -> dict:
        """
        Envía mensaje con media.
        
        Args:
            to: Número destino
            media_url: URL del archivo
            caption: Texto opcional
        
        Returns:
            Dict con sid, status, etc.
        """
        pass
