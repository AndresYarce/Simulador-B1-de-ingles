"""
Cliente para WhatsApp Business API (Meta).
Envía mensajes a través de la Cloud API.
"""
import httpx
from typing import Optional
from app.core.config import settings
from app.core.exceptions import WhatsAppAPIError
from app.utils.logger import log


class MetaWhatsAppClient:
    """
    Cliente para enviar mensajes por WhatsApp Business API.
    """
    
    def __init__(self):
        """Inicializa cliente con configuración de .env"""
        self.base_url = settings.get_whatsapp_api_url()
        self.phone_id = settings.whatsapp_phone_id
        self.token = settings.whatsapp_token
        
        log.info(f"📱 WhatsApp Client initialized - Phone ID: {self.phone_id[:10]}...")
    
    async def send_text_message(
        self,
        to: str,
        message: str,
        preview_url: bool = False
    ) -> dict:
        """
        Envía mensaje de texto.
        
        Args:
            to: Número del destinatario (sin +)
            message: Texto del mensaje
            preview_url: Si debe mostrar preview de URLs
        
        Returns:
            Response de Meta API
        
        Raises:
            WhatsAppAPIError: Si falla el envío
        """
        url = f"{self.base_url}/{self.phone_id}/messages"
        
        headers = {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "messaging_product": "whatsapp",
            "recipient_type": "individual",
            "to": to,
            "type": "text",
            "text": {
                "preview_url": preview_url,
                "body": message
            }
        }
        
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(url, json=payload, headers=headers)
                response.raise_for_status()
                
                data = response.json()
                log.success(f"📤 Mensaje enviado a {to[:8]}...")
                return data
        
        except httpx.HTTPStatusError as e:
            log.error(f"❌ WhatsApp API error: {e.response.text}")
            raise WhatsAppAPIError(
                message=e.response.text,
                status_code=e.response.status_code
            )
        except Exception as e:
            log.error(f"❌ Error enviando mensaje: {e}")
            raise WhatsAppAPIError(str(e))
    
    async def mark_as_read(self, message_id: str):
        """
        Marca mensaje como leído.
        
        Args:
            message_id: ID del mensaje a marcar
        """
        url = f"{self.base_url}/{self.phone_id}/messages"
        
        headers = {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "messaging_product": "whatsapp",
            "status": "read",
            "message_id": message_id
        }
        
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                await client.post(url, json=payload, headers=headers)
                log.debug(f"✓ Mensaje {message_id[:10]}... marcado como leído")
        except Exception as e:
            log.warning(f"No se pudo marcar como leído: {e}")
            # No es crítico, continuar
