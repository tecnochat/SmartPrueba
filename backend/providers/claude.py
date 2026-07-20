"""Claude (Anthropic) AI provider."""

from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Any

from anthropic import Anthropic

from providers.base import BaseProvider

CLAUDE_MODEL: str = "claude-sonnet-4-20250514"


def _convert_tools(
    tools: list[dict[str, Any]],
) -> list[dict[str, Any]] | None:
    """Convert OpenAI-compatible tool definitions to Anthropic tool format.

    Args:
        tools: Tool definitions in OpenAI-compatible format.

    Returns:
        Anthropic-style tool list, or None.
    """
    if not tools:
        return None

    converted: list[dict[str, Any]] = []
    for tool_def in tools:
        func = tool_def.get("function", {})
        converted.append(
            {
                "name": func.get("name", ""),
                "description": func.get("description", ""),
                "input_schema": func.get("parameters", {}),
            }
        )

    return converted if converted else None


def _extract_system_message(
    messages: list[dict[str, Any]],
) -> tuple[str | None, list[dict[str, Any]]]:
    """Extract the system message from the messages list.

    Args:
        messages: Standard message dicts.

    Returns:
        A tuple of (system_prompt, remaining_messages).
    """
    system: str | None = None
    remaining: list[dict[str, Any]] = []

    for msg in messages:
        if msg.get("role") == "system":
            if system is None:
                system = msg.get("content", "")
            continue
        remaining.append(msg)

    return system, remaining


class ClaudeProvider(BaseProvider):
    """AI provider for Anthropic Claude models."""

    def __init__(self, api_key: str) -> None:
        """Initialize the Anthropic client.

        Args:
            api_key: Anthropic API key.
        """
        self._client = Anthropic(api_key=api_key)

    @property
    def name(self) -> str:
        return "claude"

    def generate_response(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]] | None = None,
    ) -> str:
        """Send a message to Claude and return the text response.

        Args:
            messages: Message history.
            tools: Optional tool definitions.

        Returns:
            Response text.

        Raises:
            RuntimeError: If the API call fails.
        """
        try:
            system_prompt, conv_messages = _extract_system_message(messages)
            claude_tools = _convert_tools(tools) if tools else None

            kwargs: dict[str, Any] = {
                "model": CLAUDE_MODEL,
                "messages": conv_messages,
                "max_tokens": 4096,
            }

            if system_prompt:
                kwargs["system"] = system_prompt
            if claude_tools:
                kwargs["tools"] = claude_tools

            response = self._client.messages.create(**kwargs)

            text_parts: list[str] = []
            for block in response.content:
                if block.type == "text":
                    text_parts.append(block.text)
                elif block.type == "tool_use":
                    text_parts.append(block.model_dump_json())

            return "".join(text_parts)

        except Exception as exc:
            raise RuntimeError(
                f"Claude API call failed: {exc}"
            ) from exc

    async def generate_response_stream(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]] | None = None,
    ) -> AsyncIterator[str]:
        """Stream a response from Claude.

        Args:
            messages: Message history.
            tools: Optional tool definitions.

        Yields:
            Response text chunks.

        Raises:
            RuntimeError: If the API call fails.
        """
        try:
            system_prompt, conv_messages = _extract_system_message(messages)
            claude_tools = _convert_tools(tools) if tools else None

            kwargs: dict[str, Any] = {
                "model": CLAUDE_MODEL,
                "messages": conv_messages,
                "max_tokens": 4096,
                "stream": True,
            }

            if system_prompt:
                kwargs["system"] = system_prompt
            if claude_tools:
                kwargs["tools"] = claude_tools

            with self._client.messages.stream(**kwargs) as stream:
                for text_delta in stream.text_stream:
                    yield text_delta

        except Exception as exc:
            raise RuntimeError(
                f"Claude streaming API call failed: {exc}"
            ) from exc
