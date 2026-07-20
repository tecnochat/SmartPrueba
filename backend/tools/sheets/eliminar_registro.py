"""Tool: eliminar_registro — delete a row from a sheet by matching criteria."""

from __future__ import annotations

from typing import Any

from tools.base import BaseTool, tool


_ELIMINAR_PARAMS: dict[str, Any] = {
    "type": "object",
    "properties": {
        "sheet_name": {
            "type": "string",
            "description": "Nombre de la hoja donde buscar el registro a eliminar (ej: Gastos, Clientes)",
        },
        "columna_buscar": {
            "type": "string",
            "description": "Nombre de la columna a buscar (ej: Nombre, Descripcion, ID)",
        },
        "valor_buscar": {
            "type": "string",
            "description": "Valor a buscar en la columna para identificar el registro a eliminar",
        },
    },
    "required": ["sheet_name", "columna_buscar", "valor_buscar"],
}


@tool(
    name="eliminar_registro",
    description="Elimina un registro completo de una hoja buscandolo por el valor de una columna. Usalo con cuidado — el registro no se puede recuperar.",
    parameters=_ELIMINAR_PARAMS,
)
class EliminarRegistro(BaseTool):
    """Elimina una fila de una hoja."""

    def execute(self, params: dict[str, Any], sheets_service: Any) -> dict[str, Any]:
        sheet_name: str = params["sheet_name"]
        columna: str = params["columna_buscar"]
        valor: str = str(params["valor_buscar"]).strip()
        valor_norm: str = valor.lower()

        data = sheets_service.read_sheet(sheet_name)
        if data is None or len(data) < 2:
            return {"success": False, "error": f"No se encontraron datos en la hoja '{sheet_name}'."}

        headers = [str(h).strip() for h in data[0]]
        if columna not in headers:
            return {"success": False, "error": f"Columna '{columna}' no encontrada. Columnas disponibles: {headers}"}

        col_index = headers.index(columna)

        # Recoger todas las coincidencias (match case-insensitive y trimmed)
        coincidencias: list[int] = []
        for i, row in enumerate(data[1:], start=1):
            if col_index < len(row) and str(row[col_index]).strip().lower() == valor_norm:
                coincidencias.append(i)

        if not coincidencias:
            return {"success": False, "error": f"No se encontro ningun registro en '{columna}' con valor '{valor}'."}

        if len(coincidencias) > 1:
            return {
                "success": False,
                "error": (
                    f"Se encontraron {len(coincidencias)} registros en '{columna}' con valor '{valor}'. "
                    "Especifica el ID o un valor unico para identificar el registro exacto a eliminar."
                ),
            }

        fila_a_eliminar: int = coincidencias[0]

        # Eliminar la fila usando el wrapper publico del servicio de storage
        try:
            ok = sheets_service.delete_row(sheet_name, fila_a_eliminar)
            if not ok:
                return {"success": False, "error": f"No se pudo eliminar la fila {fila_a_eliminar} de la hoja '{sheet_name}'."}

            return {
                "success": True,
                "data": {
                    "sheet": sheet_name,
                    "fila_eliminada": fila_a_eliminar,
                    "columna": columna,
                    "valor": valor,
                    "message": f"Registro '{valor}' eliminado de la hoja '{sheet_name}'.",
                },
            }
        except Exception as e:
            return {"success": False, "error": f"Error al eliminar la fila: {e}"}