"""Tool: actualizar_registro — update an existing row by its ID."""

from __future__ import annotations

import logging
from typing import Any

from shared.helpers import column_letter
from tools.base import BaseTool, tool

logger = logging.getLogger(__name__)


_ACTUALIZAR_REGISTRO_PARAMS: dict[str, Any] = {
    "type": "object",
    "properties": {
        "sheet_name": {
            "type": "string",
            "description": "Nombre de la hoja donde se encuentra el registro (ej: Gastos, Clientes)",
        },
        "id": {
            "type": "string",
            "description": (
                "El ID del registro a modificar. Para saber el ID, "
                "primero consulta los datos con consultar_sheet. "
                "El ID esta en la primera columna de cada fila."
            ),
        },
        "updates": {
            "type": "object",
            "description": (
                "Campos a modificar: nombre de columna → nuevo valor. "
                "Ej: {\"Fecha\": \"2026-07-05\", \"Monto\": \"100\"}"
            ),
        },
    },
    "required": ["sheet_name", "id", "updates"],
}


@tool(
    name="actualizar_registro",
    description=(
        "Actualiza un registro existente buscandolo por su ID "
        "(el ID es unico y esta en la primera columna). "
        "PRIMERO consulta la hoja con consultar_sheet para encontrar el ID "
        "del registro que quieres modificar."
    ),
    parameters=_ACTUALIZAR_REGISTRO_PARAMS,
)
class ActualizarRegistro(BaseTool):
    """Busca un registro por ID y actualiza los campos indicados."""

    def execute(
        self,
        params: dict[str, Any],
        sheets_service: Any,
    ) -> dict[str, Any]:
        sheet_name: str = params["sheet_name"]
        id_buscado: str = str(params["id"]).strip()
        updates: dict[str, Any] = params["updates"]

        # 1. Leer datos de la hoja
        data = sheets_service.read_sheet(sheet_name)
        if data is None or len(data) < 2:
            return {
                "success": False,
                "error": (
                    f"No se encontraron datos en la hoja '{sheet_name}'. "
                    "Verifica que exista y tenga registros."
                ),
            }

        headers = [str(h).strip() for h in data[0]]

        # 2. Buscar la columna ID (primera columna)
        id_col_index = 0  # ID siempre es la primera columna
        id_col_name = headers[0] if headers else "ID"

        # 3. Buscar la fila por ID
        fila_encontrada: int | None = None
        for i, row in enumerate(data[1:], start=1):
            if len(row) > id_col_index and str(row[id_col_index]).strip() == id_buscado:
                # i=1 → primer dato → fila 2 del sheet (fila 1 = headers)
                fila_encontrada = i + 1
                break

        if fila_encontrada is None:
            return {
                "success": False,
                "error": (
                    f"No se encontro ningun registro con ID '{id_buscado}' "
                    f"en la hoja '{sheet_name}'. Usa consultar_sheet para ver "
                    "los IDs disponibles."
                ),
            }

        # 4. Mapear nombres de columna a indices (1-based)
        header_index: dict[str, int] = {
            h.lower(): idx + 1 for idx, h in enumerate(headers)
        }

        # 5. Actualizar cada campo
        updated_fields: list[str] = []
        for field_name, new_value in updates.items():
            col_idx = header_index.get(field_name.lower())
            if col_idx is None:
                return {
                    "success": False,
                    "error": (
                        f"La columna '{field_name}' no existe en la hoja "
                        f"'{sheet_name}'. Columnas disponibles: "
                        f"{', '.join(headers)}."
                    ),
                }

            col_letter = column_letter(col_idx)
            cell_range = f"{sheet_name}!{col_letter}{fila_encontrada}"

            # Leer valor actual antes de actualizar
            old = sheets_service.read_sheet(cell_range)
            old_val = old[0][0] if old and old[0] else "(vacia)"

            write_ok = sheets_service.write_row(cell_range, [str(new_value)])
            logger.info(
                "actualizar_registro: %s!%s%d → ok=%s",
                sheet_name, col_letter, fila_encontrada, write_ok,
            )

            if not write_ok:
                return {
                    "success": False,
                    "error": (
                        f"No se pudo actualizar la celda {cell_range} "
                        f"con el valor '{new_value}'."
                    ),
                }
            updated_fields.append(field_name)

        return {
            "success": True,
            "data": {
                "message": (
                    f"Registro con ID '{id_buscado}' en '{sheet_name}' "
                    f"actualizado correctamente. "
                    f"Celda actualizada: {cell_range} = '{new_value}'"
                ),
                "sheet": sheet_name,
                "id": id_buscado,
                "fila": fila_encontrada,
                "celda": cell_range,
                "updated_fields": updated_fields,
            },
        }
