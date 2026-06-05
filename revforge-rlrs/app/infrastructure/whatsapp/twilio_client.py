"""
Twilio WhatsApp Client.
Implementación concreta de WhatsAppClientInterface usando Twilio API.
"""
import httpx
from typing import Optional

from app.domain.interfaces.whatsapp_client import WhatsAppClientInterface
from app.core.exceptions import WhatsAppAPIError
from app.utils.logger import log


class TwilioWhatsAppClient(WhatsAppClientInterface):
    """Cliente WhatsApp usando Twilio API"""
    
    def __init__(
        self,
        account_sid: str,
        auth_token: str,
        whatsapp_number: str
    ):
        self.account_sid = account_sid
        self.auth_token = auth_token
        self.whatsapp_number = whatsapp_number
        self.base_url = f"https://api.twilio.com/2010-04-01/Accounts/{account_sid}"
        
        log.info(f"📱 Twilio WhatsApp Client initialized - Number: {whatsapp_number}")
    
    async def send_text_message(
        self,
        to: str,
        message: str
    ) -> dict:
        """
        Envía mensaje de texto vía Twilio.
        
        Args:
            to: Número destino (puede venir con o sin +)
            message: Texto del mensaje
        """
        try:
            # Normalizar número: asegurar que tenga + al inicio
            to_normalized = to.strip()
            if not to_normalized.startswith('+'):
                to_normalized = f"+{to_normalized}"
            
            # Formato WhatsApp de Twilio
            to_whatsapp = f"whatsapp:{to_normalized}"
            from_whatsapp = f"whatsapp:{self.whatsapp_number}"
            
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{self.base_url}/Messages.json",
                    auth=(self.account_sid, self.auth_token),
                    data={
                        "From": from_whatsapp,
                        "To": to_whatsapp,
                        "Body": message
                    }
                )
                
                response.raise_for_status()
                data = response.json()
                
                log.success(f"📤 Mensaje enviado a {to[:10]}... | SID: {data['sid'][:10]}")
                
                return {
                    "sid": data["sid"],
                    "status": data["status"],
                    "to": to_normalized
                }
        
        except httpx.HTTPStatusError as e:
            error_detail = e.response.text
            log.error(f"❌ Twilio API error ({e.response.status_code}): {error_detail}")
            raise WhatsAppAPIError(
                message=error_detail,
                status_code=e.response.status_code
            )
        except Exception as e:
            log.error(f"❌ Error enviando mensaje WhatsApp: {e}")
            raise WhatsAppAPIError(message=str(e))
    
    async def send_media_message(
        self,
        to: str,
        media_url: str,
        caption: Optional[str] = None
    ) -> dict:
        """Envía mensaje con media (imagen, audio, etc.)"""
        try:
            # Normalizar número
            to_normalized = to.strip()
            if not to_normalized.startswith('+'):
                to_normalized = f"+{to_normalized}"
            
            to_whatsapp = f"whatsapp:{to_normalized}"
            from_whatsapp = f"whatsapp:{self.whatsapp_number}"
            
            data = {
                "From": from_whatsapp,
                "To": to_whatsapp,
                "MediaUrl": media_url
            }
            
            if caption:
                data["Body"] = caption
            
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{self.base_url}/Messages.json",
                    auth=(self.account_sid, self.auth_token),
                    data=data
                )
                
                response.raise_for_status()
                response_data = response.json()
                
                log.success(f"📤 Media enviado a {to[:10]}... | SID: {response_data['sid'][:10]}")
                
                return {
                    "sid": response_data["sid"],
                    "status": response_data["status"],
                    "to": to_normalized
                }
        
        except httpx.HTTPStatusError as e:
            error_detail = e.response.text
            log.error(f"❌ Twilio API error ({e.response.status_code}): {error_detail}")
            raise WhatsAppAPIError(
                message=error_detail,
                status_code=e.response.status_code
            )
        except Exception as e:
            log.error(f"❌ Error enviando media WhatsApp: {e}")
            raise WhatsAppAPIError(message=str(e))
