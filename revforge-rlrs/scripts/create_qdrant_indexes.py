"""
Script para crear índice de payload en Qdrant para filtrar por ciudad.
EJECUTAR UNA VEZ para habilitar filtros de ciudad.
"""
import sys
sys.path.insert(0, "/home/poderoso/Escritorio/RevForge Ops Bot/revforge-rlrs")

from qdrant_client import QdrantClient
from qdrant_client.models import PayloadSchemaType

# Usar configuración de la app
from app.core.config import settings

# Colección a indexar
COLLECTION_NAME = "tenant_abe1ba42-0b74-48c5-a3be-9de44a6b544b_properties"


def create_city_index():
    """Crea índice para el campo 'city' en Qdrant"""
    print("🔧 Conectando a Qdrant...")
    print(f"   URL: {settings.qdrant_url[:50]}...")
    
    client = QdrantClient(url=settings.qdrant_url, api_key=settings.qdrant_api_key)
    
    # Verificar colección
    collections = [c.name for c in client.get_collections().collections]
    print(f"📦 Colecciones: {collections}")
    
    if COLLECTION_NAME not in collections:
        print(f"❌ Colección {COLLECTION_NAME} no encontrada")
        return False
    
    # Crear índice para 'city'
    print("🔧 Creando índice para 'city'...")
    
    try:
        client.create_payload_index(
            collection_name=COLLECTION_NAME,
            field_name="city",
            field_schema=PayloadSchemaType.KEYWORD
        )
        print("✅ Índice 'city' creado exitosamente")
    except Exception as e:
        if "already exists" in str(e).lower():
            print("ℹ️  Índice 'city' ya existe")
        else:
            print(f"❌ Error creando índice: {e}")
            
    # Crear índice para 'operation_type' también
    print("🔧 Creando índice para 'operation_type'...")
    try:
        client.create_payload_index(
            collection_name=COLLECTION_NAME,
            field_name="operation_type",
            field_schema=PayloadSchemaType.KEYWORD
        )
        print("✅ Índice 'operation_type' creado")
    except Exception as e:
        if "already exists" in str(e).lower():
            print("ℹ️  Índice 'operation_type' ya existe")
        else:
            print(f"⚠️  Error: {e}")
    
    # Verificar puntos existentes
    print("\n📊 Verificando datos...")
    try:
        points, _ = client.scroll(
            collection_name=COLLECTION_NAME,
            limit=5,
            with_payload=True
        )
        
        if points:
            print(f"✅ Encontrados {len(points)} puntos")
            for p in points[:2]:
                city = p.payload.get("city", "NO CITY")
                print(f"   - ID: {p.id} | City: {city}")
        else:
            print("⚠️  No hay puntos en la colección")
            
    except Exception as e:
        print(f"⚠️  Error verificando: {e}")
    
    return True


if __name__ == "__main__":
    create_city_index()
