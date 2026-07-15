from __future__ import annotations

import logging
import time
from collections.abc import AsyncGenerator
from typing import Any, Optional

import tiktoken
from openai import AsyncOpenAI, AsyncStream
from openai.types.chat import ChatCompletion, ChatCompletionChunk

from app.core.config import settings

logger = logging.getLogger(__name__)

_COST_PER_TOKEN: dict[str, dict[str, float]] = {
    "gpt-4o": {"input": 2.50 / 1_000_000, "output": 10.00 / 1_000_000},
    "gpt-4o-mini": {"input": 0.15 / 1_000_000, "output": 0.60 / 1_000_000},
    "gpt-4-turbo": {"input": 10.00 / 1_000_000, "output": 30.00 / 1_000_000},
    "text-embedding-3-small": {"input": 0.02 / 1_000_000, "output": 0.00},
    "text-embedding-3-large": {"input": 0.13 / 1_000_000, "output": 0.00},
}


class AIClient:
    def __init__(self) -> None:
        kwargs: dict[str, Any] = {"api_key": settings.OPENAI_API_KEY}
        if settings.OPENAI_BASE_URL:
            kwargs["base_url"] = settings.OPENAI_BASE_URL
        self._client = AsyncOpenAI(**kwargs)
        self._default_model = settings.OPENAI_DEFAULT_MODEL
        self._embedding_model = settings.OPENAI_EMBEDDING_MODEL
        self._default_max_tokens = settings.OPENAI_MAX_TOKENS
        self._default_temperature = settings.OPENAI_TEMPERATURE
        logger.info("AIClient initialized: model=%s", self._default_model)

    async def chat_completion(
        self,
        messages: list[dict[str, str]],
        model: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        **kwargs: Any,
    ) -> ChatCompletion:
        response = await self._client.chat.completions.create(
            model=model or self._default_model,
            messages=messages,
            temperature=temperature or self._default_temperature,
            max_tokens=max_tokens or self._default_max_tokens,
            **kwargs,
        )
        self._log_usage(response)
        return response

    async def stream_chat(
        self,
        messages: list[dict[str, str]],
        model: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        **kwargs: Any,
    ) -> AsyncGenerator[str, None]:
        stream: AsyncStream[ChatCompletionChunk] = await self._client.chat.completions.create(
            model=model or self._default_model,
            messages=messages,
            temperature=temperature or self._default_temperature,
            max_tokens=max_tokens or self._default_max_tokens,
            stream=True,
            stream_options={"include_usage": True},
            **kwargs,
        )
        async for chunk in stream:
            delta = chunk.choices[0].delta if chunk.choices else None
            if delta and delta.content:
                yield delta.content

    async def create_embeddings(
        self,
        texts: list[str],
        model: Optional[str] = None,
    ) -> list[list[float]]:
        model = model or self._embedding_model
        response = await self._client.embeddings.create(
            model=model,
            input=texts,
        )
        cost = self._calculate_cost(response.usage.total_tokens, model)
        logger.debug("Embedding cost: $%.6f (%d tokens)", cost, response.usage.total_tokens)
        return [item.embedding for item in response.data]

    async def summarize(
        self,
        text: str,
        max_length: Optional[int] = None,
        model: Optional[str] = None,
    ) -> str:
        system_prompt = (
            "You are a precise summarizer. Provide a clear, concise summary "
            "that captures the key points of the following text."
        )
        if max_length:
            system_prompt += f" Keep the summary under {max_length} characters."

        response = await self.chat_completion(
            model=model or self._default_model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": text},
            ],
            max_tokens=max_length if max_length else 1024,
        )
        return response.choices[0].message.content or ""

    async def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        model: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> str:
        messages: list[dict[str, str]] = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        response = await self.chat_completion(
            model=model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
        )
        return response.choices[0].message.content or ""

    def count_tokens(self, text: str, model: Optional[str] = None) -> int:
        model_name = model or self._default_model
        try:
            encoding = tiktoken.encoding_for_model(model_name)
        except KeyError:
            encoding = tiktoken.get_encoding("cl100k_base")
        return len(encoding.encode(text))

    def calculate_cost(self, model: str, input_tokens: int, output_tokens: int) -> float:
        return self._calculate_cost(input_tokens + output_tokens, model, input_tokens=input_tokens)

    def _calculate_cost(
        self,
        total_tokens: int,
        model: str,
        input_tokens: Optional[int] = None,
    ) -> float:
        rates = _COST_PER_TOKEN.get(model)
        if rates is None:
            logger.warning("Unknown model '%s' for cost calculation", model)
            return 0.0
        if input_tokens is not None:
            return rates["input"] * input_tokens + rates["output"] * (total_tokens - input_tokens)
        return rates["input"] * total_tokens

    def _log_usage(self, response: Any) -> None:
        try:
            usage = response.usage
            if usage:
                model = response.model
                input_cost = self._calculate_cost(usage.prompt_tokens, model, input_tokens=usage.prompt_tokens)
                output_cost = self._calculate_cost(usage.completion_tokens, model, input_tokens=usage.prompt_tokens)
                total_cost = input_cost + output_cost
                logger.info(
                    "AI request: model=%s prompt=%d completion=%d total=%d cost=$%.6f",
                    model, usage.prompt_tokens, usage.completion_tokens,
                    usage.total_tokens, total_cost,
                )
        except Exception:
            pass


ai_client = AIClient()
