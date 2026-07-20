"""Abstract base class for AI providers."""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import AsyncIterator
from typing import Any


class BaseProvider(ABC):
    """Abstract base class for all AI providers."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Provider name identifier."""
        ...

    @abstractmethod
    def generate_response(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]] | None = None,
    ) -> str:
        """Send a chat completion request and return the text response.

        Args:
            messages: List of message dicts with 'role' and 'content' keys.
            tools: Optional list of tool definitions in OpenAI-compatible format.

        Returns:
            The response text content.

        Raises:
            RuntimeError: If the API call fails.
        """
        ...

    def generate(
        self,
        prompt: str,
        system_prompt: str = "",
        conversation_id: str | None = None,
        tools: list[dict[str, Any]] | None = None,
    ) -> str:
        """Convenience method: wraps a prompt + system_prompt into a messages list
        and calls ``generate_response``.

        This exists so the AgentRuntime can talk to providers without worrying
        about the messages-list format.
        """
        messages: list[dict[str, Any]] = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        return self.generate_response(messages=messages, tools=tools)

    async def generate_response_stream(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]] | None = None,
    ) -> AsyncIterator[str]:
        """Stream a chat completion response.

        The default implementation yields the full response as a single chunk.
        Override this in subclasses to enable true streaming.

        Args:
            messages: List of message dicts with 'role' and 'content' keys.
            tools: Optional list of tool definitions in OpenAI-compatible format.

        Yields:
            Content chunks as they arrive (or the full response at once).
        """
        result = self.generate_response(messages=messages, tools=tools)
        yield result
