"""Schema Manager for dynamic Google Sheets structure management."""

from __future__ import annotations

import logging
import re
from datetime import datetime
from typing import Any

from services.sheets_service import SheetsService
from shared.helpers import column_letter

logger = logging.getLogger(__name__)


class SchemaManager:
    """Manages dynamic sheet structure in Google Sheets.

    All sheet operations are delegated to the provided ``SheetsService``
    instance.
    """

    def __init__(self, sheets_service: SheetsService) -> None:
        """Store the connected SheetsService instance.

        Parameters
        ----------
        sheets_service:
            An already-connected ``SheetsService`` instance.
        """
        self._sheets = sheets_service

    # ── sheet lifecycle ─────────────────────────────────────────────────────

    def ensure_sheet_exists(self, sheet_name: str, columns: list[str] | None = None) -> bool:
        """Ensure a sheet (tab) with the given name exists.

        If the sheet does not exist, it is created with the given columns
        (or a single placeholder cell if no columns are provided).

        Parameters
        ----------
        sheet_name:
            The name of the sheet tab.
        columns:
            Optional list of column headers to create if the sheet is new.

        Returns
        -------
        bool
            ``True`` if the sheet is ready for use.
        """
        structure = self._sheets.detect_structure(sheet_name)
        if structure is not None:
            return True

        # Crear hoja con todas las columnas de una vez (sin placeholder → sin race condition)
        headers = columns if columns else [""]
        return self._sheets.create_sheet(sheet_name, headers)

    # ── column management ───────────────────────────────────────────────────

    def ensure_column(self, sheet_name: str, column_name: str) -> bool:
        """Ensure a column exists in the sheet.

        If the column header is not found it is appended to the end.

        Parameters
        ----------
        sheet_name:
            The sheet tab name.
        column_name:
            The header text of the column.

        Returns
        -------
        bool
            ``True`` when the column exists or was successfully added.
        """
        headers = self._sheets.get_headers(sheet_name)
        if headers is None:
            logger.error("Sheet '%s' not found.", sheet_name)
            return False

        if column_name in headers:
            return True

        # Replace the empty placeholder created by ensure_sheet_exists.
        if headers == [""]:
            return self._sheets.write_row(
                f"{sheet_name}!A1:A1", [column_name]
            )

        # Append the new column after the last existing one.
        next_col = len(headers) + 1
        col_letter = column_letter(next_col)
        return self._sheets.write_row(
            f"{sheet_name}!{col_letter}1:{col_letter}1", [column_name]
        )

    def ensure_columns(self, sheet_name: str, column_names: list[str]) -> bool:
        """Ensure multiple columns exist.

        Batch (sequential) version of :meth:`ensure_column`.

        Parameters
        ----------
        sheet_name:
            The sheet tab name.
        column_names:
            Header texts to add.

        Returns
        -------
        bool
            ``True`` only if **every** column was verified or added.
        """
        return all(self.ensure_column(sheet_name, col) for col in column_names)

    def fix_header_order(self, sheet_name: str, expected_columns: list[str]) -> bool:
        """Rewrite headers in the correct order if they don't match.

        Only rewrites if the sheet has NO data rows (just headers) to avoid
        corrupting existing data. This fixes sheets that were created with
        wrong header order by a previous buggy version.
        Also clears orphaned columns beyond the expected range.

        Parameters
        ----------
        sheet_name:
            The sheet tab name.
        expected_columns:
            The correct header order.

        Returns
        -------
        bool
            ``True`` if headers are now correct (or were already correct).
        """
        structure = self._sheets.detect_structure(sheet_name)
        if structure is None:
            return False

        headers = structure.get("headers", [])
        row_count = structure.get("row_count", 0)
        column_count = structure.get("column_count", 0)

        # If headers already match, nothing to fix
        if headers == expected_columns:
            return True

        # Only fix if sheet has no data (just headers)
        if row_count > 1:
            logger.warning(
                "Sheet '%s' headers don't match expected order but sheet has data (%d rows). "
                "Expected: %s, Got: %s. Skipping auto-fix to avoid data corruption.",
                sheet_name, row_count, expected_columns, headers,
            )
            return False

        # Rewrite the entire header row with correct order
        col_letter_end = column_letter(len(expected_columns))
        ok = self._sheets.write_row(
            f"{sheet_name}!A1:{col_letter_end}1", expected_columns
        )
        if ok:
            logger.info(
                "Sheet '%s' headers rewritten: %s → %s",
                sheet_name, headers, expected_columns,
            )
            # Clear orphaned columns beyond the expected range
            if column_count > len(expected_columns):
                orphan_start = column_letter(len(expected_columns) + 1)
                orphan_end = column_letter(column_count)
                self._sheets.write_row(
                    f"{sheet_name}!{orphan_start}1:{orphan_end}1",
                    [""] * (column_count - len(expected_columns)),
                )
        return ok

    def detect_and_migrate(self, sheet_name: str, required_columns: list[str]) -> dict[str, Any]:
        """Detect existing columns and add any that are missing.

        Parameters
        ----------
        sheet_name:
            The sheet tab name.
        required_columns:
            The full list of columns the sheet should have.

        Returns
        -------
        dict
            A dictionary with three keys:

            - ``existing``: all column headers present after migration.
            - ``added``:    columns that were created during this call.
            - ``missing``:  columns that could **not** be created.
        """
        headers = self._sheets.get_headers(sheet_name)
        if headers is None:
            return {
                "existing": [],
                "added": [],
                "missing": list(required_columns),
            }

        existing_clean = [h for h in headers if h]
        existing_set = set(existing_clean)
        added: list[str] = []
        missing: list[str] = []

        for col_name in required_columns:
            if col_name in existing_set:
                continue
            if self.ensure_column(sheet_name, col_name):
                added.append(col_name)
                existing_set.add(col_name)
            else:
                missing.append(col_name)

        final_headers = self._sheets.get_headers(sheet_name) or headers
        existing_final = [h for h in final_headers if h]

        return {
            "existing": existing_final,
            "added": added,
            "missing": missing,
        }

    # ── introspection ───────────────────────────────────────────────────────

    def get_sheet_structure(self, sheet_name: str) -> dict[str, Any]:
        """Return the full structure of a sheet.

        Parameters
        ----------
        sheet_name:
            The sheet tab name.

        Returns
        -------
        dict
            Keys:

            - ``headers``:      column header texts.
            - ``types``:        ``{header: inferred_type}``.
            - ``rows``:         data rows (excluding the header row).
            - ``row_count``:    total rows including the header.
            - ``column_count``: number of columns.
        """
        data = self._sheets.read_sheet(sheet_name)
        if data is None:
            return {
                "headers": [],
                "types": {},
                "rows": [],
                "row_count": 0,
                "column_count": 0,
            }

        headers: list[str] = [str(c) for c in data[0]] if data else []
        rows = data[1:] if len(data) > 1 else []

        types: dict[str, str] = {}
        for i, header in enumerate(headers):
            col_values = [str(r[i]) for r in rows if i < len(r) and r[i]]
            types[header] = self.infer_column_type(col_values)

        return {
            "headers": headers,
            "types": types,
            "rows": rows,
            "row_count": len(data),
            "column_count": len(headers),
        }

    def infer_column_type(self, values: list[str]) -> str:
        """Infer the data type of a column from its cell values.

        The returned type is one of:

        - ``"texto"``  — text / indeterminate.
        - ``"numero"`` — numeric (integers, decimals).
        - ``"fecha"``  — date string (ISO, localised formats).
        - ``"email"``  — email address.
        - ``"monto"``  — monetary amount (starts with ``$`` or ``€``).

        Parameters
        ----------
        values:
            Cell values of the column (empty strings are skipped).

        Returns
        -------
        str
            The inferred type label.
        """
        if not values:
            return "texto"

        non_empty = [v.strip() for v in values if v and v.strip()]
        if not non_empty:
            return "texto"

        if all(_is_number(v) for v in non_empty):
            if any(v.startswith("$") or v.startswith("€") for v in non_empty):
                return "monto"
            return "numero"

        if all(_is_date(v) for v in non_empty):
            return "fecha"

        if all(_is_email(v) for v in non_empty):
            return "email"

        return "texto"


# ── helpers ─────────────────────────────────────────────────────────────────────


def _is_number(value: str) -> bool:
    """Check whether a string represents a numeric value (with optional currency prefix)."""
    v = value.lstrip("$€").replace(",", "").replace(" ", "")
    try:
        float(v)
        return True
    except ValueError:
        return False


def _is_date(value: str) -> bool:
    """Check whether a string matches a known date format."""
    date_formats = [
        "%Y-%m-%d",
        "%d/%m/%Y",
        "%m/%d/%Y",
        "%d-%m-%Y",
        "%Y/%m/%d",
        "%d.%m.%Y",
        "%Y.%m.%d",
        "%B %d, %Y",
        "%d %B %Y",
    ]
    v = value.strip()
    for fmt in date_formats:
        try:
            datetime.strptime(v, fmt)
            return True
        except ValueError:
            continue
    return False


def _is_email(value: str) -> bool:
    """Check whether a string looks like an email address."""
    return bool(re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", value.strip()))
