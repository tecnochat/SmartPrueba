"""Base tool class and @tool decorator for the tool system.

Provides ``BaseTool`` (an abstract base for every tool) and the
``@tool(name, description, parameters)`` decorator that automatically
queues tools for registration in the ``ToolRegistry`` singleton.
"""

from __future__ import annotations

from typing import Any, ClassVar

from agent.models import ToolDefinition


# ── internal pending-tools queue ──────────────────────────────────────────────

_pending_tools: list[BaseTool] = []


def get_pending_tools() -> list[BaseTool]:
    """Return and clear the internal pending-tools queue.

    Called by ``ToolRegistry.__init__`` once during startup so that
    decorator-registered tools are picked up automatically.
    """
    global _pending_tools
    pending = list(_pending_tools)
    _pending_tools = []
    return pending


# ── BaseTool ──────────────────────────────────────────────────────────────────


class BaseTool:
    """Abstract base for every tool the agent can invoke.

    Subclasses **must** override ``execute()`` and use the ``@tool``
    decorator (or set *name*, *description* and *parameters* manually).

    Example::

        @tool(
            name="my_tool",
            description="Does something useful",
            parameters={"type": "object", "properties": {...}},
        )
        class MyTool(BaseTool):
            def execute(self, params, sheets_service):
                ...
    """

    name: ClassVar[str] = ""
    description: ClassVar[str] = ""
    parameters: ClassVar[dict[str, Any]] = {}

    def execute(
        self,
        params: dict[str, Any],
        sheets_service: Any,
    ) -> dict[str, Any]:
        """Execute the tool logic.

        Parameters
        ----------
        params:
            The validated parameters from the LLM call.
        sheets_service:
            An instance of ``SheetsService`` for interacting with Google Sheets.

        Returns
        -------
        dict
            A result dictionary with either
            ``{"success": True, "data": ...}`` or
            ``{"success": False, "error": "..."}``.
        """
        raise NotImplementedError

    def to_definition(self) -> ToolDefinition:
        """Convert this tool to a ``ToolDefinition`` for the agent protocol."""
        return ToolDefinition(
            name=self.name,
            description=self.description,
            parameters=self.parameters,
        )


# ── @tool decorator ──────────────────────────────────────────────────────────


def tool(
    name: str,
    description: str,
    parameters: dict[str, Any],
):
    """Decorator that creates a tool instance and queues it for registration.

    Usage::

        @tool(
            name="consultar_sheet",
            description="Lee datos de una hoja...",
            parameters={...},
        )
        class ConsultarSheet(BaseTool):
            def execute(self, params, sheets_service):
                ...

    The decorator instantiates the class, attaches metadata, appends it to an
    internal pending queue, and returns the **instance** (not the class) so
    that importing the module directly yields a ready-to-use tool.
    """

    def decorator(cls: type[BaseTool]) -> BaseTool:
        obj = cls()
        obj.name = name
        obj.description = description
        obj.parameters = parameters
        _pending_tools.append(obj)
        return obj

    return decorator
