"""
Main FastAPI Application.
"""
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.utils.logger import log
from app.core.config import settings
from app.infrastructure.database.database import init_db, async_session_maker
from app.infrastructure.database.repositories.tenant_repository import TenantRepository
from app.core.dependencies_vector import init_vector_store
from app.presentation.api.v1 import webhooks


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifecycle manager"""
    # Startup
    log.info("============================================================")
    log.success("🚀 R-LRS FastAPI iniciando...")
    log.info(f"Environment: {settings.environment}")
    log.info(f"Twilio WhatsApp Number: {settings.twilio_whatsapp_number}")
    
    # Initialize database
    log.info("🔄 Inicializando base de datos...")
    await init_db()
    
    # Initialize vector store with properties
    log.info("🔄 Inicializando vector store con propiedades...")
    async with async_session_maker() as session:
        tenant_repo = TenantRepository(session)
        tenant = await tenant_repo.get_default()
        await init_vector_store(str(tenant.id))
    
    log.info("============================================================")
    
    yield
    
    # Shutdown
    log.info("👋 R-LRS detenido")


app = FastAPI(
    title="R-LRS API",
    description="RevForge Lead Routing System",
    version="1.0.0",
    lifespan=lifespan
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routers - SIN PREFIX para que /webhook/whatsapp funcione directo
app.include_router(webhooks.router)

@app.get("/")
async def root():
    return {
        "service": "R-LRS",
        "version": "1.0.0",
        "status": "running"
    }

@app.get("/health")
async def health():
    return {"status": "healthy"}

# Importar router de documents
from app.presentation.api.v1 import documents

# Registrar router
app.include_router(documents.router, prefix="/api/v1")
