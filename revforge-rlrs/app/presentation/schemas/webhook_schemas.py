"""
Pydantic schemas para webhooks de WhatsApp.
Validación de payloads de Meta Business API.
"""
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any


class WhatsAppText(BaseModel):
    """Mensaje de texto"""
    body: str


class WhatsAppAudio(BaseModel):
    """Mensaje de audio"""
    id: str
    mime_type: str


class WhatsAppImage(BaseModel):
    """Mensaje de imagen"""
    id: str
    mime_type: str
    caption: Optional[str] = None


class WhatsAppMessage(BaseModel):
    """Mensaje de WhatsApp"""
    from_: str = Field(alias="from")
    id: str
    timestamp: str
    type: str  # text, audio, image, etc.
    
    text: Optional[WhatsAppText] = None
    audio: Optional[WhatsAppAudio] = None
    image: Optional[WhatsAppImage] = None


class WhatsAppMetadata(BaseModel):
    """Metadata del webhook"""
    display_phone_number: str
    phone_number_id: str


class WhatsAppValue(BaseModel):
    """Value del webhook"""
    messaging_product: str
    metadata: WhatsAppMetadata
    contacts: Optional[List[Dict[str, Any]]] = None
    messages: Optional[List[WhatsAppMessage]] = None
    statuses: Optional[List[Dict[str, Any]]] = None  # Status updates


class WhatsAppChange(BaseModel):
    """Change del webhook"""
    value: WhatsAppValue
    field: str


class WhatsAppEntry(BaseModel):
    """Entry del webhook"""
    id: str
    changes: List[WhatsAppChange]


class WhatsAppWebhook(BaseModel):
    """
    Webhook completo de WhatsApp.
    Este es el payload que Meta envía.
    """
    object: str  # "whatsapp_business_account"
    entry: List[WhatsAppEntry]
    
    def get_first_message(self) -> Optional[WhatsAppMessage]:
        """Helper: Obtiene el primer mensaje del webhook"""
        if not self.entry:
            return None
        
        changes = self.entry[0].changes
        if not changes:
            return None
        
        messages = changes[0].value.messages
        if not messages:
            return None
        
        return messages[0]
    
    def get_phone_number_id(self) -> Optional[str]:
        """Helper: Obtiene phone_number_id del webhook"""
        if not self.entry or not self.entry[0].changes:
            return None
        
        return self.entry[0].changes[0].value.metadata.phone_number_id


class WhatsAppVerification(BaseModel):
    """Query params para verificación de webhook"""
    hub_mode: str = Field(alias="hub.mode")
    hub_verify_token: str = Field(alias="hub.verify_token")
    hub_challenge: str = Field(alias="hub.challenge")
