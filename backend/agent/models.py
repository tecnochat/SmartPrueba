from __future__ import annotations

from typing import Any, Protocol, runtime_checkable

from pydantic import BaseModel, Field


class ToolCall(BaseModel):
    """Representa una llamada a una herramienta extraida de la respuesta del LLM."""

    tool_name: str
    params: dict[str, Any]


class ToolResult(BaseModel):
    """Resultado de la ejecucion de una herramienta."""

    success: bool
    data: Any | None = None
    error: str | None = None


class AgentResponse(BaseModel):
    """Respuesta final del agente hacia el usuario."""

    message: str
    tool_used: bool = False
    conversation_id: str | None = None


class ValidationResult(BaseModel):
    """Resultado de una validacion de parametros o datos."""

    is_valid: bool
    errors: list[str] = Field(default_factory=list)


class ToolDefinition(BaseModel):
    """Descripcion de una herramienta registrada en el ToolRegistry."""

    name: str
    description: str
    parameters: dict[str, Any] = Field(default_factory=dict)


# ---------------------------------------------------------------------------
# Protocolos (contractos por duck-typing) para inyeccion de dependencias
# ---------------------------------------------------------------------------


@runtime_checkable
class LLMProvider(Protocol):
    """Abstraccion del proveedor de LLM (p.ej. OpenAI, Claude, Gemini)."""

    def generate(
        self,
        prompt: str,
        system_prompt: str | None = None,
        conversation_id: str | None = None,
        tools: list[dict[str, Any]] | None = None,
    ) -> str: ...


@runtime_checkable
class ToolRegistry(Protocol):
    """Registro central de herramientas que el agente puede invocar."""

    def get_tool(self, name: str) -> ToolDefinition | None: ...
    def list_tools(self) -> list[ToolDefinition]: ...
    def execute(self, name: str, params: dict[str, Any]) -> ToolResult: ...


@runtime_checkable
class MemoryManager(Protocol):
    """Gestion del historial de conversacion."""

    def save_message(
        self, conversation_id: str | None, role: str, content: str
    ) -> None: ...
    def get_history(
        self, conversation_id: str | None
    ) -> list[dict[str, Any]]: ...
