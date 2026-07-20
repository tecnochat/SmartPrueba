from __future__ import annotations

import json
import re
from typing import Any

from agent.models import ToolCall, ToolRegistry, ToolResult


class ToolCaller:
    """Gestiona el parseo, ejecucion y formateo de llamadas a herramientas."""

    TOOL_CALL_PATTERN = re.compile(
        r'\{\s*"tool"\s*:\s*"([^"]+)"\s*,\s*"params"\s*:\s*(\{.*?\})\s*\}',
        re.DOTALL,
    )

    def parse_tool_call(self, response_text: str) -> ToolCall | None:
        """Parsea la respuesta del LLM para extraer una llamada a herramienta.

        Soporta:
        1. JSON texto directo: {"tool": "nombre", "params": {...}}
        2. Native OpenAI tool_calls (message.tool_calls en JSON)
        """
        # -- Formato 1: JSON texto directo
        match = self.TOOL_CALL_PATTERN.search(response_text)
        if match:
            tool_name = match.group(1)
            try:
                params: Any = json.loads(match.group(2))
            except json.JSONDecodeError:
                return None
            if isinstance(params, dict):
                return ToolCall(tool_name=tool_name, params=params)

        # -- Formato 2: Native OpenAI tool_calls
        try:
            data = json.loads(response_text)
        except (json.JSONDecodeError, TypeError):
            return None

        if not isinstance(data, dict):
            return None

        # Buscar tool_calls anidados en message o choices[0].message
        tc_list = data.get("tool_calls")
        if tc_list is None:
            msg = data.get("message", {})
            if isinstance(msg, dict):
                tc_list = msg.get("tool_calls")

        if tc_list is None:
            choices = data.get("choices", [])
            if choices and isinstance(choices[0], dict):
                msg = choices[0].get("message", {})
                if isinstance(msg, dict):
                    tc_list = msg.get("tool_calls")

        # tool_calls sin estructura de chat completion
        if tc_list is None and "function" in data:
            tc_list = [data]

        if not tc_list:
            return None

        for tc in tc_list:
            if not isinstance(tc, dict):
                continue
            func = tc.get("function", tc)
            if isinstance(func, str):
                try:
                    func = json.loads(func)
                except json.JSONDecodeError:
                    continue
            name = func.get("name", "")
            raw_args = func.get("arguments", "{}")
            if isinstance(raw_args, str):
                try:
                    params = json.loads(raw_args)
                except json.JSONDecodeError:
                    params = {}
            else:
                params = raw_args
            if name and isinstance(params, dict):
                return ToolCall(tool_name=name, params=params)

        return None

    def execute_tool(
        self,
        tool_call: ToolCall,
        tool_registry: ToolRegistry,
    ) -> ToolResult:
        return tool_registry.execute(tool_call.tool_name, tool_call.params)

    def format_tool_result(self, result: ToolResult) -> str:
        if result.success:
            if result.data is not None:
                return json.dumps(result.data, ensure_ascii=False, indent=2, default=str)
            return "Operacion completada exitosamente."
        return f"Error: {result.error or 'Error desconocido'}"
