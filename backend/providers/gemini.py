"""Gemini AI provider using google.genai."""

from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Any

from google.genai import Client
from google.genai.types import (
    Content,
    FunctionDeclaration,
    Part,
    Tool,
)

import os

from providers.base import BaseProvider

GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-2.0-flash")


def _convert_tools(
    tools: list[dict[str, Any]],
) -> list[Tool] | None:
    """Convert OpenAI-compatible tool definitions to Gemini Tool objects.

    Args:
        tools: Tool definitions in OpenAI-compatible format.

    Returns:
        List of Gemini Tool objects, or None if input is empty.
    """
    if not tools:
        return None

    declarations: list[FunctionDeclaration] = []
    for tool_def in tools:
        func = tool_def.get("function", {})
        declarations.append(
            FunctionDeclaration(
                name=func.get("name", ""),
                description=func.get("description", ""),
                parameters=func.get("parameters"),
            )
        )

    return [Tool(function_declarations=declarations)] if declarations else None


def _convert_messages(messages: list[dict[str, Any]]) -> list[Content]:
    """Convert standard messages to Gemini Content list.

    Args:
        messages: Standard message dicts with 'role' and 'content'.

    Returns:
        List of Gemini Content objects.
    """
    contents: list[Content] = []
    for msg in messages:
        role = msg.get("role", "user")
        content = msg.get("content", "")

        # Map roles to Gemini roles
        if role == "system":
            # System messages are handled separately in Gemini
            continue
        if role == "assistant":
            gemini_role = "model"
        else:
            gemini_role = "user"

        parts: list[Part] = [Part(text=content)]

        # Handle tool call parts from assistant messages
        tool_calls = msg.get("tool_calls")
        if tool_calls:
            for tc in tool_calls:
                fn_call = tc.get("function", {})
                parts.append(
                    Part(
                        function_call={
                            "name": fn_call.get("name", ""),
                            "args": fn_call.get("arguments", {}),
                        }
                    )
                )

        # Handle tool result parts from function/tool messages
        if role == "tool":
            parts = [Part(text=content)]

        contents.append(Content(role=gemini_role, parts=parts))

    return contents


def _extract_system_instruction(
    messages: list[dict[str, Any]],
) -> str | None:
    """Extract system instruction from messages list.

    Args:
        messages: Standard message dicts.

    Returns:
        System instruction text, or None.
    """
    for msg in messages:
        if msg.get("role") == "system":
            return msg.get("content", "")
    return None


class GeminiProvider(BaseProvider):
    """AI provider for Google Gemini models."""

    def __init__(self, api_key: str) -> None:
        """Initialize the Gemini client.

        Args:
            api_key: Google AI API key.
        """
        self._client = Client(api_key=api_key)

    @property
    def name(self) -> str:
        return "gemini"

    def generate_response(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]] | None = None,
    ) -> str:
        """Send a chat request to Gemini and return the text response.

        Args:
            messages: Message history.
            tools: Optional tool definitions.

        Returns:
            Response text.

        Raises:
            RuntimeError: If the API call fails.
        """
        try:
            contents = _convert_messages(messages)
            system_instruction = _extract_system_instruction(messages)
            gemini_tools = _convert_tools(tools) if tools else None

            kwargs: dict[str, Any] = {
                "model": GEMINI_MODEL,
                "contents": contents,
            }

            if system_instruction:
                kwargs["config"] = {"system_instruction": system_instruction}
            if gemini_tools:
                kwargs.setdefault("config", {})["tools"] = gemini_tools

            response = self._client.models.generate_content(**kwargs)

            if response.candidates and response.candidates[0].content.parts:
                return "".join(
                    part.text or ""
                    for part in response.candidates[0].content.parts
                    if part.text
                )

            return response.text or ""

        except Exception as exc:
            raise RuntimeError(
                f"Gemini API call failed: {exc}"
            ) from exc

    async def generate_response_stream(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]] | None = None,
    ) -> AsyncIterator[str]:
        """Stream a chat response from Gemini.

        Args:
            messages: Message history.
            tools: Optional tool definitions.

        Yields:
            Response text chunks.

        Raises:
            RuntimeError: If the API call fails.
        """
        try:
            contents = _convert_messages(messages)
            system_instruction = _extract_system_instruction(messages)
            gemini_tools = _convert_tools(tools) if tools else None

            kwargs: dict[str, Any] = {
                "model": GEMINI_MODEL,
                "contents": contents,
            }

            if system_instruction:
                kwargs["config"] = {"system_instruction": system_instruction}
            if gemini_tools:
                kwargs.setdefault("config", {})["tools"] = gemini_tools

            stream = self._client.models.generate_content_stream(**kwargs)
            for chunk in stream:
                if chunk.candidates and chunk.candidates[0].content.parts:
                    for part in chunk.candidates[0].content.parts:
                        if part.text:
                            yield part.text
                elif chunk.text:
                    yield chunk.text

        except Exception as exc:
            raise RuntimeError(
                f"Gemini streaming API call failed: {exc}"
            ) from exc
