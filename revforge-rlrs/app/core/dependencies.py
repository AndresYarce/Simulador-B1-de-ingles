"""
FastAPI Dependency Injection.
"""
from functools import lru_cache
from typing import Annotated
from fastapi import Depends

from app.core.config import settings
from app.domain.interfaces.llm_service import LLMServiceInterface
from app.domain.interfaces.stt_service import STTServiceInterface
from app.infrastructure.ai.openai_llm_adapter import OpenAILLMAdapter
from app.infrastructure.ai.openai_stt_adapter import OpenAISTTAdapter
from app.infrastructure.whatsapp.twilio_client import TwilioWhatsAppClient
from app.utils.logger import log


@lru_cache()
def get_llm_service() -> LLMServiceInterface:
    log.info("🔌 Using OpenAI LLM Service")
    return OpenAILLMAdapter(
        api_key=settings.openai_api_key,
        model=settings.default_llm_model,
        max_tokens=settings.default_llm_max_tokens,
        temperature=settings.default_llm_temperature
    )


@lru_cache()
def get_stt_service() -> STTServiceInterface:
    log.info("🔌 Using OpenAI Whisper STT Service")
    return OpenAISTTAdapter(
        api_key=settings.openai_api_key,
        model=settings.default_stt_model
    )


@lru_cache()
def get_whatsapp_client() -> TwilioWhatsAppClient:
    log.info("🔌 Using Twilio WhatsApp Client")
    return TwilioWhatsAppClient(
        account_sid=settings.twilio_account_sid,
        auth_token=settings.twilio_auth_token,
        whatsapp_number=settings.twilio_whatsapp_number
    )


LLMService = Annotated[LLMServiceInterface, Depends(get_llm_service)]
STTService = Annotated[STTServiceInterface, Depends(get_stt_service)]
WhatsAppClient = Annotated[TwilioWhatsAppClient, Depends(get_whatsapp_client)]
