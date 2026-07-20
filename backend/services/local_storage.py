"""Almacenamiento local en JSON como reemplazo de Google Sheets para desarrollo/demo.

Cuando no hay conexión a Google Sheets configurada, las herramientas escriben
en archivos JSON locales. Así el usuario puede ver el flujo completo del agente.
Cuando se configure Google Sheets, se usa el SheetsService real.
"""

from __future__ import annotations

import json
import os
import re
from datetime import datetime
from typing import Any

STORAGE_DIR = os.path.join(os.getenv("DATA_DIR", os.path.join(os.path.dirname(__file__), "..", "data")), "sheets")

_SAFE_NAME_RE = re.compile(r'^[A-Za-z0-9_ áéíóúÁÉÍÓÚñ\-]{1,64}$')


def _ensure_dir() -> None:
    os.makedirs(STORAGE_DIR, exist_ok=True)


def _validate_sheet_name(name: str) -> str:
    """Validate and sanitize a sheet name to prevent path traversal."""
    if not _SAFE_NAME_RE.match(name):
        raise ValueError(f"Invalid sheet name: {name!r}")
    return name


def _sheet_path(name: str) -> str:
    safe = _validate_sheet_name(name)
    path = os.path.join(STORAGE_DIR, f"{safe.lower().replace(' ', '_')}.json")
    real_storage = os.path.realpath(STORAGE_DIR)
    real_path = os.path.realpath(path)
    if not real_path.startswith(real_storage + os.sep) and real_path != real_storage:
        raise ValueError(f"Invalid sheet path: {name!r}")
    return path


class LocalStorageService:
    """Servicio de almacenamiento local que imita Google Sheets.

    Los datos se guardan en archivos JSON dentro de backend/data/sheets/.
    """

    def __init__(self) -> None:
        _ensure_dir()

    def read_sheet(self, range_name: str) -> list[list[str]] | None:
        """Lee datos de una hoja local."""
        sheet_name = range_name.split("!")[0] if "!" in range_name else range_name
        path = _sheet_path(sheet_name)
        if not os.path.exists(path):
            return None
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)

    def append_row(self, range_name: str, values: list[str]) -> bool:
        """Agrega una fila al final de la hoja local."""
        sheet_name = range_name.split("!")[0] if "!" in range_name else range_name
        path = _sheet_path(sheet_name)
        data: list[list[str]] = []
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
        if not data:
            # Crear encabezados automáticos si la hoja está vacía
            headers = [f"Columna {i+1}" for i in range(len(values))]
            data.append(headers)
        data.append(values)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        return True

    def write_row(self, range_name: str, values: list[str]) -> bool:
        """Escribe una fila en una posición específica."""
        return self.append_row(range_name, values)

    def create_sheet(self, title: str, headers: list[str]) -> bool:
        """Crea una nueva hoja local con encabezados."""
        path = _sheet_path(title)
        if os.path.exists(path):
            return False
        with open(path, "w", encoding="utf-8") as f:
            json.dump([headers], f, ensure_ascii=False, indent=2)
        return True

    def get_headers(self, sheet_name: str) -> list[str]:
        """Obtiene los encabezados de una hoja."""
        path = _sheet_path(sheet_name)
        if not os.path.exists(path):
            return []
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data[0] if data else []

    def delete_row(self, sheet_name: str, row_index: int) -> bool:
        """Elimina una fila por su índice (1-based, alineado con data[0]=encabezados).

        Reescribe el archivo JSON sin la fila indicada.
        """
        path = _sheet_path(sheet_name)
        if not os.path.exists(path):
            return False
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        # row_index es 1-based: data[0] = headers, data[1] = primera fila de datos
        if row_index < 1 or row_index >= len(data):
            return False
        data.pop(row_index)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        return True

    def detect_structure(self, sheet_name: str) -> dict[str, Any] | None:
        """Detecta la estructura de una hoja. Retorna None si no existe."""
        path = _sheet_path(sheet_name)
        if not os.path.exists(path):
            return None
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if not data:
            return None
        return {
            "headers": data[0],
            "row_count": len(data),
            "column_count": len(data[0]) if data else 0,
        }

    def connect(self) -> bool:
        """Siempre conectado (no requiere autenticación)."""
        return True

    def list_sheets(self) -> list[dict[str, Any]]:
        """Lista todas las hojas locales disponibles."""
        _ensure_dir()
        sheets = []
        for fname in os.listdir(STORAGE_DIR):
            if fname.endswith(".json"):
                name = fname.replace(".json", "").replace("_", " ").title()
                path = os.path.join(STORAGE_DIR, fname)
                with open(path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                sheets.append({"name": name, "rows": len(data), "source": "local"})
        return sheets
