"""
OpenAI Embeddings Adapter.
Genera embeddings usando OpenAI API.
"""
from typing import List
from openai import AsyncOpenAI

from app.utils.logger import log


class OpenAIEmbeddingsAdapter:
    """Genera embeddings con OpenAI"""
    
    def __init__(self, api_key: str, model: str = "text-embedding-3-small"):
        """
        Inicializa adaptador de embeddings.
        
        Args:
            api_key: OpenAI API key
            model: Modelo de embeddings (text-embedding-3-small o text-embedding-ada-002)
        """
        self.client = AsyncOpenAI(api_key=api_key)
        self.model = model
        
        log.info(f"🔤 OpenAI Embeddings Adapter initialized - Model: {model}")
    
    async def generate_embedding(self, text: str) -> List[float]:
        """
        Genera embedding para un texto.
        
        Args:
            text: Texto a convertir en embedding
        
        Returns:
            Vector de 1536 dimensiones
        """
        response = await self.client.embeddings.create(
            input=text,
            model=self.model
        )
        
        return response.data[0].embedding
    
    async def generate_embeddings_batch(self, texts: List[str]) -> List[List[float]]:
        """
        Genera embeddings para múltiples textos (más eficiente).
        
        Args:
            texts: Lista de textos
        
        Returns:
            Lista de vectores
        """
        response = await self.client.embeddings.create(
            input=texts,
            model=self.model
        )
        
        return [item.embedding for item in response.data]
    
    def get_dimension(self) -> int:
        """Retorna dimensión del embedding"""
        if "3-small" in self.model:
            return 1536
        elif "3-large" in self.model:
            return 3072
        else:  # ada-002
            return 1536
