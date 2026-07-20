"""Tool: listar_hojas — lista las hojas disponibles en el documento."""

from __future__ import annotations

from typing import Any

from tools.base import BaseTool, tool


@tool(
    name="listar_hojas",
    description="Lista todas las hojas disponibles en el documento de Google Sheets y cuantas filas tiene cada una. Util para saber que datos existen antes de consultar.",
    parameters={
        "type": "object",
        "properties": {},
    },
)
class ListarHojas(BaseTool):
    """Lista las hojas disponibles."""

    def execute(self, params: dict[str, Any], sheets_service: Any) -> dict[str, Any]:
        try:
            sheets = sheets_service.list_sheets()
            mode = getattr(sheets_service, "mode", "desconocido")
            if not sheets:
                return {
                    "success": True,
                    "data": {
                        "sheets": [],
                        "storage_mode": mode,
                        "message": "No hay hojas creadas aún. Puedes crear una con crear_hoja.",
                    },
                }
            return {"success": True, "data": {"sheets": sheets, "storage_mode": mode}}
        except Exception as e:
            return {"success": False, "error": f"Error al listar hojas: {e}"}
