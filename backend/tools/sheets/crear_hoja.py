"""Tool: crear_hoja — create a new sheet tab inside the spreadsheet."""

from __future__ import annotations

from typing import Any

from tools.base import BaseTool, tool


_CREAR_HOJA_PARAMS: dict[str, Any] = {
    "type": "object",
    "properties": {
        "title": {
            "type": "string",
            "description": "Titulo de la nueva hoja (nombre de la pestana)",
        },
        "headers": {
            "type": "array",
            "items": {"type": "string"},
            "description": "Lista de encabezados para las columnas",
        },
    },
    "required": ["title", "headers"],
}


@tool(
    name="crear_hoja",
    description=(
        "Crea una nueva hoja dentro del documento "
        "con los encabezados especificados."
    ),
    parameters=_CREAR_HOJA_PARAMS,
)
class CrearHoja(BaseTool):
    """Crea una nueva pestana en el documento de Google Sheets."""

    def execute(
        self,
        params: dict[str, Any],
        sheets_service: Any,
    ) -> dict[str, Any]:
        title: str = params["title"]
        headers: list[str] = params["headers"]

        success = sheets_service.create_sheet(title, headers)

        if not success:
            return {
                "success": False,
                "error": (
                    f"No se pudo crear la hoja '{title}'. "
                    "Verifica que el nombre no exista ya."
                ),
            }

        return {
            "success": True,
            "data": {
                "message": (
                    f"Hoja '{title}' creada correctamente "
                    f"con {len(headers)} columna(s)."
                ),
                "title": title,
                "headers": headers,
            },
        }
