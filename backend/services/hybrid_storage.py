"""Servicio híbrido: Google Sheets real si hay credenciales en .env, LocalStorage si no.

Lee toda la configuración de las variables de entorno.
Nada se configura desde el frontend.

REGLA DE ORO: Cuando Google Sheets está conectado, es la ÚNICA fuente de verdad.
Las operaciones de ESCRITURA nunca caen al local — si Google Sheets falla, fallan.
Las operaciones de LECTURA caen al local SOLO si la API lanza excepción (error de red).
"""

from __future__ import annotations

import logging
import os
from typing import Any

from services.local_storage import LocalStorageService

logger = logging.getLogger(__name__)


class HybridStorageService:
    """Intenta conectar con Google Sheets real usando GOOGLE_APPLICATION_CREDENTIALS_JSON.
    Si no está configurado, usa LocalStorage (archivos JSON)."""

    def __init__(self) -> None:
        self._local = LocalStorageService()
        self._sheets = None
        self._connected = False
        self._mode = "local"
        self._try_connect_sheets()

    def _try_connect_sheets(self) -> None:
        """Intenta conectar con Google Sheets real usando .env."""
        creds_json = os.getenv("GOOGLE_APPLICATION_CREDENTIALS_JSON", "").strip()
        sheet_id = os.getenv("GOOGLE_SHEET_ID", "").strip()

        if not creds_json or not sheet_id:
            self._mode = "local (.env sin GOOGLE_APPLICATION_CREDENTIALS_JSON o GOOGLE_SHEET_ID)"
            logger.warning("HybridStorage: %s", self._mode)
            return

        try:
            from services.sheets_service import SheetsService
            self._sheets = SheetsService()
            if self._sheets.connect():
                self._connected = True
                self._mode = "google_sheets"
                logger.info("HybridStorage: conectado a Google Sheets real (sheet_id=%s)", sheet_id)
            else:
                self._mode = "local (credenciales en .env pero no conectaron)"
                logger.warning("HybridStorage: %s", self._mode)
        except Exception as e:
            self._mode = f"local (error conectando Sheets: {e})"
            logger.error("HybridStorage: error conectando a Google Sheets: %s", e)

    def connect(self) -> bool:
        return self._connected or self._local.connect()

    @property
    def mode(self) -> str:
        return self._mode

    def read_sheet(self, range_name: str) -> list[list[str]] | None:
        if self._connected and self._sheets:
            try:
                result = self._sheets.read_sheet(range_name)
                logger.info("HybridStorage.read_sheet(%s) → Google Sheets: %s filas", range_name, len(result) if result else 0)
                return result  # Google Sheets es la verdad (None = no existe)
            except Exception as e:
                logger.error("HybridStorage.read_sheet(%s) → Google Sheets FALLÓ: %s", range_name, e)
                return None  # No caer al local en error — eso enmascara problemas
        # Solo usa local cuando NO hay conexión a Google Sheets
        result = self._local.read_sheet(range_name)
        logger.info("HybridStorage.read_sheet(%s) → Local: %s filas", range_name, len(result) if result else 0)
        return result

    def append_row(self, range_name: str, values: list[str]) -> bool:
        if self._connected and self._sheets:
            try:
                ok = self._sheets.append_row(range_name, values)
                if ok:
                    logger.info("HybridStorage.append_row(%s) → Google Sheets OK, rows=%d", range_name, len(values))
                else:
                    logger.warning("HybridStorage.append_row(%s) → Google Sheets devolvió False", range_name)
                return ok  # Google Sheets es fuente de verdad: no caer al local
            except Exception as e:
                logger.error("HybridStorage.append_row(%s) → Google Sheets FALLÓ: %s", range_name, e)
                return False
        # Solo usa local cuando NO hay conexión a Google Sheets
        return self._local.append_row(range_name, values)

    def write_row(self, range_name: str, values: list[str]) -> bool:
        if self._connected and self._sheets:
            try:
                ok = self._sheets.write_row(range_name, values)
                if ok:
                    logger.info("HybridStorage.write_row(%s) → Google Sheets OK", range_name)
                else:
                    logger.warning("HybridStorage.write_row(%s) → Google Sheets devolvió False", range_name)
                return ok  # Google Sheets es fuente de verdad: no caer al local
            except Exception as e:
                logger.error("HybridStorage.write_row(%s) → Google Sheets FALLÓ: %s", range_name, e)
                return False
        # Solo usa local cuando NO hay conexión a Google Sheets
        return self._local.write_row(range_name, values)

    def create_sheet(self, title: str, headers: list[str]) -> bool:
        if self._connected and self._sheets:
            try:
                ok = self._sheets.create_sheet(title, headers)
                if ok:
                    logger.info("HybridStorage.create_sheet(%s) → Google Sheets OK, cols=%d", title, len(headers))
                else:
                    logger.warning("HybridStorage.create_sheet(%s) → Google Sheets devolvió False", title)
                return ok  # Google Sheets es fuente de verdad: no caer al local
            except Exception as e:
                logger.error("HybridStorage.create_sheet(%s) → Google Sheets FALLÓ: %s", title, e)
                return False
        # Solo usa local cuando NO hay conexión a Google Sheets
        return self._local.create_sheet(title, headers)

    def delete_row(self, sheet_name: str, row_index: int) -> bool:
        """Elimina una fila por índice (1-based).

        REGLA DE ORO: en modo conectado, Google Sheets es la única fuente de
        verdad — si falla, falla (no cae al local). En modo local, delega al
        LocalStorageService.
        """
        if self._connected and self._sheets:
            try:
                ok = self._sheets.delete_row(sheet_name, row_index)
                if ok:
                    logger.info("HybridStorage.delete_row(%s, %s) → Google Sheets OK", sheet_name, row_index)
                else:
                    logger.warning("HybridStorage.delete_row(%s, %s) → Google Sheets devolvió False", sheet_name, row_index)
                return ok
            except Exception as e:
                logger.error("HybridStorage.delete_row(%s, %s) → Google Sheets FALLÓ: %s", sheet_name, row_index, e)
                return False
        return self._local.delete_row(sheet_name, row_index)

    def get_headers(self, sheet_name: str) -> list[str]:
        if self._connected and self._sheets:
            try:
                result = self._sheets.get_headers(sheet_name)
                if result is not None:
                    return result
                logger.info("HybridStorage.get_headers(%s) → Google Sheets: no existe", sheet_name)
                return []
            except Exception as e:
                logger.error("HybridStorage.get_headers(%s) → Google Sheets FALLÓ: %s", sheet_name, e)
        return self._local.get_headers(sheet_name)

    def detect_structure(self, sheet_name: str) -> dict[str, Any] | None:
        """Detecta la estructura. Google Sheets es fuente de verdad cuando está conectado."""
        if self._connected and self._sheets:
            try:
                result = self._sheets.detect_structure(sheet_name)
                # Si Google Sheets dice None (no existe), NO caer al local.
                # En modo conectado, Google Sheets es la única fuente de verdad.
                if result is not None:
                    return result
                logger.info("HybridStorage.detect_structure(%s) → Google Sheets: no existe", sheet_name)
                return None
            except Exception as e:
                logger.error("HybridStorage.detect_structure(%s) → Google Sheets FALLÓ: %s", sheet_name, e)
        # Fallback a local SOLO cuando no hay conexión o la API falló
        return self._local.detect_structure(sheet_name)

    def list_sheets(self) -> list[dict[str, Any]]:
        """Lista hojas. Si Google Sheets está conectado, es la única fuente de verdad.
        Solo usa LocalStorage como fallback cuando no hay conexión a Google Sheets."""
        if self._connected and self._sheets:
            try:
                sheets = self._sheets.get_gsheets_list()
                logger.info("HybridStorage.list_sheets → Google Sheets: %d hojas", len(sheets))
                return sheets
            except Exception as e:
                logger.error("HybridStorage.list_sheets → Google Sheets FALLÓ: %s", e)

        # Fallback: solo local cuando no hay Google Sheets
        local_sheets = self._local.list_sheets()
        logger.info("HybridStorage.list_sheets → Local (fallback): %d hojas", len(local_sheets))
        return local_sheets
