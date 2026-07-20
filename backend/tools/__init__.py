"""Tool system — base classes, registry, and Google Sheets tools."""

from __future__ import annotations

from tools.base import BaseTool, tool
from tools.registry import ToolRegistry
from tools.sheets import (
    actualizar_registro,
    buscar_registro,
    consultar_sheet,
    crear_hoja,
    eliminar_registro,
    insertar_fila,
    listar_hojas,
    registrar_cliente,
    registrar_factura,
    registrar_gasto,
)

tool_registry: ToolRegistry = ToolRegistry()

__all__ = [
    "BaseTool",
    "ToolRegistry",
    "tool",
    "tool_registry",
    "actualizar_registro",
    "buscar_registro",
    "consultar_sheet",
    "crear_hoja",
    "eliminar_registro",
    "insertar_fila",
    "listar_hojas",
    "registrar_cliente",
    "registrar_factura",
    "registrar_gasto",
]
