"""
Script para limpiar el checkpoint de Redis de una conversación.
Esto resetea el estado del bot para ese usuario.
"""
import sys
sys.path.insert(0, "/home/poderoso/Escritorio/RevForge Ops Bot/revforge-rlrs")

import httpx
from app.core.config import settings


def clear_conversation_checkpoints(phone_number: str = None, conversation_id: str = None):
    """
    Limpia checkpoints de Redis para una conversación o teléfono.
    """
    print("🔧 Conectando a Redis...")
    
    # Headers para Upstash REST API
    headers = {
        "Authorization": f"Bearer {settings.upstash_redis_token}",
        "Content-Type": "application/json"
    }
    
    base_url = settings.upstash_redis_url
    
    # Si tenemos conversation_id, borrar ese checkpoint específico
    if conversation_id:
        key = f"checkpoint:{conversation_id}"
        print(f"🗑️  Borrando checkpoint: {key}")
        
        response = httpx.post(
            base_url,
            headers=headers,
            json=["DEL", key]
        )
        print(f"   Resultado: {response.json()}")
        
        # También borrar writes
        key_writes = f"checkpoint_writes:{conversation_id}"
        response = httpx.post(
            base_url,
            headers=headers,
            json=["DEL", key_writes]
        )
        print(f"   Writes borrados: {response.json()}")
    
    # Listar todas las keys de checkpoint
    print("\n📋 Listando checkpoints existentes...")
    response = httpx.post(
        base_url,
        headers=headers,
        json=["KEYS", "checkpoint:*"]
    )
    keys = response.json().get("result", [])
    print(f"   Encontrados: {len(keys)} checkpoints")
    
    if keys and len(keys) < 10:
        for k in keys:
            print(f"   - {k}")
    
    # Preguntar si borrar todos
    if keys and not conversation_id:
        print("\n⚠️  Para borrar TODOS los checkpoints, ejecuta:")
        print(f"   python scripts/clear_redis_checkpoints.py --all")
    
    return True


def clear_all_checkpoints():
    """Borra TODOS los checkpoints de Redis"""
    print("🔧 Conectando a Redis...")
    
    headers = {
        "Authorization": f"Bearer {settings.upstash_redis_token}",
        "Content-Type": "application/json"
    }
    
    base_url = settings.upstash_redis_url
    
    # Obtener todas las keys
    response = httpx.post(
        base_url,
        headers=headers,
        json=["KEYS", "checkpoint*"]
    )
    keys = response.json().get("result", [])
    
    print(f"🗑️  Borrando {len(keys)} checkpoints...")
    
    for key in keys:
        response = httpx.post(
            base_url,
            headers=headers,
            json=["DEL", key]
        )
        print(f"   ✓ {key}")
    
    print("\n✅ Todos los checkpoints borrados")
    print("   Ahora el bot empezará conversaciones frescas")
    return True


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser()
    parser.add_argument("--all", action="store_true", help="Borrar TODOS los checkpoints")
    parser.add_argument("--conv", type=str, help="ID de conversación específica")
    
    args = parser.parse_args()
    
    if args.all:
        clear_all_checkpoints()
    elif args.conv:
        clear_conversation_checkpoints(conversation_id=args.conv)
    else:
        clear_conversation_checkpoints()
