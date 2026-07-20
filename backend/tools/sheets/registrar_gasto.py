"""Tool: registrar_gasto."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from shared.helpers import column_letter
from tools.base import BaseTool, tool


_REGISTRAR_GASTO_PARAMS: dict[str, Any] = {
    "type": "object",
    "properties": {
        "descripcion": {"type": "string", "description": "Descripcion del gasto (ej: Gasolina)"},
        "categoria": {"type": "string", "description": "Categoria: transporte, alimentacion, servicios, ocio, otros"},
        "monto": {"type": "number", "description": "Monto del gasto"},
        "fecha": {"type": "string", "description": "Fecha (YYYY-MM-DD). SOLO incluir si el usuario menciono explicitamente una fecha. Si el usuario no dice nada sobre la fecha, NO incluyas este campo."},
    },
    "required": ["descripcion", "categoria", "monto"],
}


@tool(
    name="registrar_gasto",
    description="Registra un nuevo gasto con ID automatico, descripcion, categoria, monto y fecha.",
    parameters=_REGISTRAR_GASTO_PARAMS,
)
class RegistrarGasto(BaseTool):

    SHEET_NAME = "Gastos"

    def execute(self, params: dict[str, Any], sheets_service: Any) -> dict[str, Any]:
        # Usar fecha del servidor como default.
        # El tool description instruye al LLM a NO pasar fecha sin que el usuario la pida.
        # Si aun asi el LLM pasa una fecha, se respeta (el usuario la pidio).
        fecha = params.get("fecha") or datetime.now(timezone.utc).strftime("%Y-%m-%d")

        # Leer headers existentes para mapear columnas
        headers = sheets_service.get_headers(self.SHEET_NAME) or []
        data = sheets_service.read_sheet(self.SHEET_NAME)
        next_id = str(len(data) if data else 1)

        # Valores a escribir
        raw = {
            "ID": next_id,
            "Descripcion": params["descripcion"],
            "Categoria": params["categoria"],
            "Monto": str(params["monto"]),
            "Fecha": fecha,
        }

        # Construir fila en el orden de los headers existentes
        if headers and any(h in headers for h in raw):
            row = [raw.get(h, "") for h in headers]
            num_cols = len(headers)
        else:
            # Sin headers: escribir en orden default
            row = [next_id, params["descripcion"], params["categoria"], str(params["monto"]), fecha]
            num_cols = 5

        last_col = column_letter(num_cols)
        ok = sheets_service.append_row(f"{self.SHEET_NAME}!A:{last_col}", row)

        if not ok:
            return {"success": False, "error": f"No se pudo registrar el gasto en '{self.SHEET_NAME}'."}

        return {"success": True, "data": {"message": f"Gasto registrado.", "id": next_id, "descripcion": params["descripcion"], "categoria": params["categoria"], "monto": params["monto"], "fecha": fecha}}
