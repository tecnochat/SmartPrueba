"""Tool: buscar_registro — search for records in a sheet by matching criteria."""

from __future__ import annotations

from typing import Any

from tools.base import BaseTool, tool


_BUSCAR_PARAMS: dict[str, Any] = {
    "type": "object",
    "properties": {
        "sheet_name": {
            "type": "string",
            "description": "Nombre de la hoja donde buscar (ej: Gastos, Clientes)",
        },
        "columna": {
            "type": "string",
            "description": "Nombre de la columna a buscar (ej: Categoria, Nombre)",
        },
        "valor": {
            "type": "string",
            "description": "Valor a buscar en la columna. Puede ser exacto o parte del texto.",
        },
    },
    "required": ["sheet_name", "columna", "valor"],
}


@tool(
    name="buscar_registro",
    description="Busca registros en una hoja filtrando por columna y valor. Devuelve todas las filas que coinciden.",
    parameters=_BUSCAR_PARAMS,
)
class BuscarRegistro(BaseTool):
    """Busca registros en una hoja."""

    def execute(self, params: dict[str, Any], sheets_service: Any) -> dict[str, Any]:
        sheet_name: str = params["sheet_name"]
        columna: str = params["columna"]
        valor: str = str(params["valor"]).strip().lower()

        data = sheets_service.read_sheet(sheet_name)
        if data is None or len(data) < 2:
            return {"success": False, "error": f"No se encontraron datos en la hoja '{sheet_name}'."}

        headers = [str(h).strip() for h in data[0]]
        if columna not in headers:
            return {"success": False, "error": f"Columna '{columna}' no encontrada. Columnas disponibles: {headers}"}

        col_index = headers.index(columna)
        resultados: list[dict[str, str]] = []

        for row in data[1:]:
            if col_index < len(row) and valor in str(row[col_index]).strip().lower():
                result = {}
                for j, header in enumerate(headers):
                    result[header] = row[j] if j < len(row) else ""
                resultados.append(result)

        if not resultados:
            return {"success": True, "data": {"sheet": sheet_name, "encontrados": 0, "resultados": [], "message": f"No se encontraron registros con '{valor}' en '{columna}'."}}

        return {"success": True, "data": {"sheet": sheet_name, "encontrados": len(resultados), "resultados": resultados}}
