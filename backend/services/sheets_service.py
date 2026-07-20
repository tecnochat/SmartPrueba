"""Google Sheets integration service.

Soporta Service Account mediante la variable de entorno
``GOOGLE_APPLICATION_CREDENTIALS_JSON`` que contiene el JSON completo
de la service account.

Auto-crea las hojas (Gastos, Clientes, Facturas) si no existen.
"""

from __future__ import annotations

import json
import logging
import os
import time
from typing import Any

from google.oauth2 import service_account
from googleapiclient.discovery import Resource, build
from shared.helpers import column_letter
from googleapiclient.errors import HttpError

logger = logging.getLogger(__name__)

SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]


def _load_credentials_from_env() -> Any | None:
    """Carga credenciales de service account desde GOOGLE_APPLICATION_CREDENTIALS_JSON."""
    raw = os.getenv("GOOGLE_APPLICATION_CREDENTIALS_JSON", "").strip()
    if not raw:
        logger.warning("GOOGLE_APPLICATION_CREDENTIALS_JSON no está configurada en .env")
        return None
    try:
        info = json.loads(raw)
        creds = service_account.Credentials.from_service_account_info(info, scopes=SCOPES)
        return creds
    except (json.JSONDecodeError, ValueError, KeyError) as exc:
        logger.error("Error al parsear GOOGLE_APPLICATION_CREDENTIALS_JSON: %s", exc)
        return None


class SheetsService:
    """Wrapper alrededor de la API v4 de Google Sheets."""

    def __init__(self) -> None:
        self._sheet_id: str | None = os.getenv("GOOGLE_SHEET_ID") or os.getenv("SHEET_ID")
        self._service: Resource | None = None

    def connect(self) -> bool:
        creds = _load_credentials_from_env()
        if creds is None:
            return False
        if not self._sheet_id:
            logger.error("GOOGLE_SHEET_ID no está configurada en .env")
            return False
        try:
            self._service = build("sheets", "v4", credentials=creds)
            return True
        except Exception as exc:
            logger.error("Error al crear el servicio de Sheets: %s", exc)
            self._service = None
            return False

    @property
    def connected(self) -> bool:
        return self._service is not None

    def _require_service(self) -> Resource:
        if self._service is None:
            raise RuntimeError("No conectado.")
        return self._service

    def _require_sheet_id(self) -> str:
        if not self._sheet_id:
            raise RuntimeError("GOOGLE_SHEET_ID no configurado.")
        return self._sheet_id

    def _sheet_name_from_range(self, range_name: str) -> str:
        return range_name.split("!")[0] if "!" in range_name else range_name

    def _sheet_exists(self, sheet_name: str) -> bool:
        try:
            svc = self._require_service()
            sid = self._require_sheet_id()
            meta = svc.spreadsheets().get(spreadsheetId=sid).execute()
            titles = [s["properties"]["title"] for s in meta.get("sheets", [])]
            return sheet_name in titles
        except Exception as e:
            logger.error("_sheet_exists(%s) error: %s", sheet_name, e)
            return False

    def get_gsheets_list(self) -> list[dict[str, Any]]:
        try:
            svc = self._require_service()
            sid = self._require_sheet_id()
            meta = svc.spreadsheets().get(spreadsheetId=sid).execute()
            return [{"name": s["properties"]["title"], "rows": s["properties"].get("gridProperties", {}).get("rowCount", 0), "source": "google_sheets"} for s in meta.get("sheets", [])]
        except Exception as e:
            logger.error("get_gsheets_list error: %s", e)
            return []

    def _ensure_sheet(self, range_name: str, values: list[str] | None = None) -> bool:
        sheet_name = self._sheet_name_from_range(range_name)
        if self._sheet_exists(sheet_name):
            structure = self.detect_structure(sheet_name)
            if structure and structure.get("row_count", 0) > 0:
                return True
        n = len(values) if values else 3
        headers = [f"Campo {i+1}" for i in range(n)]
        return self.create_sheet(sheet_name, headers)

    # ── data operations ─────────────────────────────────────────────

    def read_sheet(self, range_name: str) -> list[list[str]] | None:
        try:
            svc = self._require_service()
            sid = self._require_sheet_id()
        except RuntimeError as e:
            logger.error("read_sheet(%s) → no conectado: %s", range_name, e)
            return None
        for attempt in range(2):
            try:
                result = svc.spreadsheets().values().get(spreadsheetId=sid, range=range_name).execute()
                values = result.get("values", [])
                logger.info("read_sheet(%s) → %d filas", range_name, len(values))
                return values
            except HttpError as exc:
                if attempt == 0:
                    time.sleep(0.5)
                    continue
                logger.error("read_sheet(%s) → HttpError: %s", range_name, exc)
                return None
            except Exception as exc:
                logger.error("read_sheet(%s) → Error: %s", range_name, exc)
                return None
        return None

    def write_row(self, range_name: str, values: list[str]) -> bool:
        try:
            svc = self._require_service()
            sid = self._require_sheet_id()
        except RuntimeError as e:
            logger.error("write_row(%s) → no conectado: %s", range_name, e)
            return False
        for attempt in range(2):
            try:
                svc.spreadsheets().values().update(
                    spreadsheetId=sid, range=range_name,
                    valueInputOption="RAW", body={"values": [values]},
                ).execute()
                logger.info("write_row(%s) → OK", range_name)
                return True
            except HttpError as exc:
                if attempt == 0:
                    time.sleep(0.5)
                    continue
                logger.error("write_row(%s) → HttpError: %s", range_name, exc)
                return False
            except Exception as exc:
                logger.error("write_row(%s) → Error: %s", range_name, exc)
                return False
        return False

    def append_row(self, range_name: str, values: list[str]) -> bool:
        try:
            svc = self._require_service()
            sid = self._require_sheet_id()
        except RuntimeError as e:
            logger.error("append_row(%s) → no conectado: %s", range_name, e)
            return False

        sheet_was_created = not self._sheet_exists(self._sheet_name_from_range(range_name))
        self._ensure_sheet(range_name, values)

        for attempt in range(3 if sheet_was_created else 1):
            try:
                svc.spreadsheets().values().append(
                    spreadsheetId=sid, range=range_name,
                    valueInputOption="RAW",
                    insertDataOption="INSERT_ROWS",
                    body={"values": [values]},
                ).execute()
                logger.info("append_row(%s) → OK", range_name)
                return True
            except HttpError as exc:
                if attempt < 2 and sheet_was_created:
                    time.sleep(1)
                    continue
                logger.error("append_row(%s) → HttpError: %s", range_name, exc)
                return False
            except Exception as exc:
                logger.error("append_row(%s) → Error: %s", range_name, exc)
                return False
        return False

    # ── sheet management ────────────────────────────────────────────

    def create_sheet(self, title: str, headers: list[str]) -> bool:
        try:
            svc = self._require_service()
            sid = self._require_sheet_id()
        except RuntimeError as e:
            logger.error("create_sheet(%s) → no conectado: %s", title, e)
            return False
        for attempt in range(2):
            try:
                svc.spreadsheets().batchUpdate(
                    spreadsheetId=sid,
                    body={"requests": [{"addSheet": {"properties": {"title": title}}}]},
                ).execute()
                break
            except HttpError as exc:
                if attempt == 0:
                    time.sleep(0.5)
                    continue
                logger.error("Error creando hoja '%s': %s", title, exc)
                return False
            except Exception as exc:
                logger.error("Error creando hoja '%s': %s", title, exc)
                return False

        return self.write_row(f"{title}!A1:{column_letter(len(headers))}1", headers)

    def get_headers(self, sheet_name: str) -> list[str] | None:
        data = self.read_sheet(f"{sheet_name}!1:1")
        if data is None or not data:
            return None
        return [str(cell) for cell in data[0]]

    def delete_row(self, sheet_name: str, row_index: int) -> bool:
        """Elimina una fila por su índice (1-based, alineado con data[0]=encabezados).

        Usa batchUpdate deleteDimension sobre el sheetId numérico de la hoja.
        Reintenta una vez ante HttpError (mismo patrón que append_row).
        """
        try:
            svc = self._require_service()
            sid = self._require_sheet_id()
        except RuntimeError as e:
            logger.error("delete_row(%s, %s) → no conectado: %s", sheet_name, row_index, e)
            return False

        sheet_id = self._get_numeric_sheet_id(sheet_name)
        if sheet_id is None:
            logger.error("delete_row(%s) → no se pudo resolver el sheetId numérico", sheet_name)
            return False

        for attempt in range(2):
            try:
                svc.spreadsheets().batchUpdate(
                    spreadsheetId=sid,
                    body={
                        "requests": [{
                            "deleteDimension": {
                                "range": {
                                    "sheetId": sheet_id,
                                    "dimension": "ROWS",
                                    "startIndex": row_index,
                                    "endIndex": row_index + 1,
                                }
                            }
                        }]
                    },
                ).execute()
                logger.info("delete_row(%s, %s) → OK", sheet_name, row_index)
                return True
            except HttpError as exc:
                if attempt == 0:
                    time.sleep(0.5)
                    continue
                logger.error("delete_row(%s, %s) → HttpError: %s", sheet_name, row_index, exc)
                return False
            except Exception as exc:
                logger.error("delete_row(%s, %s) → Error: %s", sheet_name, row_index, exc)
                return False
        return False

    def _get_numeric_sheet_id(self, sheet_name: str) -> int | None:
        """Resuelve el sheetId numérico de una hoja por su nombre. None si no existe."""
        try:
            svc = self._require_service()
            sid = self._require_sheet_id()
            meta = svc.spreadsheets().get(spreadsheetId=sid).execute()
            for s in meta.get("sheets", []):
                if s["properties"]["title"] == sheet_name:
                    return s["properties"]["sheetId"]
        except Exception as exc:
            logger.error("_get_numeric_sheet_id(%s) → Error: %s", sheet_name, exc)
        return None

    def detect_structure(self, sheet_name: str) -> dict[str, Any] | None:
        data = self.read_sheet(sheet_name)
        if data is None:
            return None
        headers = [str(cell) for cell in data[0]] if data else []
        column_count = len(headers)
        row_count = len(data)
        for row in data:
            if len(row) > column_count:
                column_count = len(row)
        return {"headers": headers, "row_count": row_count, "column_count": column_count}
