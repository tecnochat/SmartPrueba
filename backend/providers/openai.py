"""OpenAI provider."""

from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Any

from openai import OpenAI

from providers.base import BaseProvider

OPENAI_MODEL: str = "gpt-4o-mini"


class OpenAIProvider(BaseProvider):
    """AI provider for OpenAI models."""

    def __init__(self, api_key: str) -> None:
        """Initialize the OpenAI client.

        Args:
            api_key: OpenAI API key.
        """
        self._client = OpenAI(api_key=api_key, timeout=60.0)

    @property
    def name(self) -> str:
        return "openai"

    def generate_response(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]] | None = None,
    ) -> str:
        """Send a chat completion request to OpenAI and return the text response.

        Args:
            messages: Message history.
            tools: Optional tool definitions.

        Returns:
            Response text.

        Raises:
            RuntimeError: If the API call fails.
        """
        try:
            kwargs: dict[str, Any] = {
                "model": OPENAI_MODEL,
                "messages": messages,
            }

            if tools:
                kwargs["tools"] = tools

            response = self._client.chat.completions.create(**kwargs)

            choice = response.choices[0]
            message = choice.message

            if message.tool_calls:
                return message.model_dump_json()

            if message.content:
                return message.content

            return ""

        except Exception as exc:
            raise RuntimeError(
                f"OpenAI API call failed: {exc}"
            ) from exc

    async def generate_response_stream(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]] | None = None,
    ) -> AsyncIterator[str]:
        """Stream a chat completion from OpenAI.

        Args:
            messages: Message history.
            tools: Optional tool definitions.

        Yields:
            Response text chunks.

        Raises:
            RuntimeError: If the API call fails.
        """
        try:
            kwargs: dict[str, Any] = {
                "model": OPENAI_MODEL,
                "messages": messages,
                "stream": True,
            }

            if tools:
                kwargs["tools"] = tools

            stream = self._client.chat.completions.create(**kwargs)
            for chunk in stream:
                delta = chunk.choices[0].delta if chunk.choices else None
                if delta and delta.content:
                    yield delta.content

        except Exception as exc:
            raise RuntimeError(
                f"OpenAI streaming API call failed: {exc}"
            ) from exc
