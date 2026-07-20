"""Tool: registrar_cliente."""

from __future__ import annotations

from typing import Any

from shared.helpers import column_letter
from tools.base import BaseTool, tool


_REGISTRAR_CLIENTE_PARAMS: dict[str, Any] = {
    "type": "object",
    "properties": {
        "nombre": {"type": "string", "description": "Nombre completo del cliente"},
        "email": {"type": "string", "description": "Correo electronico"},
        "telefono": {"type": "string", "description": "Numero de telefono"},
        "descripcion": {"type": "string", "description": "Notas o descripcion adicional (opcional)"},
    },
    "required": ["nombre", "email", "telefono"],
}


@tool(
    name="registrar_cliente",
    description="Registra un nuevo cliente con ID automatico, nombre, email, telefono y descripcion opcional.",
    parameters=_REGISTRAR_CLIENTE_PARAMS,
)
class RegistrarCliente(BaseTool):

    SHEET_NAME = "Clientes"

    def execute(self, params: dict[str, Any], sheets_service: Any) -> dict[str, Any]:
        headers = sheets_service.get_headers(self.SHEET_NAME) or []
        data = sheets_service.read_sheet(self.SHEET_NAME)
        next_id = str(len(data) if data else 1)

        raw = {
            "ID": next_id,
            "Nombre": params["nombre"],
            "Email": params["email"],
            "Telefono": params["telefono"],
            "Descripcion": params.get("descripcion", ""),
        }

        if headers and any(h in headers for h in raw):
            row = [raw.get(h, "") for h in headers]
            num_cols = len(headers)
        else:
            row = [next_id, params["nombre"], params["email"], params["telefono"], params.get("descripcion", "")]
            num_cols = 5

        last_col = column_letter(num_cols)
        ok = sheets_service.append_row(f"{self.SHEET_NAME}!A:{last_col}", row)

        if not ok:
            return {"success": False, "error": f"No se pudo registrar el cliente en '{self.SHEET_NAME}'."}

        return {"success": True, "data": {"message": f"Cliente '{params['nombre']}' registrado.", "id": next_id, "nombre": params["nombre"]}}
