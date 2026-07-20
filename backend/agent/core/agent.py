from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any

from agent.models import (
    AgentResponse,
    LLMProvider,
    MemoryManager,
    ToolCall,
    ToolRegistry,
)
from agent.core.tool_calling import ToolCaller
from agent.validation.validator import ResponseValidator
from agent.prompts.system import (
    AGENT_SYSTEM_PROMPT,
    get_context_prompt,
)

logger = logging.getLogger(__name__)

MAX_HISTORY_MESSAGES = 20
MAX_TOOL_ITERATIONS = 10


def to_openai_tools(tool_defs: list) -> list[dict[str, Any]] | None:
    if not tool_defs:
        return None
    return [
        {
            "type": "function",
            "function": {
                "name": t.name,
                "description": t.description,
                "parameters": t.parameters,
            },
        }
        for t in tool_defs
    ]


_TOOL_SCHEMAS: dict[str, dict[str, list[str]]] = {
    "registrar_cliente": {"sheet": "Clientes", "columns": ["ID", "Nombre", "Email", "Telefono", "Descripcion"]},
    "registrar_gasto": {"sheet": "Gastos", "columns": ["ID", "Descripcion", "Categoria", "Monto", "Fecha"]},
    "registrar_factura": {"sheet": "Facturas", "columns": ["ID", "Cliente", "Concepto", "Importe", "Fecha", "Numero Factura"]},
}


class AgentRuntime:
    """Ciclo principal del agente."""

    def __init__(
        self,
        provider: LLMProvider,
        tool_registry: ToolRegistry,
        memory_manager: MemoryManager,
        validator: ResponseValidator | None = None,
        schema_manager: Any = None,
    ) -> None:
        self._provider = provider
        self._tool_registry = tool_registry
        self._memory_manager = memory_manager
        self._validator = validator or ResponseValidator()
        self._tool_caller = ToolCaller()
        self._schema_manager = schema_manager
        self._openai_tools: list[dict[str, Any]] | None = None

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def process_message(
        self,
        user_message: str,
        conversation_id: str | None = None,
    ) -> AgentResponse:
        """Procesa un mensaje del usuario a traves del ciclo completo del agente."""
        tool_defs = self._tool_registry.list_tools()
        self._openai_tools = to_openai_tools(tool_defs)

        self._memory_manager.save_message(conversation_id, "user", user_message)

        # Inyectar fecha y hora actual en el prompt
        now = datetime.now(timezone.utc)
        date_str = now.strftime("%A, %d de %B de %Y")
        time_str = now.strftime("%H:%M")
        date_context = f"\n\n## 📅 Fecha y hora actual\nHoy es {date_str}. Hora actual: {time_str} UTC."
        system_prompt = AGENT_SYSTEM_PROMPT + date_context

        history = self._memory_manager.get_history(conversation_id)[-MAX_HISTORY_MESSAGES:]
        context_prompt = get_context_prompt({"history": history, "user_message": user_message})
        full_prompt = f"{context_prompt}\n\nMensaje del usuario:\n{user_message}"

        # Paso 4: generar respuesta inicial
        response = self._provider.generate(
            prompt=full_prompt,
            system_prompt=system_prompt,
            conversation_id=conversation_id,
            tools=self._openai_tools,
        )

        # Paso 5: detectar y ejecutar herramientas
        tool_call = self._tool_caller.parse_tool_call(response)
        tool_used = False

        if tool_call:
            tool_used = True
            self._ensure_tool_schema(tool_call.tool_name)
            response = self._execute_tool_cycle(
                tool_call=tool_call,
                system_prompt=system_prompt,
                full_prompt=full_prompt,
                conversation_id=conversation_id,
            )

        self._memory_manager.save_message(conversation_id, "assistant", response)

        return AgentResponse(message=response, tool_used=tool_used, conversation_id=conversation_id)

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _ensure_tool_schema(self, tool_name: str) -> None:
        """Usa SchemaManager para asegurar hoja y columnas antes de ejecutar.
        Crea la hoja con todas las columnas de una vez para evitar race conditions
        con Google Sheets propagation delay.
        Corrige encabezados desordenados en hojas existentes sin datos."""
        if self._schema_manager is None:
            return
        schema = _TOOL_SCHEMAS.get(tool_name)
        if not schema:
            return
        try:
            sheet = schema["sheet"]
            columns = schema["columns"]

            # ensure_sheet_exists con columnas: si la hoja no existe, la crea
            # con TODAS las columnas de una vez (sin placeholder ni race condition)
            if self._schema_manager.ensure_sheet_exists(sheet, columns):
                # Solo necesita ensure_columns si la hoja ya existía (migración)
                self._schema_manager.ensure_columns(sheet, columns)
                # Corregir orden de encabezados si están desordenados
                # (por corrupción de versiones buggy anteriores)
                self._schema_manager.fix_header_order(sheet, columns)
        except Exception as e:
            logger.error("SchemaManager fallo para %s: %s", tool_name, e)

    def _execute_tool_cycle(self, tool_call: ToolCall, system_prompt: str, full_prompt: str, conversation_id: str | None) -> str:
        tool_call = tool_call
        response = ""
        tool_iterations = 0

        for attempt in range(1, self._validator.max_retries + 1):
            tool_def = self._tool_registry.get_tool(tool_call.tool_name)

            if tool_def:
                validation = self._validator.validate_tool_params(tool_call.tool_name, tool_call.params, tool_def.parameters)
                if not validation.is_valid:
                    response = self._provider.generate(
                        prompt=f"La llamada a la herramienta '{tool_call.tool_name}' tiene parametros invalidos: {validation.errors}. Corrige la llamada y responde SOLO con el JSON corregido.",
                        system_prompt=system_prompt, conversation_id=conversation_id, tools=self._openai_tools,
                    )
                    tool_call = self._tool_caller.parse_tool_call(response)
                    if tool_call is None:
                        return response
                    continue

            result = self._tool_caller.execute_tool(tool_call, self._tool_registry)

            if result.success:
                result_text = self._tool_caller.format_tool_result(result)
                response = self._provider.generate(
                    prompt=f"{full_prompt}\n\nResultado de la ejecucion:\n{result_text}\n\nSi ya completaste la tarea que pidio el usuario, genera una respuesta final en texto. Si aun necesitas hacer mas operaciones (como modificar, eliminar o registrar datos), llama a la herramienta correspondiente.",
                    system_prompt=system_prompt, conversation_id=conversation_id,
                    tools=self._openai_tools,
                )
                next_call = self._tool_caller.parse_tool_call(response)
                if next_call:
                    tool_iterations += 1
                    if tool_iterations >= MAX_TOOL_ITERATIONS:
                        logger.warning("Tool cycle exceeded %d iterations, stopping", MAX_TOOL_ITERATIONS)
                        return "Lo siento, se alcanzó el límite de operaciones. Por favor, intenta con una solicitud más específica."
                    tool_call = next_call
                    full_prompt = f"{full_prompt}\n\nResultado de:\n{result_text}"
                    continue
                return response

            if attempt < self._validator.max_retries:
                response = self._provider.generate(
                    prompt=f"Error ejecutando {tool_call.tool_name}: {result.error}. Intenta con un enfoque diferente.",
                    system_prompt=system_prompt, conversation_id=conversation_id, tools=self._openai_tools,
                )
                tool_call = self._tool_caller.parse_tool_call(response)
                if tool_call is None:
                    return response
            else:
                response = f"Lo siento, no pude completar la operacion despues de {self._validator.max_retries} intentos. Error: {result.error}"

        return response
