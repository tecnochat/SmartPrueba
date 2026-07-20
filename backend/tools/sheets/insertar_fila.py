"""Tool: insertar_fila — append a row with arbitrary data to any sheet."""

from __future__ import annotations

from typing import Any

from shared.helpers import column_letter
from tools.base import BaseTool, tool


_INSERTAR_FILA_PARAMS: dict[str, Any] = {
    "type": "object",
    "properties": {
        "sheet_name": {"type": "string", "description": "Nombre de la hoja donde insertar la fila"},
        "valores": {
            "type": "array",
            "items": {"type": "string"},
            "description": "Lista de valores para cada columna. Ej: [\"Televisor\", \"32 pulgadas\", \"980\"]",
        },
    },
    "required": ["sheet_name", "valores"],
}


@tool(
    name="insertar_fila",
    description="Inserta una nueva fila con datos en cualquier hoja del documento. Usa esta herramienta para guardar registros en hojas personalizadas.",
    parameters=_INSERTAR_FILA_PARAMS,
)
class InsertarFila(BaseTool):
    """Agrega una fila con datos arbitrarios a cualquier hoja."""

    def execute(self, params: dict[str, Any], sheets_service: Any) -> dict[str, Any]:
        sheet_name: str = params["sheet_name"]
        valores: list[str] = [str(v) for v in params["valores"]]
        if not valores:
            return {"success": False, "error": "Debes proporcionar al menos un valor."}

        range_name = f"{sheet_name}!A:{column_letter(len(valores))}"
        success = sheets_service.append_row(range_name, valores)
        if not success:
            return {"success": False, "error": f"No se pudo insertar la fila en '{sheet_name}'."}

        return {"success": True, "data": {"sheet": sheet_name, "valores": valores}}
