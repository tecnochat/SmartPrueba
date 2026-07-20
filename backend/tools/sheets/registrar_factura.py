"""Tool: registrar_factura. Facturas por cobrar (las que emites a tus clientes)."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from shared.helpers import column_letter
from tools.base import BaseTool, tool


_REGISTRAR_FACTURA_PARAMS: dict[str, Any] = {
    "type": "object",
    "properties": {
        "cliente": {"type": "string", "description": "Nombre del cliente"},
        "concepto": {"type": "string", "description": "Concepto o descripcion de la factura"},
        "importe": {"type": "number", "description": "Importe de la factura"},
        "fecha": {"type": "string", "description": "Fecha (YYYY-MM-DD). SOLO incluir si el usuario menciono explicitamente una fecha. Si el usuario no dice nada sobre la fecha, NO incluyas este campo."},
        "numero_factura": {"type": "string", "description": "Numero de factura"},
    },
    "required": ["cliente", "concepto", "importe", "numero_factura"],
}


@tool(
    name="registrar_factura",
    description="Registra una factura por cobrar con ID automatico, cliente, concepto, importe, fecha y numero.",
    parameters=_REGISTRAR_FACTURA_PARAMS,
)
class RegistrarFactura(BaseTool):

    SHEET_NAME = "Facturas"

    def execute(self, params: dict[str, Any], sheets_service: Any) -> dict[str, Any]:
        fecha = params.get("fecha") or datetime.now(timezone.utc).strftime("%Y-%m-%d")

        headers = sheets_service.get_headers(self.SHEET_NAME) or []
        data = sheets_service.read_sheet(self.SHEET_NAME)
        next_id = str(len(data) if data else 1)

        raw = {
            "ID": next_id,
            "Cliente": params["cliente"],
            "Concepto": params["concepto"],
            "Importe": str(params["importe"]),
            "Fecha": fecha,
            "Numero Factura": params["numero_factura"],
        }

        if headers and any(h in headers for h in raw):
            row = [raw.get(h, "") for h in headers]
            num_cols = len(headers)
        else:
            row = [next_id, params["cliente"], params["concepto"], str(params["importe"]), fecha, params["numero_factura"]]
            num_cols = 6

        last_col = column_letter(num_cols)
        ok = sheets_service.append_row(f"{self.SHEET_NAME}!A:{last_col}", row)

        if not ok:
            return {"success": False, "error": f"No se pudo registrar la factura en '{self.SHEET_NAME}'."}

        return {"success": True, "data": {"message": f"Factura '{params['numero_factura']}' registrada.", "id": next_id}}
