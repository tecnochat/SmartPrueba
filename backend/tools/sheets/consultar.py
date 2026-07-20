"""Tool: consultar_sheet — read data from a Google Sheets sheet."""

from __future__ import annotations

from typing import Any

from tools.base import BaseTool, tool


_CONSULTAR_PARAMS: dict[str, Any] = {
    "type": "object",
    "properties": {
        "sheet_name": {
            "type": "string",
            "description": "Nombre de la hoja a consultar (ej: Clientes, Gastos)",
        },
        "range_opcional": {
            "type": "string",
            "description": "Rango opcional en notacion A1 (ej: A1:C10). Si se omite se devuelve la hoja completa.",
        },
    },
    "required": ["sheet_name"],
}


@tool(
    name="consultar_sheet",
    description="Lee datos de una hoja especifica en el documento de Google Sheets. Util para consultar informacion existente.",
    parameters=_CONSULTAR_PARAMS,
)
class ConsultarSheet(BaseTool):
    """Lee datos de una hoja de Google Sheets."""

    def execute(self, params: dict[str, Any], sheets_service: Any) -> dict[str, Any]:
        sheet_name: str = params["sheet_name"]
        range_opcional: str | None = params.get("range_opcional")
        range_name = f"{sheet_name}!{range_opcional}" if range_opcional else sheet_name

        result = sheets_service.read_sheet(range_name)
        if result is None:
            return {"success": False, "error": f"No se encontró la hoja '{sheet_name}'."}

        if len(result) == 0:
            return {"success": True, "data": {"sheet": sheet_name, "rows": [], "row_count": 0, "message": f"La hoja '{sheet_name}' existe pero está vacía."}}

        return {"success": True, "data": {"sheet": sheet_name, "rows": result, "row_count": len(result)}}
