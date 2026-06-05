"""
Configuración centralizada del sistema R-LRS.
"""
from pydantic_settings import BaseSettings, SettingsConfigDict
from functools import lru_cache
from typing import Optional, Literal


class Settings(BaseSettings):
    """Settings del sistema"""
    
    # ============================================
    # TWILIO WHATSAPP
    # ============================================
    twilio_account_sid: str
    twilio_auth_token: str
    twilio_whatsapp_number: str = "+14155238886"
    
    # ============================================
    # OPENAI
    # ============================================
    openai_api_key: str
    
    # ============================================
    # SUPABASE
    # ============================================
    supabase_url: str
    supabase_key: str
    supabase_db_password: Optional[str] = None
    
    # ============================================
    # UPSTASH REDIS
    # ============================================
    upstash_redis_url: str
    upstash_redis_token: str
    
    # ============================================
    # QDRANT
    # ============================================
    qdrant_url: str
    qdrant_api_key: str
    
    # ============================================
    # CLOUDFLARE R2
    # ============================================
    r2_account_id: str
    r2_access_key_id: str
    r2_secret_access_key: str
    r2_bucket_name: str
    r2_endpoint: str
    
    # ============================================
    # APP CONFIG
    # ============================================
    environment: Literal["development", "staging", "production"] = "development"
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"
    
    # ============================================
    # LLM CONFIG
    # ============================================
    default_llm_provider: Literal["openai"] = "openai"
    default_llm_model: str = "gpt-4o-mini"
    default_llm_max_tokens: int = 1000
    default_llm_temperature: float = 0.7
    
    # ============================================
    # STT CONFIG
    # ============================================
    default_stt_model: str = "whisper-1"
    default_stt_language: str = "es"
    
    # ============================================
    # RAG CONFIG
    # ============================================
    rag_top_k: int = 5
    rag_score_threshold: float = 0.7
    rag_collection_prefix: str = "tenant_"
    
    # ============================================
    # METERING CONFIG
    # ============================================
    metering_enabled: bool = True
    metering_log_to_db: bool = True
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )
    
    def is_production(self) -> bool:
        return self.environment == "production"
    
    def is_development(self) -> bool:
        return self.environment == "development"


@lru_cache()
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
