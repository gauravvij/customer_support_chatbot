"""
OpenRouter LLM client with session-based trace logging.
"""
import json
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Generator
import openai

from config import (
    OPENROUTER_API_KEY,
    OPENROUTER_BASE_URL,
    LLM_MODEL,
    LLM_TEMPERATURE,
    LLM_MAX_TOKENS
)
from session_logger import SessionLogger


class LLMClient:
    """OpenRouter client with session-based trace logging."""
    
    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: str = OPENROUTER_BASE_URL,
        model: str = LLM_MODEL,
        temperature: float = LLM_TEMPERATURE,
        max_tokens: int = LLM_MAX_TOKENS,
        session_logger: Optional[SessionLogger] = None
    ):
        self.api_key = api_key or OPENROUTER_API_KEY
        self.base_url = base_url
        self.model = model
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.session_logger = session_logger
        
        # Initialize OpenAI client for OpenRouter
        self.client = openai.OpenAI(
            base_url=base_url,
            api_key=self.api_key
        )
    
    def chat(
        self,
        messages: List[Dict[str, str]],
        system_prompt: Optional[str] = None,
        stream: bool = False
    ) -> Dict:
        """
        Send chat request to LLM with session-based trace logging.
        
        Returns dict with: content, usage, latency_ms, trace_id
        """
        trace_id = f"trace_{datetime.utcnow().strftime('%Y%m%d_%H%M%S_%f')}"
        start_time = time.time()
        
        # Prepare messages
        chat_messages = []
        if system_prompt:
            chat_messages.append({"role": "system", "content": system_prompt})
        chat_messages.extend(messages)
        
        try:
            # Make API call
            if stream:
                response = self._stream_chat(chat_messages)
                content = response
                usage = {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}
            else:
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=chat_messages,
                    temperature=self.temperature,
                    max_tokens=self.max_tokens,
                    stream=False
                )
                content = response.choices[0].message.content
                usage = {
                    "prompt_tokens": response.usage.prompt_tokens if response.usage else 0,
                    "completion_tokens": response.usage.completion_tokens if response.usage else 0,
                    "total_tokens": response.usage.total_tokens if response.usage else 0
                }
            
            latency_ms = int((time.time() - start_time) * 1000)
            
            # Log to session if available
            if self.session_logger:
                self.session_logger.log_llm_call(
                    request_messages=chat_messages,
                    system_prompt=system_prompt,
                    response_content=content,
                    model=self.model,
                    usage=usage,
                    latency_ms=latency_ms
                )
            
            return {
                "content": content,
                "usage": usage,
                "latency_ms": latency_ms,
                "trace_id": trace_id
            }
            
        except Exception as e:
            latency_ms = int((time.time() - start_time) * 1000)
            
            # Log error to session if available
            if self.session_logger:
                self.session_logger.log_llm_call(
                    request_messages=chat_messages,
                    system_prompt=system_prompt,
                    response_content="",
                    model=self.model,
                    usage={"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0},
                    latency_ms=latency_ms,
                    error=str(e)
                )
            
            raise Exception(f"LLM API call failed: {e}")
    
    def _stream_chat(self, messages: List[Dict]) -> str:
        """Handle streaming chat response."""
        response = self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=self.temperature,
            max_tokens=self.max_tokens,
            stream=True
        )
        
        content_parts = []
        for chunk in response:
            if chunk.choices and chunk.choices[0].delta.content:
                content_parts.append(chunk.choices[0].delta.content)
        
        return "".join(content_parts)
    
    def get_stats(self) -> Dict:
        """Get statistics from session logger if available."""
        if self.session_logger:
            return self.session_logger.get_session_summary()
        return {"session_id": None, "message_count": 0, "llm_call_count": 0}
