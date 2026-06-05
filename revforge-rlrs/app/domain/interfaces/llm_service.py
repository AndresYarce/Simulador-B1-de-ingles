"""
Interfaz para LLM Service (AI Agnostic).
CRÍTICO: Esta interfaz garantiza el desacoplamiento de OpenAI.

Cualquier proveedor (OpenAI, Anthropic, DeepSeek, Llama local)
DEBE implementar esta interfaz.
"""
from abc import ABC, abstractmethod
from typing import List, Dict, Optional


class LLMServiceInterface(ABC):
    """
    Contrato que DEBE cumplir cualquier proveedor de LLM.
    
    Los nodos de LangGraph llaman a estos métodos,
    NO a librerías específicas de OpenAI/Anthropic.
    """
    
    @abstractmethod
    async def generate_response(
        self,
        messages: List[Dict[str, str]],
        system_prompt: Optional[str] = None,
        context: Optional[str] = None,
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None
    ) -> Dict:
        """
        Genera respuesta usando el LLM.
        
        Args:
            messages: Lista de mensajes en formato:
                      [{"role": "user", "content": "..."}, ...]
            system_prompt: Prompt de sistema (instrucciones)
            context: Contexto adicional (ej: resultados de RAG)
            max_tokens: Límite de tokens de respuesta
            temperature: 0.0-1.0 (creatividad)
        
        Returns:
            {
                "content": str,              # Texto generado
                "tokens_used": int,          # Total de tokens
                "tokens_input": int,         # Tokens de input
                "tokens_output": int,        # Tokens de output
                "cost_usd": float,           # Costo en USD
                "model": str,                # Modelo usado
                "finish_reason": str         # "stop", "length", etc.
            }
        
        Raises:
            LLMError: Si hay error en la generación
        """
        pass
    
    @abstractmethod
    async def estimate_tokens(self, text: str) -> int:
        """
        Estima cantidad de tokens de un texto.
        Útil para calcular si cabe en el context window.
        
        Args:
            text: Texto a estimar
        
        Returns:
            Cantidad aproximada de tokens
        """
        pass
    
    @abstractmethod
    def calculate_cost(self, tokens_input: int, tokens_output: int) -> float:
        """
        Calcula costo en USD.
        Cada proveedor tiene sus propios precios.
        
        Args:
            tokens_input: Tokens de entrada (prompt)
            tokens_output: Tokens de salida (respuesta)
        
        Returns:
            Costo total en USD
        """
        pass
    
    @abstractmethod
    def get_model_info(self) -> Dict:
        """
        Retorna información del modelo configurado.
        
        Returns:
            {
                "provider": "openai",
                "model": "gpt-4o-mini",
                "max_tokens": 128000,
                "supports_functions": True
            }
        """
        pass
