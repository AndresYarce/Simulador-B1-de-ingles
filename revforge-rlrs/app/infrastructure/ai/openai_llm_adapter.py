"""
Adaptador OpenAI para LLM Service.
Implementación concreta de LLMServiceInterface usando OpenAI API.
"""
from typing import List, Dict, Optional
import tiktoken
from openai import AsyncOpenAI

from app.domain.interfaces.llm_service import LLMServiceInterface
from app.core.exceptions import LLMError
from app.utils.logger import log


class OpenAILLMAdapter(LLMServiceInterface):
    """
    Implementación de LLMServiceInterface usando OpenAI.
    
    Soporta modelos:
    - gpt-4o-mini (default, más económico)
    - gpt-4o (más capaz)
    - gpt-4-turbo
    """
    
    # Pricing por modelo (USD por 1M tokens)
    PRICING = {
        "gpt-4o-mini": {"input": 0.150, "output": 0.600},
        "gpt-4o": {"input": 2.50, "output": 10.00},
        "gpt-4-turbo": {"input": 10.00, "output": 30.00},
    }
    
    def __init__(
        self,
        api_key: str,
        model: str = "gpt-4o-mini",
        max_tokens: int = 1000,
        temperature: float = 0.7
    ):
        """
        Inicializa adaptador OpenAI.
        
        Args:
            api_key: OpenAI API key
            model: Modelo a usar
            max_tokens: Límite de tokens de respuesta
            temperature: 0.0-1.0 (creatividad)
        """
        self.client = AsyncOpenAI(api_key=api_key)
        self.model = model
        self.max_tokens = max_tokens
        self.temperature = temperature
        
        # Tokenizer para estimaciones
        try:
            self.encoding = tiktoken.encoding_for_model(model)
        except KeyError:
            # Fallback si el modelo no está en tiktoken
            self.encoding = tiktoken.get_encoding("cl100k_base")
        
        log.info(f"🤖 OpenAI LLM Adapter initialized - Model: {model}")
    
    async def generate_response(
        self,
        messages: List[Dict[str, str]],
        system_prompt: Optional[str] = None,
        context: Optional[str] = None,
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None
    ) -> Dict:
        """
        Genera respuesta usando OpenAI Chat Completions.
        
        Implementa: LLMServiceInterface.generate_response()
        """
        try:
            # Construir mensajes para OpenAI
            openai_messages = []
            
            # System prompt (si existe)
            if system_prompt:
                openai_messages.append({
                    "role": "system",
                    "content": system_prompt
                })
            
            # Context de RAG (si existe)
            if context:
                openai_messages.append({
                    "role": "system",
                    "content": f"Contexto relevante:\n{context}"
                })
            
            # Mensajes de conversación
            openai_messages.extend(messages)
            
            # Parámetros (usar defaults si no se especifican)
            max_tokens = max_tokens or self.max_tokens
            temperature = temperature or self.temperature
            
            # Llamada a OpenAI
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=openai_messages,
                max_tokens=max_tokens,
                temperature=temperature
            )
            
            # Extraer datos
            content = response.choices[0].message.content
            tokens_input = response.usage.prompt_tokens
            tokens_output = response.usage.completion_tokens
            tokens_total = response.usage.total_tokens
            finish_reason = response.choices[0].finish_reason
            
            # Calcular costo
            cost = self.calculate_cost(tokens_input, tokens_output)
            
            # Log
            log.debug(
                f"OpenAI response - Model: {self.model} | "
                f"Tokens: {tokens_input}→{tokens_output} | "
                f"Cost: ${cost:.6f}"
            )
            
            return {
                "content": content,
                "tokens_used": tokens_total,
                "tokens_input": tokens_input,
                "tokens_output": tokens_output,
                "cost_usd": cost,
                "model": self.model,
                "finish_reason": finish_reason
            }
        
        except Exception as e:
            log.error(f"OpenAI LLM error: {str(e)}")
            raise LLMError(
                message=str(e),
                provider="openai",
                model=self.model
            )
    
    async def estimate_tokens(self, text: str) -> int:
        """
        Estima tokens usando tiktoken.
        
        Implementa: LLMServiceInterface.estimate_tokens()
        """
        try:
            return len(self.encoding.encode(text))
        except Exception as e:
            log.warning(f"Token estimation failed: {e}, using fallback")
            # Fallback: ~4 chars = 1 token (aproximación)
            return len(text) // 4
    
    def calculate_cost(self, tokens_input: int, tokens_output: int) -> float:
        """
        Calcula costo según pricing de OpenAI.
        
        Implementa: LLMServiceInterface.calculate_cost()
        """
        if self.model not in self.PRICING:
            log.warning(f"Pricing unknown for model {self.model}, using gpt-4o-mini pricing")
            pricing = self.PRICING["gpt-4o-mini"]
        else:
            pricing = self.PRICING[self.model]
        
        cost_input = (tokens_input / 1_000_000) * pricing["input"]
        cost_output = (tokens_output / 1_000_000) * pricing["output"]
        
        return cost_input + cost_output
    
    def get_model_info(self) -> Dict:
        """
        Retorna info del modelo.
        
        Implementa: LLMServiceInterface.get_model_info()
        """
        return {
            "provider": "openai",
            "model": self.model,
            "max_tokens": self.max_tokens,
            "temperature": self.temperature,
            "supports_functions": True,
            "supports_vision": "gpt-4" in self.model or "gpt-4o" in self.model
        }
