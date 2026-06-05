"""
Sistema de logging centralizado para R-LRS.
Usa Loguru para logs estructurados y colorizados.
"""
from loguru import logger
import sys
from pathlib import Path
from app.core.config import settings


def setup_logger():
    """
    Configura el logger del sistema.
    
    - Development: Solo consola, colorizado, nivel DEBUG
    - Production: Consola + archivo rotativo, nivel INFO
    """
    # Remover handler por defecto de loguru
    logger.remove()
    
    # Determinar nivel de log
    log_level = settings.log_level
    
    # ============================================
    # HANDLER: CONSOLA (siempre activo)
    # ============================================
    logger.add(
        sys.stdout,
        colorize=True,
        format=(
            "<green>{time:YYYY-MM-DD HH:mm:ss}</green> | "
            "<level>{level: <8}</level> | "
            "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> | "
            "<level>{message}</level>"
        ),
        level=log_level,
        backtrace=True,  # Mostrar traceback completo en errores
        diagnose=True    # Mostrar variables en errores
    )
    
    # ============================================
    # HANDLER: ARCHIVO (solo en producción)
    # ============================================
    if settings.is_production():
        # Crear carpeta de logs si no existe
        log_path = Path("logs")
        log_path.mkdir(exist_ok=True)
        
        # Log general (rotativo)
        logger.add(
            "logs/rlrs_{time:YYYY-MM-DD}.log",
            rotation="500 MB",      # Rotar al llegar a 500MB
            retention="30 days",    # Mantener logs 30 días
            compression="zip",      # Comprimir logs antiguos
            format=(
                "{time:YYYY-MM-DD HH:mm:ss} | "
                "{level: <8} | "
                "{name}:{function}:{line} | "
                "{message}"
            ),
            level="INFO",
            backtrace=False,
            diagnose=False
        )
        
        # Log de errores (separado)
        logger.add(
            "logs/errors_{time:YYYY-MM-DD}.log",
            rotation="100 MB",
            retention="90 days",
            compression="zip",
            level="ERROR",
            backtrace=True,
            diagnose=True
        )
    
    # Log inicial
    logger.info("="*60)
    logger.success(f"🚀 R-LRS Logger initialized")
    logger.info(f"Environment: {settings.environment}")
    logger.info(f"Log Level: {log_level}")
    logger.info("="*60)
    
    return logger


# Inicializar logger al importar el módulo
log = setup_logger()


# ============================================
# HELPER FUNCTIONS
# ============================================

def log_llm_call(model: str, tokens_input: int, tokens_output: int, cost: float, tenant_id: str):
    """Log específico para llamadas LLM"""
    log.info(
        f"💰 LLM Call | Tenant: {tenant_id} | Model: {model} | "
        f"Tokens: {tokens_input}→{tokens_output} | Cost: ${cost:.6f}"
    )


def log_stt_call(duration_seconds: float, cost: float, tenant_id: str):
    """Log específico para transcripciones STT"""
    log.info(
        f"🎤 STT Call | Tenant: {tenant_id} | "
        f"Duration: {duration_seconds:.2f}s | Cost: ${cost:.6f}"
    )


def log_rag_search(query: str, results_count: int, tenant_id: str):
    """Log específico para búsquedas RAG"""
    log.debug(
        f"🔍 RAG Search | Tenant: {tenant_id} | "
        f"Query: '{query[:50]}...' | Results: {results_count}"
    )


def log_whatsapp_message(direction: str, phone: str, message_type: str):
    """Log específico para mensajes de WhatsApp"""
    emoji = "📥" if direction == "incoming" else "📤"
    log.info(
        f"{emoji} WhatsApp {direction.capitalize()} | "
        f"Phone: {phone} | Type: {message_type}"
    )
