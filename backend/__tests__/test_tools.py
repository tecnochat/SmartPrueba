"""Tests de las herramientas (tools)."""

from __future__ import annotations

import json
import os
import tempfile
from typing import Any

import pytest

from tools.base import BaseTool, tool
from tools.registry import ToolRegistry


class TestBaseTool:
    """Tests de la clase base y el decorador @tool."""

    def test_tool_decorator_creates_instance(self) -> None:
        """El decorador @tool debe crear una instancia de la clase."""

        @tool(
            name="mi_herramienta",
            description="Mi herramienta de prueba",
            parameters={"type": "object", "properties": {}},
        )
        class MiTool(BaseTool):
            def execute(self, params, sheets_service) -> dict[str, Any]:
                return {"success": True, "data": "ejecutado"}

        assert MiTool.name == "mi_herramienta"
        assert MiTool.description == "Mi herramienta de prueba"
        result = MiTool.execute({}, None)
        assert result["success"] is True

    def test_tool_to_definition(self) -> None:
        """to_definition() debe devolver un ToolDefinition válido."""

        @tool(
            name="test_tool",
            description="Tool de test",
            parameters={"type": "object", "properties": {"x": {"type": "string"}}},
        )
        class TestTool(BaseTool):
            def execute(self, params, sheets_service) -> dict[str, Any]:
                return {"success": True}

        definition = TestTool.to_definition()
        assert definition.name == "test_tool"
        assert definition.description == "Tool de test"
        assert "x" in definition.parameters.get("properties", {})


class TestToolRegistry:
    """Tests del ToolRegistry."""

    def test_register_and_get(self) -> None:
        """Registrar y obtener una herramienta."""
        registry = ToolRegistry(sheets_service=None)

        @tool(name="mi_tool", description="Test", parameters={})
        class MiTool(BaseTool):
            def execute(self, params, sheets_service) -> dict[str, Any]:
                return {"success": True}

        registry.register(MiTool)
        tool_def = registry.get_tool("mi_tool")
        assert tool_def is not None
        assert tool_def.name == "mi_tool"

    def test_list_all(self) -> None:
        """list_tools() debe listar todas las herramientas registradas."""
        registry = ToolRegistry(sheets_service=None)

        @tool(name="tool_a", description="A", parameters={})
        class ToolA(BaseTool):
            def execute(self, params, sheets_service) -> dict[str, Any]:
                return {"success": True}

        @tool(name="tool_b", description="B", parameters={})
        class ToolB(BaseTool):
            def execute(self, params, sheets_service) -> dict[str, Any]:
                return {"success": True}

        registry.register(ToolA)
        registry.register(ToolB)

        tools = registry.list_tools()
        names = [t.name for t in tools]
        assert "tool_a" in names
        assert "tool_b" in names

    def test_execute_unregistered(self) -> None:
        """Ejecutar herramienta no registrada debe devolver error."""
        registry = ToolRegistry(sheets_service=None)
        from agent.models import ToolCall

        result = registry.execute("no_existe", {})
        assert result.success is False

    def test_execute_without_sheets_service(self) -> None:
        """Ejecutar sin SheetsService debe devolver error."""
        registry = ToolRegistry(sheets_service=None)

        @tool(name="need_sheets", description="Needs sheets", parameters={})
        class NeedsSheets(BaseTool):
            def execute(self, params, sheets_service) -> dict[str, Any]:
                return {"success": True}

        registry.register(NeedsSheets)
        result = registry.execute("need_sheets", {})
        assert result.success is False
        assert "SheetsService" in (result.error or "")


class _FakeStorage:
    """Storage mockq para tests de eliminar_registro.

    Expone read_sheet (devuelve datos fijos) y delete_row (registrador de
    llamadas) — simula la interfaz pública de HybridStorageService.
    """

    def __init__(self, data: list[list[str]] | None) -> None:
        self._data = data
        self.delete_calls: list[tuple[str, int]] = []
        self.delete_ok: bool = True

    def read_sheet(self, range_name: str) -> list[list[str]] | None:
        return self._data

    def delete_row(self, sheet_name: str, row_index: int) -> bool:
        self.delete_calls.append((sheet_name, row_index))
        return self.delete_ok


class TestEliminarRegistro:
    """Tests de la tool eliminar_registro."""

    def test_eliminar_exitoso(self) -> None:
        """Match único → llama a delete_row y devuelve success."""
        from tools.sheets.eliminar_registro import EliminarRegistro  # instancia decorada
        data = [
            ["ID", "Nombre"],
            ["1", "Juan"],
            ["2", "Maria"],
        ]
        storage = _FakeStorage(data)
        result = EliminarRegistro.execute(
            {"sheet_name": "Clientes", "columna_buscar": "Nombre", "valor_buscar": "Juan"},
            storage,
        )
        assert result["success"] is True
        assert storage.delete_calls == [("Clientes", 1)]
        assert result["data"]["fila_eliminada"] == 1

    def test_match_case_insensitive(self) -> None:
        """Match debe ser insensible a mayúsculas/minúsculas."""
        from tools.sheets.eliminar_registro import EliminarRegistro
        data = [["ID", "Nombre"], ["1", "JUAN"], ["2", "Maria"]]
        storage = _FakeStorage(data)
        result = EliminarRegistro.execute(
            {"sheet_name": "Clientes", "columna_buscar": "Nombre", "valor_buscar": "juan"},
            storage,
        )
        assert result["success"] is True
        assert storage.delete_calls == [("Clientes", 1)]

    def test_columna_inexistente(self) -> None:
        """Columna no encontrada → error menciona columnas disponibles."""
        from tools.sheets.eliminar_registro import EliminarRegistro
        data = [["ID", "Nombre"], ["1", "Juan"]]
        storage = _FakeStorage(data)
        result = EliminarRegistro.execute(
            {"sheet_name": "Clientes", "columna_buscar": "Email", "valor_buscar": "x"},
            storage,
        )
        assert result["success"] is False
        assert "Email" in result["error"]
        assert "ID" in result["error"]
        assert storage.delete_calls == []

    def test_valor_no_encontrado(self) -> None:
        """Sin coincidencia → error, no llama a delete_row."""
        from tools.sheets.eliminar_registro import EliminarRegistro
        data = [["ID", "Nombre"], ["1", "Juan"]]
        storage = _FakeStorage(data)
        result = EliminarRegistro.execute(
            {"sheet_name": "Clientes", "columna_buscar": "Nombre", "valor_buscar": "Pedro"},
            storage,
        )
        assert result["success"] is False
        assert "Pedro" in result["error"]
        assert storage.delete_calls == []

    def test_multiples_coincidencias(self) -> None:
        """Múltiples coincidencias → error pidiendo valor único, no llama a delete_row."""
        from tools.sheets.eliminar_registro import EliminarRegistro
        data = [["ID", "Nombre"], ["1", "Juan"], ["2", "Juan"], ["3", "Maria"]]
        storage = _FakeStorage(data)
        result = EliminarRegistro.execute(
            {"sheet_name": "Clientes", "columna_buscar": "Nombre", "valor_buscar": "Juan"},
            storage,
        )
        assert result["success"] is False
        assert "2" in result["error"]
        assert storage.delete_calls == []

    def test_hoja_vacia(self) -> None:
        """Hoja sin datos (<2 filas) → error."""
        from tools.sheets.eliminar_registro import EliminarRegistro
        storage = _FakeStorage([["ID", "Nombre"]])  # solo encabezados
        result = EliminarRegistro.execute(
            {"sheet_name": "Clientes", "columna_buscar": "Nombre", "valor_buscar": "x"},
            storage,
        )
        assert result["success"] is False
        assert "No se encontraron datos" in result["error"]

    def test_hoja_inexistente(self) -> None:
        """read_sheet devuelve None → error, no llama a delete_row."""
        from tools.sheets.eliminar_registro import EliminarRegistro
        storage = _FakeStorage(None)
        result = EliminarRegistro.execute(
            {"sheet_name": "Inexistente", "columna_buscar": "Nombre", "valor_buscar": "x"},
            storage,
        )
        assert result["success"] is False
        assert storage.delete_calls == []

    def test_delete_row_falla(self) -> None:
        """delete_row devuelve False → error con número de fila."""
        from tools.sheets.eliminar_registro import EliminarRegistro
        data = [["ID", "Nombre"], ["1", "Juan"]]
        storage = _FakeStorage(data)
        storage.delete_ok = False
        result = EliminarRegistro.execute(
            {"sheet_name": "Clientes", "columna_buscar": "Nombre", "valor_buscar": "Juan"},
            storage,
        )
        assert result["success"] is False
        assert "No se pudo eliminar" in result["error"]
