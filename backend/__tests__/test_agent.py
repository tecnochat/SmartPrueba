"""Tests del Agent Runtime."""

from __future__ import annotations

from agent.models import ToolCall, ToolResult, ValidationResult
from agent.core.tool_calling import ToolCaller
from agent.validation.validator import ResponseValidator
from agent.prompts.system import AGENT_SYSTEM_PROMPT, get_context_prompt


class TestToolCaller:
    """Tests del parseo de tool calls."""

    def setup_method(self) -> None:
        self.caller = ToolCaller()

    def test_parse_json_tool_call(self) -> None:
        """Debe parsear JSON con tool y params."""
        text = '{"tool": "registrar_gasto", "params": {"monto": 45, "categoria": "transporte"}}'
        result = self.caller.parse_tool_call(text)
        assert result is not None
        assert result.tool_name == "registrar_gasto"
        assert result.params["monto"] == 45
        assert result.params["categoria"] == "transporte"

    def test_parse_json_with_surrounding_text(self) -> None:
        """Debe parsear JSON incluso si está rodeado de texto."""
        text = 'Voy a registrar el gasto. {"tool": "registrar_gasto", "params": {"monto": 30}} Listo.'
        result = self.caller.parse_tool_call(text)
        assert result is not None
        assert result.tool_name == "registrar_gasto"
        assert result.params["monto"] == 30

    def test_parse_native_tool_calls(self) -> None:
        """Debe parsear formato nativo OpenAI tool_calls."""
        text = '{"id": "call_1", "type": "function", "function": {"name": "consultar_sheet", "arguments": "{\\"sheet_name\\": \\"Gastos\\"}"}}'
        result = self.caller.parse_tool_call(text)
        assert result is not None
        assert result.tool_name == "consultar_sheet"
        assert result.params["sheet_name"] == "Gastos"

    def test_parse_invalid_json(self) -> None:
        """JSON inválido debe devolver None."""
        result = self.caller.parse_tool_call("Esto no es un JSON")
        assert result is None

    def test_parse_empty_string(self) -> None:
        """String vacío debe devolver None."""
        result = self.caller.parse_tool_call("")
        assert result is None

    def test_parse_params_missing(self) -> None:
        """Tool call sin params debe devolver None."""
        text = '{"tool": "test"}'
        result = self.caller.parse_tool_call(text)
        assert result is None

    def test_format_tool_result_success(self) -> None:
        """Formateo de resultado exitoso."""
        result = ToolResult(success=True, data={"mensaje": "ok"})
        formatted = self.caller.format_tool_result(result)
        assert "ok" in formatted

    def test_format_tool_result_error(self) -> None:
        """Formateo de resultado con error."""
        result = ToolResult(success=False, error="Algo salió mal")
        formatted = self.caller.format_tool_result(result)
        assert "Error" in formatted
        assert "Algo salió mal" in formatted


class TestResponseValidator:
    """Tests del validador de respuestas."""

    def setup_method(self) -> None:
        self.validator = ResponseValidator()

    def test_validate_tool_params_valid(self) -> None:
        """Parámetros válidos deben pasar la validación."""
        schema = {
            "type": "object",
            "properties": {
                "name": {"type": "string"},
                "age": {"type": "number"},
            },
            "required": ["name"],
        }
        params = {"name": "Juan", "age": 30}
        result = self.validator.validate_tool_params("test", params, schema)
        assert result.is_valid

    def test_validate_tool_params_missing_required(self) -> None:
        """Parámetros requeridos faltantes deben fallar."""
        schema = {
            "type": "object",
            "properties": {"name": {"type": "string"}},
            "required": ["name"],
        }
        params = {}
        result = self.validator.validate_tool_params("test", params, schema)
        assert not result.is_valid

    def test_validate_tool_params_wrong_type(self) -> None:
        """Tipo incorrecto debe fallar."""
        schema = {
            "type": "object",
            "properties": {"age": {"type": "number"}},
            "required": [],
        }
        params = {"age": "no-es-un-numero"}
        result = self.validator.validate_tool_params("test", params, schema)
        assert not result.is_valid

    def test_sanitize_sheet_data(self) -> None:
        """Sanitización debe limpiar saltos de línea."""
        data = {"nombre": "María\nGarcía", "nota": "línea normal"}
        sanitized = self.validator.sanitize_sheet_data(data)
        assert "\n" not in sanitized["nombre"]


class TestSystemPrompt:
    """Tests del sistema de prompts."""

    def test_system_prompt_not_empty(self) -> None:
        """El prompt del sistema no debe estar vacío."""
        assert AGENT_SYSTEM_PROMPT
        assert len(AGENT_SYSTEM_PROMPT) > 100

    def test_context_prompt_with_history(self) -> None:
        """Contexto con historial debe incluir los mensajes previos."""
        context = {
            "history": [
                {"role": "user", "content": "Hola"},
                {"role": "assistant", "content": "¿En qué puedo ayudarte?"},
            ],
            "user_message": "Registra un gasto",
        }
        prompt = get_context_prompt(context)
        assert "Hola" in prompt
        assert "¿En qué puedo ayudarte?" in prompt
        # user_message se agrega en agent.py, no en get_context_prompt
        assert "Registra" not in prompt

    def test_context_prompt_empty_history(self) -> None:
        """Contexto sin historial debe indicar que no hay."""
        context = {"history": [], "user_message": "Hola"}
        prompt = get_context_prompt(context)
        assert "No hay historial" in prompt
