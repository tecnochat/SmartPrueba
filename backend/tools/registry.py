"""Central tool registry that satisfies the ``ToolRegistry`` protocol.

The registry stores every registered ``BaseTool`` and exposes the methods
that ``agent.core.tool_calling`` expects (``get_tool``, ``list_tools``,
``execute``) plus a few extras (``register``, ``get``, ``list_all``).

Usage::

    registry = ToolRegistry(sheets_service=my_sheets_service)
    registry.register(my_tool)
    all_defs = registry.list_all()
    result   = registry.execute("consultar_sheet", {"sheet_name": "Sheet1"})
"""

from __future__ import annotations

from typing import Any

from agent.models import ToolDefinition, ToolResult

from tools.base import BaseTool, get_pending_tools


class ToolRegistry:
    """Registry that holds all available tools and dispatches execution.

    Parameters
    ----------
    sheets_service:
        An optional ``SheetsService`` instance used by every tool at
        execution time.  Can also be set later via ``set_sheets_service``.
    """

    def __init__(self, sheets_service: Any = None) -> None:
        self._tools: dict[str, BaseTool] = {}
        self.sheets_service: Any = sheets_service
        self._register_pending()

    # ── registration ──────────────────────────────────────────────────────

    def _register_pending(self) -> None:
        """Pick up any tools already decorated with ``@tool``."""
        for tool_instance in get_pending_tools():
            self.register(tool_instance)

    def register(self, tool_instance: BaseTool) -> None:
        """Register a tool instance under its ``.name``."""
        self._tools[tool_instance.name] = tool_instance

    def set_sheets_service(self, sheets_service: Any) -> None:
        """Set (or replace) the sheets service used at execution time."""
        self.sheets_service = sheets_service

    # ── lookup (user-facing names) ────────────────────────────────────────

    def get(self, name: str) -> BaseTool | None:
        """Return the ``BaseTool`` instance by name, or ``None``."""
        return self._tools.get(name)

    def list_all(self) -> list[ToolDefinition]:
        """Return a ``ToolDefinition`` list for every registered tool."""
        return [t.to_definition() for t in self._tools.values()]

    # ── lookup (protocol-compatible names) ────────────────────────────────

    def get_tool(self, name: str) -> ToolDefinition | None:
        """Protocol-compatible: return a ``ToolDefinition`` by name."""
        tool_instance = self.get(name)
        if tool_instance is None:
            return None
        return tool_instance.to_definition()

    def list_tools(self) -> list[ToolDefinition]:
        """Protocol-compatible alias for ``list_all``."""
        return self.list_all()

    # ── execution ─────────────────────────────────────────────────────────

    def execute(
        self,
        name: str,
        params: dict[str, Any],
    ) -> ToolResult:
        """Look up the tool by *name* and execute it with *params*.

        Returns a ``ToolResult`` suitable for consumption by
        ``ToolCaller.format_tool_result``.
        """
        tool_instance = self.get(name)
        if tool_instance is None:
            return ToolResult(
                success=False,
                error=f"Tool '{name}' is not registered.",
            )

        if self.sheets_service is None:
            return ToolResult(
                success=False,
                error="SheetsService is not configured. Call set_sheets_service().",
            )

        try:
            raw: dict[str, Any] = tool_instance.execute(
                params, self.sheets_service
            )
        except Exception as exc:
            return ToolResult(
                success=False,
                error=f"Unexpected error executing '{name}': {exc}",
            )

        if not isinstance(raw, dict):
            return ToolResult(
                success=False,
                error=f"Tool '{name}' returned an unexpected type: {type(raw).__name__}",
            )

        if raw.get("success"):
            return ToolResult(success=True, data=raw.get("data"))
        return ToolResult(
            success=False, error=raw.get("error", "Unknown error")
        )
